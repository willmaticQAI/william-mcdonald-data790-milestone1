// Builds docs/Final_Report.docx
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType,
  ShadingType, AlignmentType, ImageRun, LevelFormat, BorderStyle, Footer, PageNumber,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const FIG = (n) => path.join(ROOT, "docs", "figures", n);
const NAVY = "13294B", GREY = "6B7280", LIGHT = "E8EEF4";

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

const run = (t, o = {}) => new TextRun({ text: t, ...o });
// inline **bold** markup
function rich(text, base = {}) {
  return text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).filter(Boolean).map((s) =>
    s.startsWith("**") ? run(s.slice(2, -2), { ...base, bold: true })
      : s.startsWith("`") ? run(s.slice(1, -1), { ...base, font: "Courier New", size: (base.size || 22) - 2 })
      : run(s, base));
}
const p = (text, o = {}) => new Paragraph({ spacing: { after: 120, line: 276 }, children: rich(text), ...o });
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [run(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [run(t)] });
const bullets = (items) => items.map((t) => new Paragraph({
  numbering: { reference: "bul", level: 0 }, spacing: { after: 60, line: 264 }, children: rich(t) }));

const TW = 9360; // 6.5in text width in DXA
function table(cols, header, rows, opts = {}) {
  const sum = cols.reduce((a, b) => a + b, 0);
  const widths = cols.map((c) => Math.round((c / sum) * TW));
  widths[widths.length - 1] += TW - widths.reduce((a, b) => a + b, 0);
  const border = { style: BorderStyle.SINGLE, size: 4, color: "C9D3DE" };
  const borders = { top: border, bottom: border, left: border, right: border };
  const cell = (t, i, head) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, borders,
    shading: head ? { fill: NAVY, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({ spacing: { after: 0, line: 252 },
      children: rich(String(t), { size: opts.size || 19, color: head ? "FFFFFF" : "1F2937", bold: head ? true : undefined }) })],
  });
  return new Table({
    width: { size: TW, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: header.map((t, i) => cell(t, i, true)) }),
      ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, i, false)) }))],
  });
}
const gap = () => new Paragraph({ spacing: { after: 120 }, children: [] });
const caption = (t) => new Paragraph({ alignment: AlignmentType.LEFT, spacing: { before: 60, after: 200 },
  children: [run(t, { italics: true, size: 18, color: GREY })] });
function figure(file, widthPx, cap) {
  const s = pngSize(file);
  return [new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 0 },
    children: [new ImageRun({ type: "png", data: fs.readFileSync(file),
      transformation: { width: widthPx, height: Math.round((widthPx * s.h) / s.w) },
      altText: { title: cap, description: cap, name: path.basename(file) } })] }), caption(cap)];
}
const C = [];
C.push(new Paragraph({ spacing: { after: 80 }, children: [run("DATA 790: Advanced AI Frameworks in Production", { size: 22, color: GREY })] }));
C.push(new Paragraph({ heading: HeadingLevel.TITLE, children: [run("A Secure, Cloud-Hosted RAG Assistant for UNC Football")] }));
C.push(new Paragraph({ spacing: { after: 60 }, children: [run("Final Project Report", { size: 28, color: NAVY, bold: true })] }));
C.push(new Paragraph({ spacing: { after: 240 }, children: [run("William McDonald  |  Fall 2026  |  December 2026", { size: 21, color: GREY })] }));

C.push(h1("1. Summary"));
C.push(p("This project is a cloud-hosted question-answering assistant for UNC football. It ingests real public data from goheels.com in three file types (JSON, Markdown, CSV), retrieves with hybrid keyword and vector search, answers with cited passages, and sits behind a layered security gateway: input validation, prompt-injection defense, PII redaction, role-based access control, output filtering and an audit trail. It runs as a Docker service on Render, is monitored through a live dashboard and Prometheus metrics, and is evaluated automatically in GitHub Actions on questions whose answers are computed from the data."));
C.push(p("On 83 generated questions the deployed configuration answered 100% correctly, and on a separate 68-question held-out set written afterward with different wording and entities it answered 97.1% correctly. It declined every unanswerable question in both sets and blocked no legitimate question. **I report the held-out number as the honest one:** the main set was used to find and fix a routing weakness, so its score is partly tuned. No human ratings have been collected, the service runs as a single free-tier instance with no automatic scaling, and the red-team and bias measurements for the football system are thinner than for the earlier course-material version of this project."));

C.push(h2("Goal and scope"));
C.push(p("The goal is a secured RAG assistant that answers questions about UNC football from real data, with citations, under role-based access, and that can be shown to be working: evaluated automatically, monitored live, and documented. The project follows three assignments: Milestone 1 (multi-format ingestion, chunking comparison, hybrid search, retrieval metrics, cost analysis, an advanced RAG pattern), Milestone 2 (security hardening and an OWASP review) and the final deliverable (deployment, monitoring, an evaluation framework, responsible AI and cost optimization)."));
C.push(p("**What changed since the milestones.** The project was rebuilt around real UNC football data in three file types instead of course notes. Chroma was removed, which also removed a known vulnerability from the dependency audit. The Milestone 2 security gateway was kept and now sits in front of the football pipeline. Chunking and search were compared with measured retrieval metrics, and deployment, monitoring, an automated evaluation workflow and a held-out test were added."));
C.push(p("**Scope decisions.** Football only; everything runs in the cloud (Render for the service, GitHub Actions for tests, indexing and evaluation, the UNC AI Gateway for models), with no local-only components; a free single instance with no auto-scaling. An earlier version answered questions about ten paragraphs of course material; it is archived in the repository and not claimed here."));

C.push(h1("2. System architecture"));
C.push(p("A request passes through (1) authentication and rate limiting, (2) the input gateway, (3) a cache lookup, (4) the LLM injection guard, (5) hybrid retrieval with access, season and type filters, (6) the retrieval gateway, which re-checks access on every chunk, quarantines chunks that look like injected instructions and redacts PII, (7) generation from the passages or a decline, and (8) the output gateway. The answer returns with the cited passages. Logs and metrics record metadata only, never question text."));
C.push(table([1.8, 5.2], ["Part", "Implementation"], [
  ["Models", "UNC AI Gateway (Azure OpenAI): gpt-4o-mini for generation, guard and judge; text-embedding-3-small. Nothing was trained."],
  ["Service", "FastAPI in a non-root Docker image on Render: /query, /health, /ready, /metrics, /metrics/summary, /dashboard and a football-themed UI with five one-click starter questions."],
  ["Index", "Built in CI (chunks, float16 vectors and a manifest) and loaded only if it matches the corpus, strategy and embedder; otherwise embedded at startup."],
  ["Operations", "JSON logs without user text, Prometheus metrics, a live dashboard, versions (app, git, prompt, corpus, model) on every response."],
]));
C.push(gap());
C.push(p("**Deployment.** `render.yaml` defines the service (Docker, health check, free plan). GitHub Actions runs CI (tests, dependency audit, an image smoke test as non-root), a Build index workflow and an Evaluation workflow. The model key is a secret in both Render and GitHub, never in the repository, and a script scans for secrets before every push to the public repository."));

C.push(h2("Data and ingestion"));
C.push(p("The corpus is public statistics and rosters from goheels.com, collected with a scraper from a related project that honors robots.txt. The data README records provenance and the license note (public statistics; cite goheels.com). HTML pages were evaluated and dropped because they contained only site chrome rendered by JavaScript, leaving three file types."));
C.push(table([1.2, 3.3, 2.5], ["Type", "Content", "Loader output"], [
  ["JSON", "Rosters 2022 to 2026, schedules and results, team and game statistics, box scores", "One self-describing sentence per player, game or statistic, plus computed summaries (player count, wins and losses)"],
  ["Markdown", "Season individual-leader tables and the coaching staff", "One record per line, with a header (source, license, classification)"],
  ["CSV", "Play-by-play, joined to the schedule by game id", "One document per game"],
  ["Markdown (synthetic)", "A small set of restricted staff and coach-only documents", "Used to test access control, never as football facts"],
]));
C.push(gap());
C.push(p("The loaders produce 132 documents and 13,297 records. Each record states its season and kind (for example, \"2025 UNC football roster: Jordan Shipp, #1, ...\") so a retrieved passage makes sense on its own. Records carry metadata (document, type, kind, season, source, classification) used for filtering and attribution."));

C.push(h2("Retrieval design"));
C.push(h2("2.1 Chunking strategies"));
C.push(p("Three strategies were implemented and compared: **fixed** (600-character windows with 100 overlap, the naive baseline), **record** (whole records packed up to 600 characters, never split) and **section** (the same packing up to 2,400 characters, giving 1,337 chunks versus about 5,900 for the others)."));
C.push(h2("2.2 Hybrid search"));
C.push(p("BM25 with minimal plural stemming and cosine similarity over text-embedding-3-small vectors are fused with reciprocal rank fusion (k = 60). Search is exact numpy over an in-memory index; at a few thousand chunks a managed vector database would add cost without a benefit, so Chroma was removed. Two query hints narrow the search before ranking: a year in the question restricts results to that season, and words such as \"coach\" or \"final score\" restrict the document type (dropped if fewer than three results remain). Access control is applied before ranking, so a chunk the caller may not see never influences results."));
C.push(h2("2.3 Retrieval results"));
C.push(table([1.2, 1.2, 0.9, 0.9, 0.9, 0.9], ["Chunking", "Search", "hit@1", "hit@3", "hit@5", "MRR"], [
  ["fixed", "keyword", "0.726", "0.863", "0.877", "0.796"], ["fixed", "vector", "0.616", "0.740", "0.740", "0.678"], ["fixed", "hybrid", "0.658", "0.767", "0.781", "0.715"],
  ["record", "keyword", "0.671", "0.890", "0.890", "0.779"], ["record", "vector", "0.753", "0.945", "**0.973**", "0.844"], ["record", "hybrid", "0.795", "0.932", "0.932", "0.861"],
  ["section", "keyword", "0.822", "0.836", "**0.945**", "0.852"], ["section", "vector", "0.795", "0.836", "0.836", "0.813"], ["section", "hybrid", "**0.863**", "0.904", "0.904", "**0.884**"],
]));
C.push(caption("Table 1. Retrieval over the 73 answerable questions (run 1). Hit@k means a chunk containing the answer is among the top k."));
C.push(p("There is no single winner. Fixed windows are clearly worst for vector and hybrid search because they cut records apart. Hybrid search with section chunks gives the best first result; vector search with record chunks gives the best top-5 coverage. Season-leader questions were the hard category (hybrid hit@5 0.56 with section chunks) because box scores and season tables compete for the same words. A routing change that sends \"who led\" questions to season statistics, unless the question names a game, fixed most of this (Section 5)."));
C.push(h2("2.4 Self-RAG"));
C.push(p("A Self-RAG pattern is implemented: a judge checks whether the draft answer is supported by the passages and, if not, retrieval is repeated with more context. In evaluation it gave identical accuracy at 2.2 times the cost and 1.5 times the latency, so it is off in the deployed configuration. That negative result is reported rather than hidden."));

C.push(h1("3. Implementation"));
C.push(h2("Monitoring and operations"));
C.push(p("The service exposes Prometheus metrics (request counts and latency, blocks by reason, cache hits, token and cost counters) and a /dashboard page summarizing them from /metrics/summary. Every response carries app, git, prompt, corpus and model versions so a behavior change can be traced to a specific change. /ready reports model and index status with a specific reason on failure (for example, a rejected key). An incident-response runbook covers a leaked key, a successful injection and a data-exposure report. The free Render plan sleeps when idle, so the first request after a pause takes 20 to 30 seconds."));

C.push(h2("Requirement coverage"));
C.push(table([2.6, 4.4], ["Requirement", "Where it is met"], [
  ["3+ file types", "JSON, Markdown, CSV loaders (Section 2)"],
  ["Chunking comparison, hybrid search, attribution, retrieval metrics", "Three strategies, nine configurations, cited passages (Section 2)"],
  ["Cost analysis; GraphRAG or Self-RAG with metrics", "Section 6; Self-RAG evaluated (Section 2.4)"],
  ["Validation, injection defense, PII, output filter, audit, OWASP", "Section 5"],
  ["Deployed app and monitoring dashboard", "Render service, /dashboard, Prometheus (Sections 2 and 3)"],
  ["Evaluation framework with automated testing", "Section 5; 179 tests; GitHub Actions evaluation and regression gate"],
  ["Responsible AI: bias and model card", "Section 7; MODEL_CARD.md; bias-audit gap stated"],
  ["Cost optimization, documentation, report", "Section 6; docs folder; this report"],
]));

C.push(h1("4. Security"));
C.push(table([2, 5], ["Control", "What it does"], [
  ["Input validation", "Type, length, Unicode and markup checks; regex patterns for injection phrases and system-prompt extraction."],
  ["LLM guard", "A model classifies the question as safe or an attack; it fails closed, so a classifier error refuses the request."],
  ["PII", "Redaction of emails, phone numbers, identifiers and labeled names at input, retrieval and output; privacy-safe logs."],
  ["Access control", "JWT roles (public, coach, staff, trainer); chunks are filtered by classification before ranking and re-checked by the gateway; deny by default."],
  ["Output filter", "Re-screens answers for injected instructions, secrets and PII before return."],
  ["Abuse limits", "Per-identity rate limit, a daily query cap, request-size caps, a scope-safe cache whose key includes role and grants."],
  ["Audit", "Metadata-only audit events at every stage."],
]));
C.push(gap());
C.push(p("**Evidence.** 98 security-control tests and 80 application tests (178 at that point, 179 now) run offline in CI. In the earlier course-material version, a regex-only defense blocked 1 of 15 unseen attacks and adding the LLM guard raised that to 10 of 15 with one false positive; this shows rules alone are insufficient, and the number has not been re-measured on the football system. In the football evaluation the guard blocked none of 83 legitimate questions and the system declined all 20 out-of-scope questions (10 per set). A caution from development: the guard once blocked a legitimate starter question phrased \"Contact me at [email]\", a false positive on a redacted address, which was reworded."));
C.push(p("**OWASP LLM Top 10 (2025) mapping.** LLM01 prompt injection: rules, guard, chunk quarantine, untrusted-data prompt, output re-screen (residual: semantic attacks). LLM02 sensitive information: three-point redaction and role-based retrieval (residual: unlabeled PII). LLM05 output handling: the page renders text only, with CSP headers. LLM07 prompt leakage: extraction patterns and output filter, no secrets in prompts. LLM08 vector weaknesses: classification filter before ranking. LLM10 unbounded consumption: rate and daily limits, with the caveat that they are per instance. This is a design mapping, not a certification."));

C.push(h1("5. Evaluation"));
C.push(p("The evaluation set is generated deterministically from the data, so ground truth is computed, never model-written. Each answerable question has required strings and a gold passage; a test confirms every gold passage exists in the corpus. Unanswerable questions cover other sports and teams, private data, the future, betting and general knowledge. Scoring is automatic: an answerable question is correct only if answered with every required string; an unanswerable one is correct if declined or blocked. A regression gate fails a build if accuracy falls more than 0.05 below a stored baseline."));
C.push(table([1.5, 1.5, 0.9, 1.1, 1.0], ["Question set", "Configuration", "Accuracy", "Cost / query", "Tokens"], [
  ["Main, run 1 (83)", "section + hybrid", "0.940", "$0.00060", "3,797"],
  ["Main, run 2 (83)", "section + hybrid", "**1.000**", "$0.00060", "3,797"],
  ["Main, run 2 (83)", "record + hybrid", "0.976", "$0.00020", "1,294"],
  ["Held-out (68)", "section + hybrid", "**0.971**", "$0.00060", "3,807"],
  ["Held-out (68)", "record + hybrid", "0.956", "$0.00020", "1,342"],
]));
C.push(caption("Table 2. End-to-end accuracy with the LLM guard on. Latency was about 1.5 to 1.6 seconds per query."));
C.push(h2("5.1 What changed between run 1 and run 2"));
C.push(p("Run 1 missed four season-leader questions (all answered \"I do not know\", a safe failure caused by retrieval) and one unanswerable question that the model answered from play-by-play of a real game against the named team. I fixed the ambiguous question and added routing for season-leader questions; run 2 then scored 1.000 on the main set. Because I tuned against that set, I wrote the held-out set afterward, with different phrasing, players, games and seasons."));
C.push(h2("5.2 Held-out misses"));
C.push(bullets([
  "**\"Who serves as UNC football's wide receivers coach?\"** was declined although the correct passage is the top keyword result when searched offline. This is a generation-side false decline, not a retrieval failure, and it recurred in both configurations. It is not fixed.",
  "**\"Who ran for the most yards against Notre Dame in 2022?\"** was answered with the wrong player (28 yards) when the box-score leader is Drake Maye with 36 yards. This is a wrong answer, the more serious kind.",
  "In the record configuration, two \"most touchdown passes\" questions failed (one declined, one answered with the wrong statistic).",
]));
C.push(h2("5.3 Choosing the deployed configuration"));
C.push(p("Section + hybrid is 1.5 to 2.5 points more accurate than record + hybrid on both sets, at three times the cost per query ($0.0006, still under a tenth of a cent), so it is the deployed default. Cost is bounded by the daily cap of 100 model queries per day."));
C.push(h2("5.4 Limits of this evaluation"));
C.push(bullets([
  "Questions are templated from the data, so they are cleaner than real user questions; the held-out set shares the generator's style.",
  "One run per configuration; differences of one or two questions (about 1.5 points on 68) are within noise.",
  "Scoring by required strings can mark a correct answer wrong if it is worded without them.",
  "No human ratings yet; the human-rating script is stale and needs rewriting for football.",
  "The evaluation scores answers by required strings, not with a model judge. The Self-RAG judge is the same model that generates answers, which tends to be more lenient than a different model; a different judge model would be a stricter test.",
]));

C.push(h1("6. Cost analysis"));
C.push(bullets([
  "**Measured cost per query:** about $0.0006 with section chunks and $0.0002 with record chunks, driven by the five passages sent to the model.",
  "**Self-RAG** doubled the cost with no accuracy gain, so it is off.",
  "**Exact-match cache** keyed on question, role, grants and versions: a repeat question costs nothing and cannot leak across roles.",
  "**Daily cap and rate limit** bound spend even if the URL is shared; the model is the small gpt-4o-mini.",
  "**Prebuilt index** avoids re-embedding about 1,300 to 5,900 chunks at every start.",
]));

C.push(h1("7. Ethical considerations"));
C.push(p("The model card (MODEL_CARD.md) covers intended use, evaluation results, known limitations and bias findings. The intended users are fans, students and staff asking about public football facts; it is not for recruiting decisions, betting or any judgment about individual athletes, and it must not infer private information about people. Every person in the data is a student-athlete or coach whose information UNC publishes. A privacy review, an ethical checklist and the incident-response plan are in the repository."));
C.push(p("**Bias evidence.** A fairness audit of the PII redactor found names with accents, apostrophes or non-Latin scripts were not redacted while Anglo names were (18 of 33 names redacted before; 33 of 33 after the fix, guarded by tests). In the earlier course-material version, answer quality across 19 framings and persona prompts showed no significant gap. **Neither a per-name-origin breakdown of football answers nor a persona audit has been run on the football system**; this is the main open responsible-AI gap. Source bias is also real: the data reflect what goheels.com chooses to publish."));

C.push(h1("8. Conclusions and future work"));
C.push(bullets([
  "Single free-tier instance with no auto-scaling; the rate limiter, cache and daily cap are per process and would need a shared store before scaling out.",
  "Held-out accuracy of 97.1% is high for templated questions; real users will ask messier ones. Human ratings and a messier question set are the next step.",
  "A false decline on a coaches question and one wrong box-score leader remain unexplained.",
  "Red-team and fairness measurements on the football system are limited to the evaluation questions and earlier-version results.",
  "The data are a snapshot; there is no refresh pipeline.",
  "No alerting: metrics and a dashboard exist, but nothing pages anyone; and there is no auto-scaling (one free instance; deliberately out of scope).",
  "Provenance: answers show cited passages but do not mark which sentences come from them versus the model's own knowledge; sentence-level attribution is the next step and would help with the wrong box-score answer.",
]));

// ---------------------------------------------------------------- build
const doc = new Document({
  creator: "William McDonald",
  title: "DATA 790 Final Project Report",
  styles: {
    default: { document: { run: { font: "Calibri", size: 22 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Calibri", size: 52, bold: true, color: NAVY },
        paragraph: { spacing: { before: 0, after: 80 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Calibri", size: 32, bold: true, color: NAVY },
        paragraph: { spacing: { before: 320, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Calibri", size: 25, bold: true, color: "1C7C7D" },
        paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•",
    alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1260, bottom: 1200, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
      run("DATA 790 Final Project  |  William McDonald  |  Page ", { size: 17, color: GREY }),
      new TextRun({ children: [PageNumber.CURRENT], size: 17, color: GREY })] })] }) },
    children: C,
  }],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(ROOT, "docs", "Final_Report.docx");
  fs.writeFileSync(out, buf);
  console.log("wrote", out);
});