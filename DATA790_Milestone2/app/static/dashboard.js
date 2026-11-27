const fmt = (n, d = 0) => Number(n).toLocaleString(undefined, { maximumFractionDigits: d });
async function refresh() {
  try {
    let token = "";
    try { token = sessionStorage.getItem("ops_token") || ""; } catch (_) {}
    const res = await fetch("/metrics/summary", token ? { headers: { Authorization: "Bearer " + token } } : {});
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const m = await res.json();
    document.getElementById("build").textContent =
      Object.entries(m.build).map(([k, v]) => `${k}=${v}`).join(" · ");
    const tiles = [
      ["Requests", fmt(m.requests)], ["Error rate", (m.error_rate * 100).toFixed(2) + "%"],
      ["p50 latency", fmt(m.latency_ms.p50) + " ms"], ["p95 latency", fmt(m.latency_ms.p95) + " ms"],
      ["Tokens", fmt(m.tokens.prompt + m.tokens.completion)], ["Total cost", "$" + m.cost_usd.toFixed(5)],
      ["Cost / request", "$" + m.cost_per_request_usd.toFixed(6)],
      ["Cache hit rate", (m.cache.hit_rate * 100).toFixed(1) + "%"],
    ];
    document.getElementById("tiles").replaceChildren(...tiles.map(([k, v]) => {
      const d = document.createElement("div"); d.className = "tile";
      const a = document.createElement("div"); a.className = "k"; a.textContent = k;
      const b = document.createElement("div"); b.className = "v"; b.textContent = v;
      d.append(a, b); return d;
    }));
    document.getElementById("outcomes").replaceChildren(...Object.entries(m.outcomes).map(([k, v]) => {
      const tr = document.createElement("tr");
      const a = document.createElement("td"); a.textContent = k;
      const b = document.createElement("td"); b.textContent = fmt(v);
      tr.append(a, b); return tr;
    }));
  } catch (e) { document.getElementById("build").textContent = "metrics unavailable: " + e.message; }
}
refresh(); setInterval(refresh, 5000);
document.getElementById("token").addEventListener("change", (e) => {
  try { sessionStorage.setItem("ops_token", e.target.value.trim()); } catch (_) {}
  refresh();
});
