"""Figures for the report: python scripts/make_figures.py (needs matplotlib)."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / "docs" / "figures"; OUT.mkdir(exist_ok=True)
NAVY, SKY, RED, GREY, TEAL = "#13294B", "#4B9CD3", "#B42318", "#6B7280", "#1C7C7D"

# 1 architecture
fig, ax = plt.subplots(figsize=(9, 4.6)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 52)
def box(x, y, w, h, t, c, tc="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2", fc=c, ec="none"))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8, color=tc, wrap=True)
def arrow(x1, y1, x2, y2): ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="->", color=GREY, lw=1.2))
row1 = [("User / browser", NAVY), ("Auth, rate limit,\ndaily cap", RED), ("Input gateway:\nvalidate, injection\nrules, PII", RED), ("Cache\n(role-scoped)", GREY), ("LLM guard\n(fails closed)", RED)]
for i, (t, c) in enumerate(row1):
    box(2 + i * 19.5, 34, 16, 12, t, c)
    if i: arrow(2 + i * 19.5 - 3.5, 40, 2 + i * 19.5, 40)
row2 = [("Hybrid retrieval:\nBM25 + vectors,\naccess/season/type", TEAL), ("Retrieval gateway:\nper-chunk access,\nquarantine, PII", RED), ("UNC AI Gateway\ngpt-4o-mini", SKY), ("Output gateway:\nre-screen, redact", RED), ("Answer +\ncited passages", NAVY)]
for i, (t, c) in enumerate(row2):
    box(2 + i * 19.5, 12, 16, 12, t, c)
    if i: arrow(2 + i * 19.5 - 3.5, 18, 2 + i * 19.5, 18)
box(2, 1, 96, 6, "Logs and Prometheus metrics record metadata only (never question text)  |  /dashboard  |  versions on every response", "#E8EEF4", NAVY)
ax.text(50, 49.5, "Request path (red = security control)", ha="center", fontsize=10, color=NAVY, weight="bold")
# link row1 end to row2 start
ax.plot([90, 90], [34, 30], color=GREY, lw=1.2); ax.plot([90, 10], [30, 30], color=GREY, lw=1.2); ax.annotate("", (10, 24.3), (10, 30), arrowprops=dict(arrowstyle="->", color=GREY, lw=1.2))
fig.savefig(OUT / "architecture.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# 2 retrieval comparison
cfg = ["fixed", "record", "section"]; modes = ["keyword", "vector", "hybrid"]
hit5 = {"fixed": [.877, .740, .781], "record": [.890, .973, .932], "section": [.945, .836, .904]}
mrr = {"fixed": [.796, .678, .715], "record": [.779, .844, .861], "section": [.852, .813, .884]}
fig, axs = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for ax, data, title in ((axs[0], hit5, "hit@5"), (axs[1], mrr, "MRR")):
    for j, (m, col) in enumerate(zip(modes, (GREY, SKY, NAVY))):
        vals = [data[c][j] for c in cfg]
        b = ax.bar([i + (j - 1) * 0.26 for i in range(3)], vals, 0.25, color=col, label=m)
        for r, v in zip(b, vals): ax.text(r.get_x() + r.get_width() / 2, v + .01, f"{v:.2f}", ha="center", fontsize=6.5)
    ax.set_xticks(range(3)); ax.set_xticklabels(cfg); ax.set_ylim(0.5, 1.05); ax.set_title(title, fontsize=10, color=NAVY)
    ax.spines[["top", "right"]].set_visible(False)
axs[0].legend(fontsize=8, frameon=False, loc="lower right"); axs[0].set_ylabel("score (73 answerable questions)")
fig.tight_layout(); fig.savefig(OUT / "retrieval.png", dpi=170); plt.close(fig)

# 3 accuracy by category (section + hybrid)
cats = ["roster\ncount", "roster\nposition", "roster\nhometown", "game\nscore", "season\nrecord", "season\nleader", "coaches", "box\nleader", "unanswer-\nable"]
run1 = [1, 1, 1, 1, 1, .75, 1, 1, .9]; run2 = [1] * 9
fig, ax = plt.subplots(figsize=(9, 3.2))
ax.bar([i - .2 for i in range(9)], run1, .38, color=GREY, label="run 1 (before routing fix)")
ax.bar([i + .2 for i in range(9)], run2, .38, color=NAVY, label="run 2 (after)")
ax.set_xticks(range(9)); ax.set_xticklabels(cats, fontsize=7.5); ax.set_ylim(0.5, 1.05); ax.set_ylabel("accuracy")
ax.legend(fontsize=8, frameon=False, loc="lower left"); ax.spines[["top", "right"]].set_visible(False)
ax.set_title("Main set (83 questions), section chunks + hybrid search", fontsize=10, color=NAVY)
fig.tight_layout(); fig.savefig(OUT / "categories.png", dpi=170); plt.close(fig)

# 4 accuracy vs cost
fig, ax = plt.subplots(figsize=(6.2, 3.4))
pts = [("main, section", .0006, 1.000, NAVY), ("main, record", .0002, .976, SKY), ("held-out, section", .0006, .971, NAVY), ("held-out, record", .0002, .956, SKY)]
for n, c, a, col in pts:
    ax.scatter(c * 1000, a, s=90, color=col); ax.annotate(n, (c * 1000, a), textcoords="offset points", xytext=(6, -3), fontsize=8)
ax.set_xlabel("cost per query (US$ per 1,000 queries)"); ax.set_ylabel("accuracy"); ax.set_xlim(0, 0.9); ax.set_ylim(.94, 1.01)
ax.spines[["top", "right"]].set_visible(False); ax.set_title("Accuracy versus cost (hybrid search, LLM guard on)", fontsize=10, color=NAVY)
fig.tight_layout(); fig.savefig(OUT / "cost.png", dpi=170); plt.close(fig)
print("ok")
