// Untrusted model output is rendered with textContent only (never innerHTML).
const form = document.getElementById("form");
const $ = (id) => document.getElementById(id);

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  $("error").hidden = true;
  $("go").disabled = true;
  try {
    const res = await fetch("/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: $("question").value }),
    });
    const data = await res.json();
    if (!res.ok) {
      const d = data.detail || {};
      throw new Error(d.reason ? `Blocked by security policy (${d.reason})`
                              : (d.error || d || `HTTP ${res.status}`));
    }
    $("answer").textContent = data.answer;
    $("meta").textContent = `support: ${data.support} · ${Math.round(data.total_latency_ms)} ms · ${data.total_tokens} tokens`;
    const list = $("sources");
    list.replaceChildren(...data.sources.map((s) => {
      const li = document.createElement("li");
      li.textContent = `chunk ${s.chunk_id} — ${s.section}`;
      return li;
    }));
    $("result").hidden = false;
  } catch (err) {
    $("result").hidden = true;
    $("error").textContent = String(err.message || err);
    $("error").hidden = false;
  } finally {
    $("go").disabled = false;
  }
});

fetch("/ready").then((r) => r.json()).then((d) => { if (d.demo_mode) $("demo").hidden = false; }).catch(() => {});
