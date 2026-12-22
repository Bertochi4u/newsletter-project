"""Build brand-styled infographic PNGs from the "infographics" list in content.json.

Usage:
    python tools/build_infographics.py [content.json]

Each spec:
    {"id": "market-share", "type": "bar|hbar|donut|line",
     "title": "...", "subtitle": "...", "labels": [...], "values": [...],
     "unit": "%", "source": "Source name, year", "highlight": "<label>" (optional)}
For "line", "values" may be a list of numbers (one series). Output: .tmp/infographics/<id>.png
(1200x720, 2x retina for a 600px email). Every chart must carry a source line.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / ".tmp" / "infographics"


def pick_font(*names: str) -> str:
    available = {f.name for f in font_manager.fontManager.ttflist}
    return next((n for n in names if n in available), "DejaVu Sans")


def fmt(v: float, unit: str) -> str:
    s = f"{v:,.0f}" if float(v).is_integer() else f"{v:,.1f}"
    if unit in ("%", "x"):
        return f"{s}{unit}"
    return f"{unit}{s}" if unit in ("$", "€", "£") else (f"{s} {unit}".strip())


def build(spec: dict, brand: dict) -> Path:
    col = brand["colors"]
    heading = pick_font("Georgia", "DejaVu Serif")
    body = pick_font("Segoe UI", "Arial", "DejaVu Sans")
    labels, values, unit = spec["labels"], spec["values"], spec.get("unit", "")
    highlight = spec.get("highlight")
    palette = col["chart"]

    fig = plt.figure(figsize=(6, 3.6), dpi=200, facecolor=col["card"])
    ax = fig.add_axes([0.07, 0.19, 0.88, 0.50])
    ax.set_facecolor(col["card"])

    t = spec["type"]
    if t in ("bar", "hbar"):
        top = max(values)
        colors = [
            col["gold"] if (l == highlight if highlight else v == top) else col["charcoal"]
            for l, v in zip(labels, values)
        ]
        if t == "bar":
            bars = ax.bar(labels, values, color=colors, width=0.6)
            for b, v in zip(bars, values):
                ax.text(b.get_x() + b.get_width() / 2, v, fmt(v, unit), ha="center", va="bottom",
                        fontsize=10.8, fontweight="bold", color=col["ink"], family=body)
            ax.set_ylim(0, top * 1.18)
            ax.yaxis.set_visible(False)
        else:
            ax.set_position([0.26, 0.19, 0.68, 0.50])  # leave room for category labels
            ys = range(len(labels))[::-1]
            bars = ax.barh(list(ys), values, color=colors, height=0.6)
            ax.set_yticks(list(ys), labels)
            for b, v in zip(bars, values):
                ax.text(v, b.get_y() + b.get_height() / 2, " " + fmt(v, unit), ha="left", va="center",
                        fontsize=10.8, fontweight="bold", color=col["ink"], family=body)
            ax.set_xlim(0, top * 1.2)
            ax.xaxis.set_visible(False)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(col["border"])
        ax.tick_params(colors=col["muted"], labelsize=10.8, length=0)
    elif t == "donut":
        wedges, _ = ax.pie(values, colors=palette[: len(values)], startangle=90, counterclock=False,
                           wedgeprops={"width": 0.38, "edgecolor": col["card"], "linewidth": 2})
        total = sum(values)
        ax.text(0, 0, fmt(total, unit) if spec.get("show_total") else "", ha="center", va="center",
                fontsize=18.9, fontweight="bold", family=heading, color=col["ink"])
        ax.legend(wedges, [f"{l}  {fmt(v, unit)}" for l, v in zip(labels, values)], loc="center left",
                  bbox_to_anchor=(1.0, 0.5), frameon=False, fontsize=10.8, labelcolor=col["ink"])
        ax.set_position([0.08, 0.16, 0.42, 0.50])
    elif t == "line":
        ax.plot(labels, values, color=col["gold"], linewidth=2.6, marker="o", markersize=5,
                markerfacecolor=col["charcoal"], markeredgecolor=col["gold"])
        ax.fill_between(range(len(values)), values, min(values) * 0.9, color=col["gold"], alpha=0.12)
        ax.annotate(fmt(values[-1], unit), (len(values) - 1, values[-1]), textcoords="offset points",
                    xytext=(0, 9), ha="center", fontsize=10.8, fontweight="bold", color=col["ink"])
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(col["border"])
        ax.tick_params(colors=col["muted"], labelsize=10.8, length=0)
        ax.grid(axis="y", color=col["border"], linewidth=0.6)
        ax.set_axisbelow(True)
    else:
        raise ValueError(f"Unknown chart type: {t}")

    for lbl in ax.get_xticklabels() + ax.get_yticklabels():
        lbl.set_family(body)

    title = fig.text(0.08, 0.93, spec["title"], fontsize=17.6, fontweight="bold", family=heading, color=col["ink"], va="top")
    # Shrink the title until it fits inside the right margin (never clip it).
    fig.canvas.draw()
    limit = fig.bbox.width * 0.94
    while title.get_window_extent().x1 > limit and title.get_fontsize() > 10:
        title.set_fontsize(title.get_fontsize() - 0.5)
        fig.canvas.draw()
    if spec.get("subtitle"):
        fig.text(0.08, 0.84, spec["subtitle"], fontsize=11.5, family=body, color=col["muted"], va="top")
    fig.text(0.08, 0.04, "Source: " + spec["source"], fontsize=8.8, family=body, color=col["muted"], va="bottom")
    fig.text(0.94, 0.04, brand["name"], fontsize=8.8, family=heading, color=col["gold_dark"], ha="right", va="bottom")
    fig.add_artist(plt.Line2D([0.08, 0.94], [0.075, 0.075], color=col["gold"], linewidth=1.2))

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{spec['id']}.png"
    fig.savefig(path, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def main() -> None:
    content_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".tmp" / "content.json"
    content = json.loads(content_path.read_text(encoding="utf-8"))
    brand = json.loads((ROOT / "config" / "brand.json").read_text(encoding="utf-8"))
    specs = content.get("infographics", [])
    if not specs:
        print("No infographics in content.json")
        return
    for spec in specs:
        if not spec.get("source"):
            sys.exit(f"Infographic '{spec.get('id')}' has no source; every chart must cite one.")
        if len(spec["labels"]) != len(spec["values"]):
            sys.exit(f"Infographic '{spec['id']}': labels and values differ in length.")
        print("Wrote", build(spec, brand))


if __name__ == "__main__":
    main()
