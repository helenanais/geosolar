"""Fig. 4: EU trade-off between supply cost, geopolitical risk and supply concentration (Monte Carlo and scenarios)."""
import matplotlib as mpl
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from numpy.polynomial.polynomial import polyfit
from scipy.spatial import ConvexHull

from common import EU, MC_RUNS, SCENARIOS, output_path, read_mc, read_scenario, set_style

set_style()
mpl.rcParams.update({"axes.labelsize": 18, "xtick.labelsize": 18, "ytick.labelsize": 18, "legend.fontsize": 18,
                     "figure.titlesize": 22})

RUNS = MC_RUNS[:-1]  # runs 1 to 499, as in the published figure


def eu_point(imports, assembly):
    """EU supply cost per kW, geopolitical risk (scaled by 1e-10) and supply concentration."""
    eu = imports[imports["Import Country"] == EU]
    quantity = eu["Total Import Quantity [GW]"].sum() + assembly["Assembly Quantity [GW]"].sum()
    return {"cost": (eu["Objective Cost [MUSD]"].sum() * 1e6) / (quantity * 1e6),
            "risk": eu["Objective Risk"].sum() / 1e10,
            "conc": eu["Objective Concentration"].sum()}


mc, assembly_cost = [], []
for run in RUNS:
    assembly = read_mc(run, "assembly")
    mc.append(eu_point(read_mc(run, "import_country"), assembly))
    assembly_cost.append((assembly["Total Assembly Cost [MUSD]"].sum() * 1e6)
                         / (assembly["Assembly Quantity [GW]"].sum() * 1e6))
mc = pd.DataFrame(mc)
scen = pd.DataFrame([{"name": s, **eu_point(read_scenario(s, "import_country"), read_scenario(s, "assembly"))}
                     for s in SCENARIOS])
asm_min, asm_max = min(assembly_cost), max(assembly_cost)

cmap = mcolors.LinearSegmentedColormap.from_list(
    "VioletBlueHybrid", ["#e8ebfa", "#b5c3f0", "#8b8ee0", "#6249b5", "#2f165f"])
norm = mcolors.Normalize(vmin=mc["conc"].min(), vmax=mc["conc"].max())

fig, ax = plt.subplots(figsize=(12, 8))

# EU assembly cost range
ax.add_patch(Rectangle((0, asm_min), 20, asm_max - asm_min, facecolor="#c6d8ff", edgecolor="black",
                       linestyle="--", linewidth=1.4, alpha=0.35, zorder=-5))
ax.axhline(asm_min, color="black", linestyle="--", lw=1.2, zorder=-4)
ax.axhline(asm_max, color="black", linestyle="--", lw=1.2, zorder=-4)

# Monte Carlo runs
ax.scatter(mc["risk"], mc["cost"], s=200, c=mc["conc"], cmap=cmap, norm=norm, edgecolor="black", alpha=0.9,
           zorder=5)

# linear trend of the Monte Carlo runs
b, m = polyfit(mc["risk"], mc["cost"], 1)
x_line = np.linspace(mc["risk"].min(), mc["risk"].max(), 200)
y_line = m * x_line + b
ax.plot(x_line, y_line, color="#2c1461", linewidth=2.8, linestyle="-", alpha=0.9, zorder=7,
        label="Trendline (Monte Carlo)")
corr = np.corrcoef(mc["risk"], mc["cost"])[0, 1]

# import cost range: convex hull of the Monte Carlo runs
points = mc[["risk", "cost"]].values
hull = ConvexHull(points)
vertices = np.append(hull.vertices, hull.vertices[0])
ax.fill(points[vertices, 0], points[vertices, 1], color="#d5c6ef", hatch="//", alpha=0.7, zorder=2)
ax.plot(points[vertices, 0], points[vertices, 1], "--", color="#9773c9", lw=1.6, alpha=0.99, zorder=3)

# scenarios
ax.scatter(scen["risk"], scen["cost"], s=420, c=scen["conc"], cmap=cmap, norm=norm, marker="D", edgecolor="black",
           linewidth=2.5, zorder=8)
for _, row in scen.iterrows():
    right = row["risk"] > 9.2
    ax.text(row["risk"] - 0.2 if right else row["risk"] + 0.25, row["cost"] + 5, row["name"],
            ha="right" if right else "left", va="center", fontsize=18, weight="bold", color="black",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.7, pad=1.0), zorder=9)

sm = ScalarMappable(cmap=cmap, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax)
cbar.set_label("Supply Concentration (HHI) for the EU", fontsize=22, labelpad=15)
cbar.ax.tick_params(labelsize=18)

ax.set_xlabel("Geopolitical Risk for the EU (×10⁻¹⁰)", fontsize=22)
ax.set_ylabel("Supply Costs for the EU (USD/kW)", fontsize=22)
ax.tick_params(axis="both", labelsize=18)
ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:.0f}"))
ax.set_xlim(-0.05, 20)
ax.grid(True, linestyle="--", alpha=0.7)

legend_elements = [
    Rectangle((0, 0), 1, 1, facecolor="#c6d8ff", edgecolor="black", linestyle="--", linewidth=1.2, alpha=0.4,
              label="EU Assembly Cost Range"),
    Rectangle((0, 0), 1, 1, facecolor="#b8a3e0", edgecolor="#5f3a94", linestyle="--", linewidth=1.6, alpha=0.7,
              label="Import Cost Range"),
    Line2D([0], [0], marker="o", color="black", label="Monte Carlo Runs", markerfacecolor="#8b8ee0",
           markersize=10, linestyle="None"),
    Line2D([0], [0], marker="D", color="black", label="Scenario Points", markerfacecolor="#8b8ee0",
           markersize=11, linestyle="None"),
    Line2D([0], [0], color="#2c1461", lw=2.8, label="Trendline (Monte Carlo)"),
]
ax.text(x_line.max() - 1, y_line.max() - 60, f"R = {corr:.2f}", fontsize=18, color="#2c1461", weight="bold",
        bbox=dict(facecolor="white", edgecolor="none", alpha=0.7, pad=1.0), zorder=10)
leg = ax.legend(handles=legend_elements, loc="upper right", frameon=True, fontsize=17, handlelength=1.8)
leg.get_frame().set_edgecolor("black")
leg.get_frame().set_linewidth(1.0)

plt.tight_layout()
plt.savefig(output_path("fig4_mc_tradeoff.png"), dpi=400, bbox_inches="tight")
plt.close()
print(f"R = {corr:.2f}")
