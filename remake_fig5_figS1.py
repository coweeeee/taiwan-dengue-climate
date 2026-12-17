"""Rebuilds Figure 5 (county map) and Figure S1 from the summary tables. Run after make_figures.py."""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

plt.rcParams.update({"figure.dpi": 200, "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False})
SRC = "Data: Taiwan CDC open data (confirmed dengue cases since 1998). Analysis: author."

d = pd.read_csv("figures/local_cases_by_county_year.csv", index_col=0)
d = d.reindex(range(d.index.min(), d.index.max() + 1), fill_value=0)  # add 2021 (no local cases)
NORTH = ["Taipei", "New Taipei", "Keelung", "Taoyuan", "Hsinchu City", "Hsinchu County", "Yilan"]
CENTRAL = ["Miaoli", "Taichung", "Changhua", "Nantou", "Yunlin"]
SOUTH = ["Chiayi City", "Chiayi County", "Tainan", "Kaohsiung", "Pingtung"]

# approximate population-centre coordinates (lat, lon) of each county/city
XY = {"Taipei": (25.06, 121.56), "New Taipei": (24.93, 121.66), "Keelung": (25.13, 121.74),
      "Taoyuan": (24.93, 121.22), "Hsinchu City": (24.80, 120.97), "Hsinchu County": (24.72, 121.15),
      "Yilan": (24.70, 121.73), "Miaoli": (24.52, 120.88), "Taichung": (24.18, 120.72),
      "Changhua": (24.00, 120.48), "Nantou": (23.88, 120.90), "Yunlin": (23.70, 120.38),
      "Chiayi City": (23.48, 120.45), "Chiayi County": (23.40, 120.30), "Tainan": (23.05, 120.25),
      "Kaohsiung": (22.68, 120.38), "Pingtung": (22.55, 120.60), "Hualien": (23.85, 121.55),
      "Taitung": (22.80, 121.12), "Penghu": (23.57, 119.58)}
# rough coastline of Taiwan's main island (illustrative only)
COAST = [(121.54, 25.30), (121.80, 25.18), (121.93, 25.02), (121.83, 24.85), (121.78, 24.55),
         (121.62, 24.10), (121.48, 23.55), (121.30, 23.05), (121.05, 22.70), (120.88, 22.30),
         (120.84, 21.90), (120.70, 21.95), (120.62, 22.30), (120.40, 22.48), (120.22, 22.75),
         (120.08, 23.05), (120.10, 23.45), (120.18, 23.80), (120.42, 24.18), (120.68, 24.58),
         (120.92, 24.86), (121.08, 25.04), (121.30, 25.15)]

# ---------------- Figure 5 ----------------
fig = plt.figure(figsize=(11, 7.2))
gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.45], hspace=0.35, wspace=0.05)

ax = fig.add_subplot(gs[0, :])
yrs = d.index
reg = pd.DataFrame({"South": d[SOUTH].sum(axis=1), "Central": d[CENTRAL].sum(axis=1),
                    "North": d[NORTH].sum(axis=1)})
n_counties = (d > 0).sum(axis=1)
ax.bar(yrs, n_counties, color="#ef8a62", width=0.75)
for y, n in zip(yrs, n_counties):
    if n:
        ax.text(y, n + 0.3, str(n), ha="center", fontsize=6.5)
ax.set_ylabel("Counties/cities with\n≥1 local case")
ax.set_xticks(range(1998, 2027, 2))
ax.set_xlim(1997.3, 2026.7)
ax.set_title("(a) Number of counties/cities reporting locally acquired dengue each year",
             loc="left", fontsize=9)
ax.text(2021, 0.6, "0 local\ncases", ha="center", fontsize=6, color="0.4")

periods = [("2014–2015 outbreaks", [2014, 2015]), ("2023 outbreak", [2023]),
           ("2024–2026 (to Dec 12)", [2024, 2025, 2026])]
scale = 7  # marker area = scale * sqrt(cases)
for i, (lab, ys) in enumerate(periods):
    a = fig.add_subplot(gs[1, i])
    a.add_patch(Polygon([(x, y) for x, y in COAST], closed=True, fc="#f2f2f2", ec="0.6", lw=0.6))
    tot = d.loc[ys].sum()
    for c, n in tot.items():
        if c in XY and n > 0:
            la, lo = XY[c]
            col = "#2166ac" if c in NORTH else ("#999999" if c in CENTRAL else "#b2182b")
            a.scatter(lo, la, s=scale * np.sqrt(n) + 4, color=col, alpha=0.6, ec="white", lw=0.5)
    for c in ["Tainan", "Kaohsiung", "New Taipei", "Yunlin", "Taoyuan"]:
        if tot.get(c, 0) > 0:
            la, lo = XY[c]
            off = (-12, -3) if c == "Taoyuan" else (8, -3)
            a.annotate(f"{c} {int(tot[c]):,}", (lo, la), xytext=off, textcoords="offset points",
                       fontsize=6.5, ha="right" if c == "Taoyuan" else "left")
    if tot.get("Penghu", 0) > 0:
        a.annotate(f"Penghu {int(tot['Penghu'])}", (119.58, 23.57), xytext=(0, 7),
                   textcoords="offset points", fontsize=6, ha="center", color="0.4")
    a.set_xlim(119.4, 122.3); a.set_ylim(21.8, 25.5); a.set_aspect("equal")
    a.set_xticks([]); a.set_yticks([])
    for s in a.spines.values():
        s.set_visible(False)
    north_share = 100 * tot[NORTH].sum() / tot.sum()
    a.set_title(f"({'bcd'[i]}) {lab}\n{int(tot.sum()):,} local cases; {north_share:.1f}% in the North",
                fontsize=8.5)
    if i == 2:
        for n in (10, 1000, 20000):
            a.scatter([], [], s=scale * np.sqrt(n) + 4, color="0.6", alpha=0.6, label=f"{n:,} cases")
        a.scatter([], [], s=40, color="#b2182b", alpha=0.6, label="South")
        a.scatter([], [], s=40, color="#999999", alpha=0.6, label="Central")
        a.scatter([], [], s=40, color="#2166ac", alpha=0.6, label="North")
        fig.legend(*a.get_legend_handles_labels(), frameon=False, fontsize=7, loc="lower center",
                   ncol=6, bbox_to_anchor=(0.5, 0.035), columnspacing=2.5)
fig.suptitle("Figure 5. Geographic distribution of locally acquired dengue in Taiwan, 1998–2026",
             x=0.01, ha="left", fontsize=10.5)
fig.text(0.01, -0.005, "Circles at approximate county population centres; area proportional to √cases. "
         "Coastline approximate. Kinmen and Lienchiang not shown. " + SRC, fontsize=6.5, color="0.4")
fig.savefig("figures/fig5_geography.png", bbox_inches="tight")
plt.close(fig)

# ---------------- Figure S1 ----------------
imp = pd.read_csv("figures/imported_by_country.csv")
imp["country"] = imp["country"].replace({"VIET NAM": "Vietnam", "SRILANKA": "Sri Lanka"}).str.title()
imp = imp.sort_values("n")
fig, ax = plt.subplots(figsize=(6.5, 3.8))
ax.barh(imp["country"], imp["n"], color="#92c5de")
for y, n in enumerate(imp["n"]):
    ax.text(n + 3, y, str(n), va="center", fontsize=7)
ax.set_xlabel("Imported dengue cases (2023 to Dec 12, 2026)")
ax.set_title("Figure S1. Top 10 countries where imported cases were infected",
             loc="left", fontsize=9.5)
fig.text(0.01, 0.005, SRC, fontsize=6.5, color="0.4")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig("figures/figS1_imported_countries.png")
plt.close(fig)
print("done")
