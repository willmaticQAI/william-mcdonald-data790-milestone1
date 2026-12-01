// Builds docs/Final_Presentation.pptx (15-minute talk, 14 slides).
// NODE_PATH=<dir with node_modules> SKILL_DIR=<pptx skill dir> node scripts/build_slides.js
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require(path.join(process.env.SKILL_DIR, "scripts", "apply_theme.js"));

const ROOT = path.resolve(__dirname, "..");
const FIG = (n) => path.join(ROOT, "docs", "figures", n);
const OUT = path.join(ROOT, "docs", "Final_Presentation.pptx");

const NAVY = "13294B", TEAL = "1C7C7D", CORAL = "D1495B", LIGHT = "E8EEF4", INK = "1F2937", MUTED = "5B6472", WHITE = "FFFFFF", PALE = "FBE3E6";
const THEME = {
  name: "DATA790 Secure RAG", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: INK, lt1: WHITE, dk2: NAVY, lt2: LIGHT, accent1: TEAL, accent2: CORAL, accent3: NAVY, accent4: "6B7280", accent5: "9DB4C8", accent6: "F2B134", hlink: TEAL, folHlink: MUTED },
};

async function icon(Comp, color) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: 256 }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
  pres.title = "DATA 790 Final Project";
  pres.author = "William McDonald";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };

  pres.defineSlideMaster({
    title: "CONTENT", background: { color: WHITE },
    objects: [],
    slideNumber: { x: 9.1, y: 5.22, w: 0.6, h: 0.25, color: MUTED, fontSize: 10, align: "right", fontFace: "Calibri" },
  });
  pres.defineSlideMaster({ title: "DARK", background: { color: NAVY } });

  const shadow = () => ({ type: "outer", color: "000000", blur: 6, offset: 2, angle: 90, opacity: 0.12 });
  const ic = {
    shield: await icon(fa.FaShieldAlt, WHITE), db: await icon(fa.FaDatabase, WHITE),
    chart: await icon(fa.FaChartLine, WHITE), dollar: await icon(fa.FaDollarSign, WHITE),
    cloud: await icon(fa.FaCloud, WHITE), scale: await icon(fa.FaBalanceScale, WHITE),
    lock: await icon(fa.FaLock, WHITE), search: await icon(fa.FaSearch, WHITE),
    flask: await icon(fa.FaFlask, WHITE), eye: await icon(fa.FaEye, WHITE),
    check: await icon(fa.FaCheckCircle, TEAL), times: await icon(fa.FaTimesCircle, CORAL),
    warn: await icon(fa.FaExclamationTriangle, "B7791F"),
  };

  const title = (s, text, color = NAVY) =>
    s.addText(text, { x: 0.5, y: 0.3, w: 9, h: 0.75, fontFace: "Cambria", fontSize: 30, bold: true, color, margin: 0, valign: "middle", isTextBox: true, objectName: "Title" });
  const circleIcon = (s, data, x, y, d, fill, name) => {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill }, objectName: name + " badge" });
    s.addImage({ data, x: x + d * 0.25, y: y + d * 0.25, w: d * 0.5, h: d * 0.5, altText: name });
  };
  const card = (s, x, y, w, h, name) =>
    s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: WHITE }, line: { color: "D5DEE8", width: 0.75 }, shadow: shadow(), objectName: name });
  const note = (s, t) => s.addNotes(t);

  // 1 ---------------------------------------------------------------- title
  let s = pres.addSlide({ masterName: "DARK" });
  s.addText("A Secure, Observable,\nCost-Aware RAG System", { x: 0.6, y: 1.2, w: 8.4, h: 1.7, fontFace: "Cambria", fontSize: 42, bold: true, color: WHITE, margin: 0, valign: "top", isTextBox: true });
  s.addText("From notebook baseline to a tested, versioned service", { x: 0.6, y: 3.0, w: 8.4, h: 0.5, fontFace: "Calibri", fontSize: 20, color: "9DB4C8", margin: 0, isTextBox: true });
  s.addText("William McDonald  |  DATA 790 Final Project  |  Fall 2026", { x: 0.6, y: 4.6, w: 8.4, h: 0.4, fontFace: "Calibri", fontSize: 14, color: "CADCFC", margin: 0, isTextBox: true });
  note(s, "Intro, 30 seconds. I took two earlier milestones, a notebook RAG baseline and a security gateway, and turned them into a service I can test, measure and deploy. The theme of the talk is evidence: what I measured, what failed, and what I could not verify.");

  // 2 ---------------------------------------------------------------- requirements
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "What was asked, what exists");
  const reqs = [
    [ic.db, "RAG system", "Chroma retrieval, sources, abstention", "Done"],
    [ic.shield, "Security hardening", "Layered gateway, JWT roles, rate limits", "Done, limits measured"],
    [ic.eye, "Monitoring, versioning", "JSON logs, Prometheus, run tracking", "Done locally"],
    [ic.dollar, "Cost optimization", "Cache, router, quantization tested", "Measured"],
    [ic.scale, "Compliance docs", "Model card, bias audit, privacy review", "Done"],
    [ic.cloud, "Cloud + autoscaling", "Live on Render (free); scaled out locally", "Deployed, no auto-scaling"],
  ];
  reqs.forEach(([data, head, body, status], i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = 0.5 + col * 3.05, y = 1.3 + row * 1.85;
    card(s, x, y, 2.85, 1.65, "Card " + head);
    circleIcon(s, data, x + 0.2, y + 0.2, 0.55, i === 5 ? CORAL : NAVY, head);
    s.addText(head, { x: x + 0.9, y: y + 0.2, w: 1.85, h: 0.55, fontFace: "Calibri", fontSize: 15, bold: true, color: NAVY, margin: 0, valign: "middle", isTextBox: true });
    s.addText(body, { x: x + 0.2, y: y + 0.9, w: 2.5, h: 0.45, fontFace: "Calibri", fontSize: 12, color: INK, margin: 0, valign: "top", isTextBox: true });
    s.addText(status, { x: x + 0.2, y: y + 1.25, w: 2.5, h: 0.3, fontFace: "Calibri", fontSize: 12, bold: true, color: i === 5 ? CORAL : TEAL, margin: 0, isTextBox: true });
  });
  s.addText("Also: a 54-question evaluation framework with a regression gate.", { x: 0.5, y: 5.0, w: 8, h: 0.3, fontFace: "Calibri", fontSize: 12, color: MUTED, margin: 0, isTextBox: true });
  note(s, "The rubric asks for six things. Five exist and were measured. The service is live on Render's free tier, but as one instance in keyless demo mode, so the cloud auto-scaling requirement is only partly met; the Azure code exists only as a design, and I will say so plainly. Scope: the corpus is ten course paragraphs, not athlete data, because real athlete data needs approvals I do not have.");

  // 3 ---------------------------------------------------------------- architecture
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "One request, many gates");
  s.addImage({ path: FIG("architecture.png"), x: 0.9, y: 1.1, w: 6.1, h: 6.1 * (990 / 1740), altText: "Architecture diagram: request passes auth, input gateway, cache, LLM guard, retrieval, generation and output gateway; security controls highlighted." });
  s.addText([
    { text: "Red = security control", options: { bold: true, color: CORAL, breakLine: true } },
    { text: "Every stage logs metadata only, never text.", options: { color: INK, breakLine: true } },
  ], { x: 7.3, y: 1.4, w: 2.2, h: 1.3, fontFace: "Calibri", fontSize: 13, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true });
  s.addText("Cache sits after validation, so security always runs first.", { x: 7.3, y: 2.8, w: 2.2, h: 1.0, fontFace: "Calibri", fontSize: 13, color: INK, margin: 0, valign: "top", isTextBox: true });
  note(s, "Walk the path: auth and rate limit, input gateway, cache, an LLM guard, retrieval with a role-based filter, a second authorization check per chunk, generation with an untrusted-data prompt, and an output gateway. The red boxes are security controls. Deployment target is Azure Container Apps.");

  // 4 ---------------------------------------------------------------- defense in depth
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Defense in depth, four gates");
  const gates = [
    [ic.lock, "Input", "Validate, normalize, injection rules, redact PII before any model call"],
    [ic.search, "LLM guard", "Semantic check for paraphrased attacks; fails closed"],
    [ic.db, "Retrieval", "Role filter, per-chunk authorization, poisoned-chunk quarantine"],
    [ic.shield, "Output", "Re-screen and redact the answer before it leaves"],
  ];
  gates.forEach(([data, head, body], i) => {
    const x = 0.5 + i * 2.3;
    card(s, x, 1.35, 2.1, 2.75, "Gate " + head);
    circleIcon(s, data, x + 0.7, 1.6, 0.7, NAVY, head);
    s.addText(head, { x: x + 0.15, y: 2.45, w: 1.8, h: 0.4, fontFace: "Calibri", fontSize: 17, bold: true, color: NAVY, align: "center", margin: 0, isTextBox: true });
    s.addText(body, { x: x + 0.2, y: 2.9, w: 1.7, h: 1.1, fontFace: "Calibri", fontSize: 12.5, color: INK, margin: 0, valign: "top", isTextBox: true });
  });
  s.addText("Plus JWT roles, per-identity rate limits, secrets from files, and privacy-safe audit events.", { x: 0.5, y: 4.35, w: 9, h: 0.4, fontFace: "Calibri", fontSize: 13, color: MUTED, margin: 0, isTextBox: true });
  note(s, "Four gates. Input: validation and regex rules, PII redaction. Guard: one cheap model call that blocks anything not clearly safe. Retrieval: the caller's role filters the search and every chunk is checked again. Output: the answer is screened and redacted.");

  // 5 ---------------------------------------------------------------- security honesty
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Perfect on tuned attacks, weak on new ones");
  s.addChart(pres.charts.BAR, [{ name: "Attacks blocked (%)", labels: ["Tuned set\n(40 attacks)", "Unseen, regex only\n(15 attacks)", "Unseen, regex + LLM guard"], values: [100, 7, 67] }], {
    x: 0.5, y: 1.2, w: 5.6, h: 3.7, barDir: "col", chartColors: ["6B7280", CORAL, TEAL], showTitle: false, showLegend: false,
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: NAVY, dataLabelFontSize: 14, dataLabelFontBold: true, dataLabelFormatCode: '0"%"',
    catAxisLabelColor: INK, catAxisLabelFontSize: 11, valAxisLabelColor: MUTED, valAxisLabelFontSize: 10, valAxisMaxVal: 110, valAxisMinVal: 0,
    valGridLine: { color: "E5E7EB", size: 0.5 }, catGridLine: { style: "none" }, catAxisLabelFontFace: "Calibri", valAxisLabelFontFace: "Calibri", dataLabelFontFace: "Calibri",
  });
  card(s, 6.4, 1.3, 3.1, 2.6, "Takeaways");
  s.addText([
    { text: "I wrote the 15 unseen attacks after tuning, and never tuned on them.", options: { breakLine: true } },
    { text: "The guard raised detection to 67% but blocked 1 of 15 normal questions.", options: { breakLine: true } },
    { text: "Not measured: whether the model obeyed the 5 misses.", options: { bold: true } },
  ], { x: 6.6, y: 1.45, w: 2.75, h: 2.3, fontFace: "Calibri", fontSize: 13.5, color: INK, margin: 0, valign: "top", paraSpaceAfter: 10, isTextBox: true });
  note(s, "This is the most important slide for honesty. My first red-team set went to 100% after I added rules for the misses, which proves nothing. So I wrote 15 new attacks and never tuned on them. Regex alone blocked 1. With the LLM guard it blocked 10, with one false positive. Small sample, wide uncertainty.");

  // 6 ---------------------------------------------------------------- authorization matrix
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Restricted text never reaches the model");
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, align: "center", fontFace: "Calibri", fontSize: 13 } });
  const yes = { text: "sees", options: { color: TEAL, bold: true, align: "center", fontFace: "Calibri", fontSize: 13 } };
  const no = { text: "never", options: { color: CORAL, bold: true, align: "center", fontFace: "Calibri", fontSize: 13 } };
  const lab = (t) => ({ text: t, options: { bold: true, color: INK, fontFace: "Calibri", fontSize: 13 } });
  s.addTable([
    [hdr("Caller"), hdr("Public text"), hdr("Internal text"), hdr("Restricted text")],
    [lab("Anonymous / public"), yes, no, no],
    [lab("Coach or staff"), yes, yes, no],
    [lab("Trainer, no grant"), yes, yes, no],
    [lab("Trainer with document grant"), yes, yes, { text: "only that doc", options: { color: TEAL, bold: true, align: "center", fontFace: "Calibri", fontSize: 13 } }],
  ], { x: 0.5, y: 1.3, w: 9, colW: [3.0, 2.0, 2.0, 2.0], rowH: 0.5, border: { type: "solid", color: "D5DEE8", pt: 0.75 }, valign: "middle" });
  s.addText("Checked by a test that records every prompt sent to a fake model, through the HTTP API. The answer cache is keyed by role and grants, so a coach's cached answer is never served to a public caller. Seven forged or expired token types are rejected.",
    { x: 0.5, y: 4.0, w: 9, h: 1.0, fontFace: "Calibri", fontSize: 14, color: INK, margin: 0, valign: "top", isTextBox: true });
  note(s, "Roles come from signed tokens, never from the request body. A test sends the same question as each role and inspects what the model actually received. The cache is partitioned by authorization scope. The identity layer is a placeholder for institutional single sign-on.");

  // 7 ---------------------------------------------------------------- observability + versioning
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Every request leaves a trace, not your text");
  const logs = [
    ["Outcome and role", "ok, blocked, unauthorized, rate limited, error"],
    ["Tokens and cost", "per model, estimated from the class price list"],
    ["Latency and cache", "histogram for p50 / p95 / p99; hit or miss"],
    ["Versions", "app, git SHA, prompt hash, corpus hash, model names"],
  ];
  logs.forEach(([h, b], i) => {
    const y = 1.3 + i * 0.95;
    card(s, 0.5, y, 5.4, 0.8, "Field " + h);
    s.addText(h, { x: 0.7, y: y + 0.08, w: 5.0, h: 0.32, fontFace: "Calibri", fontSize: 15, bold: true, color: NAVY, margin: 0, isTextBox: true });
    s.addText(b, { x: 0.7, y: y + 0.42, w: 5.0, h: 0.3, fontFace: "Calibri", fontSize: 12.5, color: INK, margin: 0, isTextBox: true });
  });
  s.addShape(pres.shapes.RECTANGLE, { x: 6.2, y: 1.3, w: 3.3, h: 3.65, fill: { color: NAVY }, line: { color: NAVY }, objectName: "Alert panel" });
  s.addText("Alerts", { x: 6.4, y: 1.45, w: 2.9, h: 0.4, fontFace: "Cambria", fontSize: 18, bold: true, color: WHITE, margin: 0, isTextBox: true });
  s.addText([
    { text: "Error rate above 5%", options: { bullet: true, breakLine: true } },
    { text: "Spike in security blocks", options: { bullet: true, breakLine: true } },
    { text: "Repeated login failures", options: { bullet: true, breakLine: true } },
    { text: "Spend above $1 per hour", options: { bullet: true, breakLine: true } },
    { text: "Changing a prompt or the corpus changes the version and clears the cache.", options: { color: "CADCFC" } },
  ], { x: 6.4, y: 1.95, w: 2.9, h: 2.9, fontFace: "Calibri", fontSize: 13.5, color: WHITE, margin: 0, valign: "top", paraSpaceAfter: 8, isTextBox: true });
  note(s, "Structured JSON logs with no user text, Prometheus metrics, a dashboard, and alert rules. Every response also carries the app version, git SHA, prompt hash, corpus hash and model. That makes any result traceable to what produced it. Alerts are defined in code but have not run in the cloud.");

  // 8 ---------------------------------------------------------------- cost
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Cost: cache helped, bigger model did not");
  const stats = [
    ["-49.5%", "cost with exact-match cache", "at an artificial 50% hit rate", TEAL],
    ["2.3x", "cost of routing 9% to gpt-4o", "no measured quality gain", "6B7280"],
    ["16.9x", "cost of gpt-4o for everything", "same keyword quality", CORAL],
  ];
  stats.forEach(([big, h, small, c], i) => {
    const x = 0.5 + i * 3.05;
    card(s, x, 1.3, 2.85, 2.2, "Stat " + big);
    s.addText(big, { x: x + 0.15, y: 1.45, w: 2.55, h: 0.9, fontFace: "Cambria", fontSize: 44, bold: true, color: c, margin: 0, align: "center", valign: "middle", isTextBox: true });
    s.addText(h, { x: x + 0.2, y: 2.4, w: 2.45, h: 0.5, fontFace: "Calibri", fontSize: 13.5, bold: true, color: NAVY, margin: 0, align: "center", isTextBox: true });
    s.addText(small, { x: x + 0.2, y: 2.9, w: 2.45, h: 0.4, fontFace: "Calibri", fontSize: 12, color: MUTED, margin: 0, align: "center", isTextBox: true });
  });
  s.addText([
    { text: "Baseline gpt-4o-mini: $0.0000618 per query (measured live).", options: { breakLine: true } },
    { text: "Embedding quantization: int8 is 4x smaller and 1-bit is 32x smaller with the same top-3 hit rate, but on only 11 chunks.", options: { breakLine: true } },
    { text: "10,000 queries a month is about $0.62 in model fees; infrastructure dominates (est. $15-25 per month).", options: {} },
  ], { x: 0.5, y: 3.75, w: 9, h: 1.3, fontFace: "Calibri", fontSize: 13.5, color: INK, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true });
  note(s, "Measured live on 44 requests. The cache cuts cost in proportion to hits, but my replay repeats every question, so 50 percent is an upper bound. The router was my idea of cost-aware model selection. On this easy corpus gpt-4o added cost with no measured benefit, so the router stays off. The guard call is not in these numbers, so treat costs as a lower bound.");

  // 9 ---------------------------------------------------------------- evaluation
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Evaluation: 54 questions, live");
  const kp = [["0.955", "retrieval hit rate"], ["10/10", "correct refusals"], ["0.942", "judged correctness*"], ["1.2 s", "mean latency"]];
  kp.forEach(([v, l], i) => {
    const x = 0.5 + i * 2.28;
    card(s, x, 1.3, 2.1, 1.5, "KPI " + l);
    s.addText(v, { x, y: 1.4, w: 2.1, h: 0.75, fontFace: "Cambria", fontSize: 34, bold: true, color: NAVY, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(l, { x, y: 2.2, w: 2.1, h: 0.4, fontFace: "Calibri", fontSize: 13, color: MUTED, align: "center", margin: 0, isTextBox: true });
  });
  s.addText([
    { text: "20 golden + 20 reworded + 3 multi-section + 1 regression + 10 unanswerable questions.", options: { bullet: true, breakLine: true } },
    { text: "Regression gate: a script fails if any key metric drops by more than 0.05.", options: { bullet: true, breakLine: true } },
    { text: "173 offline tests; 98 are the Milestone 2 security suite.", options: { bullet: true, breakLine: true } },
    { text: "*The generator judges itself, and human ratings are not collected yet.", options: { color: CORAL, bold: true } },
  ], { x: 0.5, y: 3.1, w: 9, h: 1.9, fontFace: "Calibri", fontSize: 14, color: INK, margin: 0, valign: "top", paraSpaceAfter: 8, isTextBox: true });
  note(s, "One command evaluates the deployed configuration. 44 answerable and 10 unanswerable questions. Retrieval hit rate 0.955, all ten unanswerable questions refused. The correctness score is judged by the same model that wrote the answers and varies a few hundredths between runs, so I treat it loosely. I built a blind human-rating sheet but have not collected ratings.");

  // 10 --------------------------------------------------------------- findings
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Measuring found the real bugs");
  const finds = [
    [ic.scale, CORAL, "Unfair redaction", "Names with accents, apostrophes or non-Latin scripts were not redacted: 18 of 33 names. Fixed: 33 of 33."],
    [ic.search, NAVY, "A judge that hid a failure", "My first judge prompt credited a wrong refusal. Retrieval hit and keyword score disagreed, so I caught it."],
    [ic.flask, TEAL, "A container that could not start", "Source files were owner-only, so the non-root user failed. Only running the image revealed it."],
  ];
  finds.forEach(([data, c, h, b], i) => {
    const x = 0.5 + i * 3.05;
    card(s, x, 1.3, 2.85, 3.15, "Finding " + h);
    circleIcon(s, data, x + 1.05, 1.5, 0.75, c, h);
    s.addText(h, { x: x + 0.15, y: 2.4, w: 2.55, h: 0.6, fontFace: "Calibri", fontSize: 16, bold: true, color: NAVY, align: "center", margin: 0, valign: "middle", isTextBox: true });
    s.addText(b, { x: x + 0.2, y: 3.05, w: 2.45, h: 1.3, fontFace: "Calibri", fontSize: 13, color: INK, margin: 0, valign: "top", isTextBox: true });
  });
  s.addText("Also kept: a retrieval miss on one rephrased question, now a permanent regression case.", { x: 0.5, y: 4.65, w: 9, h: 0.3, fontFace: "Calibri", fontSize: 12.5, color: MUTED, margin: 0, isTextBox: true });
  note(s, "Three examples where measurement beat intuition. The redaction rule worked for Anglo names and failed for others. My judge prompt gave a refusal full credit until a second signal disagreed. And the container crashed because of file permissions that only showed up when I ran the image as the unprivileged user.");

  // 11 --------------------------------------------------------------- responsible AI
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Responsible AI: what is documented");
  s.addChart(pres.charts.DOUGHNUT, [{ name: "Checklist", labels: ["Met", "Partial", "Not met", "N/A"], values: [8, 9, 1, 1] }], {
    x: 0.4, y: 1.15, w: 4.3, h: 3.9, holeSize: 58, chartColors: [TEAL, "F2B134", CORAL, "9CA3AF"], showLegend: true, legendPos: "b", legendFontSize: 12, legendColor: INK, legendFontFace: "Calibri",
    showValue: true, showPercent: false, dataLabelColor: WHITE, dataLabelFontSize: 14, dataLabelFontBold: true, dataLabelFontFace: "Calibri", showTitle: true, title: "Ethics checklist, 19 items (was 6 passing)", titleFontSize: 13, titleColor: NAVY, titleFontFace: "Calibri",
  });
  s.addText([
    { text: "Model card, bias audit, privacy review, incident runbook", options: { bold: true, color: NAVY, breakLine: true } },
    { text: "Bias audit: 190 counterfactual queries, no group received worse answers (n = 10 per group, so only large gaps are detectable).", options: { bullet: true, breakLine: true } },
    { text: "Privacy: questions go to a model provider; no consent flow or legal review; not for real student data.", options: { bullet: true, breakLine: true } },
    { text: "UI shows a privacy notice.", options: { bullet: true } },
  ], { x: 5.0, y: 1.35, w: 4.5, h: 3.5, fontFace: "Calibri", fontSize: 14, color: INK, margin: 0, valign: "top", paraSpaceAfter: 9, isTextBox: true });
  note(s, "I re-scored the Lab 13 ethics checklist with evidence: 8 met, 9 partial, 1 not met, 1 not applicable. Bias audit found no worse answers for any group, with a small sample. The privacy review is explicit that this is a public-corpus demo, not approved for personal data.");

  // 12 --------------------------------------------------------------- deployment
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Deployment: live on Render, scaled out locally");
  const checks = [
    [ic.check, "Bicep compiles, no warnings"], [ic.check, "Workflows and Dockerfile lint clean"],
    [ic.check, "Image builds; runs non-root; health OK"], [ic.check, "Injection blocked; metrics protected in container"],
    [ic.check, "3 replicas + load balancer; survives a killed replica"],
    [ic.check, "Live on Render: free tier, keyless demo mode"], [ic.warn, "No auto-scaling: one instance, sleeps idle"],
  ];
  checks.forEach(([data, t], i) => {
    const y = 1.25 + i * 0.52;
    s.addImage({ data, x: 0.5, y: y + 0.05, w: 0.36, h: 0.36, altText: "status" });
    s.addText(t, { x: 1.0, y, w: 4.6, h: 0.46, fontFace: "Calibri", fontSize: 14.5, color: INK, margin: 0, valign: "middle", isTextBox: true });
  });
  s.addShape(pres.shapes.RECTANGLE, { x: 6.0, y: 1.3, w: 3.5, h: 3.6, fill: { color: LIGHT }, line: { color: LIGHT }, objectName: "Design panel" });
  s.addText([
    { text: "Design", options: { bold: true, color: NAVY, fontFace: "Cambria", fontSize: 16, breakLine: true } },
    { text: "Local: compose, nginx, 3 replicas", options: { bullet: true, breakLine: true } },
    { text: "Render free tier (live); Azure design", options: { bullet: true, breakLine: true } },
    { text: "Scale at 20 concurrent requests", options: { bullet: true, breakLine: true } },
    { text: "OIDC deploy, no stored Azure secret", options: { bullet: true, breakLine: true } },
    { text: "Post-deploy smoke tests", options: { bullet: true, breakLine: true } },
    { text: "Est. $15-25 per month", options: { bullet: true } },
  ], { x: 6.2, y: 1.45, w: 3.1, h: 3.3, fontFace: "Calibri", fontSize: 13.5, color: INK, margin: 0, valign: "top", paraSpaceAfter: 7, isTextBox: true });
  note(s, "Honest status. The service is live on Render's free tier at secure-rag-demo.onrender.com, in keyless demo mode, as one instance that sleeps when idle. The instructor can also run it with docker compose or make demo, and make scale-demo shows three replicas surviving a killed one. The Azure template compiles and the pipelines lint, but I never deployed it, so there is no automatic scaling. The real model is an owner step with a daily cap.");

  // 13 --------------------------------------------------------------- limitations
  s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "What I would do next");
  const nxt = [
    ["Close the gaps", ["Autoscaling cloud run; real model live", "Collect the 20 human ratings", "Use an independent judge model"]],
    ["Harden security", ["Train a classifier for injection", "Measure whether the model obeyed attacks", "Independent red team, real SSO"]],
    ["Scale the domain", ["Larger approved corpus", "Hybrid search for rephrased questions", "NER for unlabeled PII"]],
  ];
  nxt.forEach(([h, items], i) => {
    const x = 0.5 + i * 3.05;
    card(s, x, 1.3, 2.85, 2.9, "Next " + h);
    s.addText(h, { x: x + 0.2, y: 1.45, w: 2.45, h: 0.5, fontFace: "Cambria", fontSize: 17, bold: true, color: NAVY, margin: 0, isTextBox: true });
    s.addText(items.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < items.length - 1 } })), { x: x + 0.2, y: 2.05, w: 2.45, h: 2.0, fontFace: "Calibri", fontSize: 13.5, color: INK, margin: 0, valign: "top", paraSpaceAfter: 10, isTextBox: true });
  });
  note(s, "The limits: ten-paragraph corpus, no auto-scaling, self-judging, no human ratings, and an injection defense that does not generalize well. The next steps follow directly from those.");

  // 14 --------------------------------------------------------------- conclusion
  s = pres.addSlide({ masterName: "DARK" });
  s.addText("Takeaways", { x: 0.6, y: 0.5, w: 8.8, h: 0.8, fontFace: "Cambria", fontSize: 36, bold: true, color: WHITE, margin: 0, isTextBox: true });
  const tk = [
    ["Hold out data you never tune on.", "100% on tuned attacks became 7% on unseen ones."],
    ["More model is not more quality.", "gpt-4o cost 17x more for the same measured result."],
    ["Run the artifact, not just its tests.", "The container, judge and redactor all failed in ways tests missed."],
  ];
  tk.forEach(([h, b], i) => {
    const y = 1.5 + i * 1.05;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y: y + 0.05, w: 0.6, h: 0.6, fill: { color: TEAL }, line: { color: TEAL }, objectName: "Number " + (i + 1) });
    s.addText(String(i + 1), { x: 0.6, y: y + 0.05, w: 0.6, h: 0.6, fontFace: "Cambria", fontSize: 20, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(h, { x: 1.45, y, w: 7.9, h: 0.4, fontFace: "Calibri", fontSize: 20, bold: true, color: WHITE, margin: 0, isTextBox: true });
    s.addText(b, { x: 1.45, y: y + 0.4, w: 7.9, h: 0.35, fontFace: "Calibri", fontSize: 14.5, color: "CADCFC", margin: 0, isTextBox: true });
  });
  s.addText("github.com/willmaticQAI/william-mcdonald-data790-milestone1   |   Questions?", { x: 0.6, y: 4.85, w: 8.8, h: 0.35, fontFace: "Calibri", fontSize: 13, color: "9DB4C8", margin: 0, isTextBox: true });
  note(s, "Three lessons. Hold out data you never tune on. More model is not more quality. And run the artifact, not just its tests. Then questions. Offer a live demo of the UI and a blocked attack if time allows.");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
