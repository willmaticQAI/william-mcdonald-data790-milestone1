// Builds docs/Final_Presentation.pptx
const pptxgen = require("pptxgenjs");
const path = require("path");
const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
const SKY = "4B9CD3", NAVY = "13294B", GREY = "6B7280", INK = "1F2937";
let n = 0;
function slide(title, sub) {
  const s = pptx.addSlide(); n++;
  s.background = { color: "FFFFFF" };
  s.addShape(pptx.ShapeType.rect, { x: 0, y: 0, w: 13.33, h: 0.12, fill: { color: SKY } });
  s.addText(title, { x: 0.6, y: 0.35, w: 12.1, h: 0.8, fontSize: 30, bold: true, color: NAVY, fontFace: "Calibri" });
  if (sub) s.addText(sub, { x: 0.6, y: 1.1, w: 12.1, h: 0.4, fontSize: 15, color: GREY, fontFace: "Calibri" });
  s.addText(`DATA 790 Final Project  |  William McDonald  |  ${n}`, { x: 0.6, y: 7.0, w: 12, h: 0.3, fontSize: 10, color: GREY });
  return s;
}
const bullets = (s, items, o = {}) => s.addText(items.map((t) => ({ text: t, options: { bullet: true, breakLine: true } })),
  { x: 0.7, y: o.y || 1.7, w: o.w || 11.9, h: o.h || 4.9, fontSize: o.size || 20, color: INK, fontFace: "Calibri", paraSpaceAfter: 10, valign: "top" });
const tbl = (s, rows, o = {}) => s.addTable(rows.map((r, i) => r.map((c) => ({ text: String(c), options: {
  bold: i === 0, color: i === 0 ? "FFFFFF" : INK, fill: { color: i === 0 ? NAVY : (i % 2 ? "F3F6FA" : "FFFFFF") } } }))),
  { x: o.x || 0.7, y: o.y || 1.8, w: o.w || 11.9, fontSize: o.size || 16, fontFace: "Calibri", border: { type: "solid", color: "D5DCE6", pt: 0.75 }, colW: o.colW });

let s = pptx.addSlide(); n++;
s.background = { color: NAVY };
s.addText("A Secure, Cloud-Hosted RAG Assistant for UNC Football", { x: 0.8, y: 2.3, w: 11.7, h: 1.5, fontSize: 42, bold: true, color: "FFFFFF", fontFace: "Calibri" });
s.addText("DATA 790 Final Project  |  William McDonald  |  Fall 2026", { x: 0.8, y: 4.0, w: 11, h: 0.5, fontSize: 20, color: SKY });

s = slide("The goal", "Real data, answers with citations, secured, measured, monitored");
bullets(s, ["Answer UNC football questions from real goheels.com data, with the source passages shown",
  "Protect it: injection defense, PII redaction, role-based access, output filtering, audit trail",
  "Prove it works: automatic evaluation on questions whose answers are computed from the data",
  "Run it in the cloud: Docker on Render, GitHub Actions for tests, index and evaluation, live dashboard",
  "Scope: football only, one free instance, no auto-scaling"]);

s = slide("Data and ingestion", "3 file types, 132 documents, 13,297 records");
tbl(s, [["Type", "Content", "Records look like"],
  ["JSON", "Rosters, schedules, team stats, box scores", "2025 UNC football roster: Jordan Shipp, #1, ..."],
  ["Markdown", "Season leaders, coaching staff", "Garrick McGee, Wide Receivers Coach."],
  ["CSV", "Play-by-play, joined to the schedule", "2025 UNC football play-by-play, ... play 12: 3&5 ..."]], { colW: [1.8, 4.6, 5.5] });
bullets(s, ["Each record is self-describing (season and kind in the text)", "HTML was dropped: JS-rendered pages held only site chrome"], { y: 4.4, h: 2, size: 18 });

s = slide("Chunking and hybrid search", "BM25 + embeddings, fused with reciprocal rank fusion");
tbl(s, [["Chunking", "Search", "hit@1", "hit@5", "MRR"],
  ["fixed", "hybrid", "0.658", "0.781", "0.715"], ["record", "vector", "0.753", "0.973", "0.844"],
  ["section", "keyword", "0.822", "0.945", "0.852"], ["section", "hybrid", "0.863", "0.904", "0.884"]], { colW: [2.5, 2.5, 2.3, 2.3, 2.3] });
bullets(s, ["No single winner; fixed windows are worst because they cut records apart",
  "Access control and season/type filters run before ranking"], { y: 4.6, h: 2, size: 18 });

s = slide("Architecture", "Eight stages from request to cited answer");
bullets(s, ["1 Auth + rate limit   2 Input gateway   3 Cache   4 LLM guard (fails closed)",
  "5 Hybrid retrieval with access, season and type filters",
  "6 Retrieval gateway: per-chunk access check, poisoned-chunk quarantine, PII redaction",
  "7 Generation: answer from passages or decline   8 Output gateway",
  "Logs and metrics hold metadata only, never question text",
  "Models: UNC AI Gateway (gpt-4o-mini, text-embedding-3-small); service on Render"]);

s = slide("Security", "Defense in depth, tested offline and in CI");
tbl(s, [["Control", "Measured / tested"],
  ["Regex injection rules alone", "1 of 15 unseen attacks blocked (earlier version)"],
  ["Rules + LLM guard", "10 of 15 blocked, 1 false positive (earlier version)"],
  ["Football evaluation", "0 of 83 legitimate questions blocked; 20 of 20 out-of-scope declined"],
  ["PII name redaction", "18 of 33 names before fix, 33 of 33 after"],
  ["Tests", "184 offline tests; OWASP LLM Top 10 mapping"]], { colW: [4.4, 7.5] });

s = slide("Evaluation", "Questions computed from the data; scored automatically");
tbl(s, [["Question set", "Configuration", "Accuracy", "Cost / query"],
  ["Main, run 1 (83)", "section + hybrid", "0.940", "$0.0006"], ["Main, run 2 (83)", "section + hybrid", "1.000", "$0.0006"],
  ["Main, run 2 (83)", "record + hybrid", "0.976", "$0.0002"], ["Held-out (68)", "section + hybrid", "0.971", "$0.0006"],
  ["Held-out (68)", "record + hybrid", "0.956", "$0.0002"]], { colW: [3.2, 3.4, 2.6, 2.7] });
bullets(s, ["Routing fix lifted 0.940 to 1.000; held-out set written afterward is the honest number"], { y: 5.4, h: 1, size: 18 });

s = slide("The regression gate works both ways", "Baseline: accuracy 1.000 (main set, section + hybrid, LLM guard on)");
tbl(s, [["Run", "What changed", "Accuracy", "Result"],
  ["46747910834", "Nothing (unchanged system)", "1.000", "Passed: no regressions vs baseline"],
  ["46750839824", "Prompt deliberately broken on a temporary branch (since deleted)", "0.361", "Failed: exit code 1"]], { colW: [2.2, 5.2, 1.6, 2.9] });
bullets(s, ["Fails if accuracy, answerable accuracy or decline accuracy drops more than 0.05, or false-decline / false-block rises more than 0.05",
  "In the failing run: false-decline rate 0.726 against a baseline of 0.000"], { y: 4.3, h: 2.2, size: 18 });

s = slide("What still goes wrong", "Held-out misses");
bullets(s, ["Wide receivers coach: declined although the right passage was retrieved (generation false decline)",
  "Notre Dame 2022 rushing leader: wrong player (28 yards) when the leader had 36",
  "Record chunks: two touchdown-pass questions failed",
  "Self-RAG: same accuracy, 2.2x cost, so it is off",
  "Limits: templated questions, one run each, no human ratings yet"]);

s = slide("Monitoring, cost and operations");
bullets(s, ["Prometheus metrics, JSON logs without user text, live /dashboard, versions on every response",
  "Cost: about $0.0006 per query; daily cap of 100 queries and per-client rate limit bound spend",
  "Exact-match cache keyed on role and grants; prebuilt index in CI",
  "CI: tests, dependency audit, non-root image smoke test; Evaluation workflow with regression gate",
  "Free single instance sleeps when idle; limiter and cache are per process"]);

s = slide("Responsible AI");
bullets(s, ["Model card: intended use, evaluation, limitations, bias findings",
  "Public student-athlete and coach data only; no inference about individuals; betting and private questions declined",
  "Bias: redactor missed accented, apostrophe and non-Latin names until fixed; football roster-lookup audit: all groups 100% (212 questions; easy questions, small groups)",
  "Source bias: the data are what goheels.com chooses to publish"]);

s = slide("Takeaways and next steps");
bullets(s, ["A cloud-hosted, secured, evaluated football RAG assistant, with honest numbers: 97.1% on held-out questions",
  "Hybrid search plus pre-ranking access control and query routing did the heavy lifting",
  "Next: human ratings, a messier question set, persona and harder-question bias tests, shared state before any scale-out"]);

pptx.writeFile({ fileName: path.join(__dirname, "..", "docs", "Final_Presentation.pptx") }).then((f) => console.log("wrote", f));
