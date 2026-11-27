// DATA 790 secure RAG - Azure infrastructure as code.
//
// Deploy in TWO passes (the workflow does this):
//   1. deployApp=false -> Log Analytics, Container Apps environment, ACR, identity, alerts
//   2. build/push the image to the new ACR, then deployApp=true image=<acr>/secure-rag:<tag>
// (the container app cannot be created before its image exists)
//
// NOT validated against a live subscription in this repository's CI sandbox; run
//   az bicep build --file infra/main.bicep   and a `what-if` before the first real deploy.

targetScope = 'resourceGroup'

@description('Short lowercase prefix for resource names.')
@minLength(3)
@maxLength(12)
param namePrefix string = 'd790rag'

param location string = resourceGroup().location

@description('false = infrastructure only; true = also create/update the container app.')
param deployApp bool = false

@description('Full image reference, e.g. <acr>.azurecr.io/secure-rag:<git-sha>. Required when deployApp=true.')
param image string = ''

@description('Image tag / git SHA, surfaced in logs and metrics as GIT_SHA.')
param gitSha string = 'unknown'

@secure()
@description('UNC AI Gateway key (stored as a Container Apps secret).')
param uncAiApiKey string = ''

@secure()
@description('HS256 JWT signing key, at least 32 characters.')
param jwtSecret string = ''

param chatModel string = 'gpt-4o-mini'

@description('Optional larger model for the router; empty disables routing.')
param chatModelLarge string = ''

@description('Run the semantic injection classifier (one extra model call per query).')
param llmGuard bool = true

@description('Per-identity requests per minute, per replica.')
param rateLimitPerMin int = 30

@minValue(0)
@maxValue(5)
param minReplicas int = 1

@minValue(1)
@maxValue(10)
param maxReplicas int = 5

@description('Concurrent requests per replica that trigger scale-out.')
param concurrentRequestsPerReplica int = 20

@description('Email for alert notifications. Empty = alerts are not created.')
param alertEmail string = ''

var appName = '${namePrefix}-api'
var acrName = toLower('${namePrefix}${uniqueString(resourceGroup().id)}')
var acrPullRoleId = '7f951dda-4ed3-4680-a7ca-43fe172d538d'

// ---------------------------------------------------------------- observability
resource logs 'Microsoft.OperationalInsights/workspaces@2022-10-01' = {
  name: '${namePrefix}-logs'
  location: location
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

resource env 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: '${namePrefix}-env'
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
  }
}

// ---------------------------------------------------------------- registry + identity
resource acr 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: acrName
  location: location
  sku: { name: 'Basic' }
  properties: { adminUserEnabled: false }
}

resource pullIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: '${namePrefix}-pull'
  location: location
}

resource acrPull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: acr
  name: guid(acr.id, pullIdentity.id, acrPullRoleId)
  properties: {
    principalId: pullIdentity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', acrPullRoleId)
  }
}

// ---------------------------------------------------------------- application
resource app 'Microsoft.App/containerApps@2024-03-01' = if (deployApp) {
  name: appName
  location: location
  dependsOn: [ acrPull ]
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: { '${pullIdentity.id}': {} }
  }
  properties: {
    managedEnvironmentId: env.id
    configuration: {
      activeRevisionsMode: 'Single' // a revision failing its probes never replaces the healthy one
      ingress: {
        external: true
        targetPort: 8000
        transport: 'auto'
        allowInsecure: false
      }
      registries: [
        { server: acr.properties.loginServer, identity: pullIdentity.id }
      ]
      secrets: [
        { name: 'unc-ai-api-key', value: uncAiApiKey }
        { name: 'jwt-secret', value: jwtSecret }
      ]
    }
    template: {
      containers: [
        {
          name: 'api'
          image: image
          resources: { cpu: json('0.5'), memory: '1Gi' }
          env: [
            { name: 'UNC_AI_API_KEY', secretRef: 'unc-ai-api-key' }
            { name: 'JWT_SECRET', secretRef: 'jwt-secret' }
            { name: 'UNC_CHAT_MODEL', value: chatModel }
            { name: 'CHAT_MODEL_LARGE', value: chatModelLarge }
            { name: 'ROUTER_ENABLED', value: empty(chatModelLarge) ? 'false' : 'true' }
            { name: 'LLM_GUARD', value: string(llmGuard) }
            { name: 'RATE_LIMIT_PER_MIN', value: string(rateLimitPerMin) }
            // Public demo: anonymous callers are limited to the public corpus, but
            // operational endpoints (/metrics, /metrics/summary) require the staff role.
            { name: 'REQUIRE_AUTH', value: 'false' }
            { name: 'OPS_REQUIRE_AUTH', value: 'true' }
            { name: 'GIT_SHA', value: gitSha }
            // Corpus is tiny: each replica builds its own in-memory index at startup,
            // so replicas share nothing and scale freely.
            { name: 'CHROMA_PATH', value: '' }
            { name: 'AUDIT_LOG_PATH', value: '' }
          ]
          probes: [
            {
              type: 'Startup'
              httpGet: { path: '/health', port: 8000 }
              periodSeconds: 3
              failureThreshold: 20
            }
            {
              type: 'Liveness'
              httpGet: { path: '/health', port: 8000 }
              periodSeconds: 30
              failureThreshold: 3
            }
            {
              type: 'Readiness'
              httpGet: { path: '/ready', port: 8000 }
              periodSeconds: 10
              failureThreshold: 3
            }
          ]
        }
      ]
      scale: {
        minReplicas: minReplicas
        maxReplicas: maxReplicas
        rules: [
          {
            name: 'http-concurrency'
            http: { metadata: { concurrentRequests: string(concurrentRequestsPerReplica) } }
          }
        ]
      }
    }
  }
}

// ---------------------------------------------------------------- alerting
resource actionGroup 'Microsoft.Insights/actionGroups@2023-01-01' = if (!empty(alertEmail)) {
  name: '${namePrefix}-alerts'
  location: 'global'
  properties: {
    groupShortName: 'd790rag'
    enabled: true
    emailReceivers: [
      { name: 'owner', emailAddress: alertEmail, useCommonAlertSchema: true }
    ]
  }
}

// KQL runs over the app's JSON log lines (see app/logging_config.py).
var logBase = 'ContainerAppConsoleLogs_CL | where ContainerAppName_s == "${appName}" | extend j = parse_json(Log_s)'

var alertDefs = [
  {
    key: 'error-rate'
    title: 'Secure RAG: error rate above 5%'
    severity: 1
    query: '${logBase} | where j.msg == "query" | summarize total = count(), errors = countif(tostring(j.outcome) in ("upstream_error", "error")) | where total >= 10 and errors * 1.0 / total > 0.05'
  }
  {
    key: 'injection-spike'
    title: 'Secure RAG: spike of security blocks'
    severity: 2
    query: '${logBase} | where j.msg == "query" and tostring(j.outcome) == "blocked" | summarize blocks = count() | where blocks > 20'
  }
  {
    key: 'auth-failures'
    title: 'Secure RAG: repeated authentication failures'
    severity: 2
    query: '${logBase} | where j.msg == "auth_failure" | summarize fails = count() | where fails > 20'
  }
  {
    key: 'hourly-cost'
    title: 'Secure RAG: model spend above $1 in the last hour'
    severity: 2
    query: '${logBase} | where j.msg == "query" and TimeGenerated > ago(1h) | summarize spend = sum(todouble(j.cost_usd)) | where spend > 1'
  }
]

resource alertRules 'Microsoft.Insights/scheduledQueryRules@2022-06-15' = [for a in alertDefs: if (!empty(alertEmail)) {
  name: '${namePrefix}-${a.key}'
  location: location
  properties: {
    displayName: a.title
    enabled: true
    severity: a.severity
    scopes: [ logs.id ]
    evaluationFrequency: 'PT5M'
    windowSize: a.key == 'hourly-cost' ? 'PT1H' : 'PT5M'
    criteria: {
      allOf: [
        {
          query: a.query
          timeAggregation: 'Count'
          operator: 'GreaterThan'
          threshold: 0
          failingPeriods: { numberOfEvaluationPeriods: 1, minFailingPeriodsToAlert: 1 }
        }
      ]
    }
    actions: { actionGroups: [ actionGroup.id ] }
  }
}]

output acrName string = acr.name
output acrLoginServer string = acr.properties.loginServer
output logAnalyticsWorkspace string = logs.name
output appUrl string = deployApp ? 'https://${app.?properties.?configuration.?ingress.?fqdn ?? ''}' : ''
