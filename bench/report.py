# FILE: bench/report.py
import json, math
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

def radar(ax, labels, values):
    angles = [n / float(len(labels)) * 2 * math.pi for n in range(len(labels))]
    angles += angles[:1]
    vals = values + values[:1]
    ax.set_theta_offset(math.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles[:-1], labels)
    ax.set_rlabel_position(0)
    ax.plot(angles, vals)
    ax.fill(angles, vals, alpha=0.1)

def main():
    meta = json.loads(Path("results/latest.json").read_text(encoding="utf-8"))
    m = meta["metrics"]
    labels = ["LGC", "EPS", "ACI", "AAPS", "CCI*", "MSAS"]
    values = [
        m["LGC"]/100.0,
        min(1.0, m["EPS"]/1337.0),
        m["ACI"],
        m["AAPS"],
        float(m["CCI"]),
        m["MSAS"]
    ]
    fig = plt.figure(figsize=(6,6))
    ax = plt.subplot(111, polar=True)
    radar(ax, labels, values)
    plt.title("ZEDLOVE-BENCH — Radar Summary")
    Path("results").mkdir(exist_ok=True)
    outpng = "results/latest_radar.png"
    plt.savefig(outpng, bbox_inches="tight", dpi=160)
    print(f"Wrote {outpng}")

    # simple PDF wrapper using matplotlib backend
    from matplotlib.backends.backend_pdf import PdfPages
    with PdfPages("results/latest_report.pdf") as pdf:
        pdf.savefig(fig, bbox_inches="tight")
    print("Wrote results/latest_report.pdf")

if __name__ == "__main__":
    main()
