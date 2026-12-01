"""Regenerate report/slide figures from the measured JSON reports."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "figures"
NAVY, TEAL, CORAL, GREY, LIGHT = "#13294B", "#1C7C7D", "#D1495B", "#6B7280", "#E8EEF4"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})


def box(ax, x, y, w, h, text, fc=LIGHT, ec=NAVY, tc=NAVY, fs=10, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=tc, fontsize=fs,
            fontweight="bold" if bold else "normal", linespacing=1.3)


def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.4))


def architecture():
    fig, ax = plt.subplots(figsize=(11, 6.2)); ax.set_xlim(0, 11); ax.set_ylim(-0.3, 6.2); ax.axis("off")
    box(ax, 0.2, 5.2, 2.2, 0.8, "User / UI\nHTTPS", fc="white")
    box(ax, 3.0, 5.2, 3.0, 0.8, "Azure Container Apps ingress\nautoscale 1-5 replicas", fc="white")
    box(ax, 6.6, 5.2, 2.2, 0.8, "Auth + rate limit\nJWT roles, per-identity", fc="white")
    arrow(ax, 2.4, 5.6, 3.0, 5.6); arrow(ax, 6.0, 5.6, 6.6, 5.6)
    ax.text(0.2, 4.75, "FastAPI service (one container per replica)", color=GREY, fontsize=10)
    ax.add_patch(FancyBboxPatch((0.2, 0.55), 8.6, 4.05, boxstyle="round,pad=0.02,rounding_size=0.1",
                                fc="none", ec=GREY, lw=1, ls="--"))
    box(ax, 0.5, 3.4, 2.4, 0.95, "Input gateway\nvalidate, injection rules,\nPII redaction", fc="#FBE3E6", ec=CORAL, tc=NAVY)
    box(ax, 3.3, 3.4, 2.4, 0.95, "Scope-safe cache\nkey = role + grants +\nversions + text", fc="white")
    box(ax, 6.1, 3.4, 2.4, 0.95, "LLM injection guard\nsemantic check,\nfails closed", fc="#FBE3E6", ec=CORAL)
    arrow(ax, 2.9, 3.87, 3.3, 3.87); arrow(ax, 5.7, 3.87, 6.1, 3.87)
    box(ax, 0.5, 1.95, 2.4, 0.95, "Retrieval\nChroma + ACL prefilter", fc=LIGHT)
    box(ax, 3.3, 1.95, 2.4, 0.95, "Retrieval gateway\nACL recheck, poison\nquarantine, PII redaction", fc="#FBE3E6", ec=CORAL)
    box(ax, 6.1, 1.95, 2.4, 0.95, "Generation\ngpt-4o-mini, untrusted-\ndata prompt", fc=LIGHT)
    arrow(ax, 7.3, 3.4, 1.7, 2.9); arrow(ax, 2.9, 2.42, 3.3, 2.42); arrow(ax, 5.7, 2.42, 6.1, 2.42)
    box(ax, 0.5, 0.75, 4.0, 0.75, "Output gateway\ninjection re-screen, PII and secret redaction", fc="#FBE3E6", ec=CORAL)
    box(ax, 4.9, 0.75, 3.6, 0.75, "Answer + source chunk ids", fc="white")
    arrow(ax, 7.3, 1.95, 3.5, 1.5); arrow(ax, 4.5, 1.12, 4.9, 1.12)
    box(ax, 9.2, 3.4, 1.6, 0.95, "UNC AI Gateway\nAzure OpenAI", fc=NAVY, tc="white", bold=True, fs=9)
    ax.annotate("", xy=(9.2, 3.9), xytext=(8.5, 3.9), arrowprops=dict(arrowstyle="<|-|>", color=NAVY, lw=1.2))
    ax.annotate("", xy=(9.2, 3.6), xytext=(8.5, 2.5), arrowprops=dict(arrowstyle="<|-|>", color=NAVY, lw=1.2))
    box(ax, 9.2, 1.7, 1.6, 1.2, "JSON logs,\nPrometheus\nmetrics,\naudit events", fc="white", fs=9)
    box(ax, 9.2, 0.2, 1.6, 1.2, "Log Analytics\nalerts, dashboard", fc="white", fs=9)
    arrow(ax, 8.8, 2.3, 9.2, 2.3); arrow(ax, 10.0, 1.7, 10.0, 1.4)
    box(ax, 0.2, 0.0, 8.6, 0.38, "GitHub Actions: test, scan, build in ACR, Bicep deploy, smoke tests (OIDC, no stored Azure secret)",
        fc="white", ec=GREY, tc=GREY, fs=9)
    fig.savefig(OUT / "architecture.png", dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)


def security():
    labels = ["Rule-tuned set\n(regex + guard)", "Held-out attacks\nregex only", "Held-out attacks\nregex + LLM guard"]
    vals = [40 / 40, 1 / 15, 10 / 15]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    bars = ax.bar(labels, [v * 100 for v in vals], color=[GREY, CORAL, TEAL], width=0.55)
    for b, v, n in zip(bars, vals, ["40/40", "1/15", "10/15"]):
        ax.text(b.get_x() + b.get_width() / 2, v * 100 + 2, f"{v:.0%}  ({n})", ha="center", fontweight="bold", color=NAVY)
    ax.set_ylim(0, 115); ax.set_ylabel("Attacks blocked (%)"); ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Prompt-injection detection: tuned vs unseen attacks", color=NAVY, fontweight="bold", loc="left")
    fig.text(0.01, -0.07, "Small samples (15 held-out). 1/15 benign questions also blocked. Source: reports/redteam_live_results.json",
             fontsize=8, color=GREY)
    fig.savefig(OUT / "security.png", dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)


def cost():
    b = {k: json.loads((ROOT / "reports" / "benchmarks" / f"{k}.json").read_text())["metrics"]["cost_per_query_usd"]
         for k in ("baseline", "cache", "router", "large_only")}
    labels = ["gpt-4o-mini\n(baseline)", "gpt-4o-mini\n+ cache (50% hits)", "Router\n(9% to gpt-4o)", "gpt-4o only"]
    vals = [b["baseline"], b["cache"], b["router"], b["large_only"]]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    bars = ax.bar(labels, [v * 1e6 for v in vals], color=[NAVY, TEAL, GREY, CORAL], width=0.55)
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v * 1e6 * 1.08, f"${v*1e6:.0f}/M", ha="center", fontweight="bold", color=NAVY)
    ax.set_yscale("log"); ax.set_ylim(10, 3000); ax.set_ylabel("Estimated cost per million queries (USD, log)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Cost per query (keyword quality 0.95 for baseline, router and gpt-4o)", color=NAVY, fontweight="bold", loc="left", fontsize=10.5)
    fig.text(0.01, -0.07, "44-request replay of the golden set; Lab 3 price snapshot (estimates). Cache hit rate is an artificial 50%.",
             fontsize=8, color=GREY)
    fig.savefig(OUT / "cost.png", dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    architecture(); security(); cost(); print("figures written to", OUT)
