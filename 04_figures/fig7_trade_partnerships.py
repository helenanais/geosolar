"""Fig. 7: trade partnership frequency across all Monte Carlo runs."""
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap

from common import MC_RUNS, output_path, read_mc, set_style

set_style()

pairs = []
for run in MC_RUNS:
    flows = read_mc(run, "trade_flows_modules")
    flows = flows[flows["Module Import Quantity [GW]"] > 0]
    pairs += list(zip(flows["Export Country"], flows["Import Country"]))

# share of runs in which an exporter supplies an importer
count = pd.DataFrame(pairs, columns=["Export", "Import"]).groupby(["Export", "Import"]).size()
frequency = (100 * count / len(MC_RUNS)).rename("Frequency").reset_index()
pivot = frequency.pivot(index="Export", columns="Import", values="Frequency").fillna(0)
pivot = pivot.reindex(sorted(pivot.index), axis=0).reindex(sorted(pivot.columns), axis=1)
annot = pivot.map(lambda x: "-" if x == 0 else f"{x:.1f}")

cmap = LinearSegmentedColormap.from_list("blue_soft", ["#F7FBFF", "#DCEAFB", "#64A9F3", "#0D47A1"])
fig, ax = plt.subplots(figsize=(12, 10))
sns.heatmap(pivot, cmap=cmap, linewidths=0.5, linecolor="white", annot=annot, fmt="", annot_kws={"fontsize": 18},
            vmin=0, vmax=100, cbar_kws={"orientation": "horizontal", "pad": 0.05, "shrink": 0.9, "aspect": 40},
            ax=ax)
for text in ax.texts:
    value = float(text.get_text()) if text.get_text() != "-" else 0
    text.set_color("white" if value > 50 else "black")

ax.set_xticks(ax.get_xticks() + 0.1)
ax.set_xticklabels(pivot.columns, rotation=90, ha="right", va="bottom", fontsize=18)
ax.set_yticklabels(pivot.index, rotation=0, fontsize=18)
ax.xaxis.tick_top()
ax.xaxis.set_label_position("top")
fig.subplots_adjust(top=0.84)
ax.set_xlabel("Importer", fontsize=18, labelpad=40)
ax.set_ylabel("Exporter", fontsize=18, labelpad=40)

cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=18)
cbar.set_label("Trade Partnership Frequency (%)", fontsize=18, labelpad=20)
cbar.outline.set_visible(False)

fig.tight_layout(rect=[0.05, 0.08, 0.95, 0.88])
plt.savefig(output_path("fig7_trade_partnerships.png"), dpi=400)
plt.close()
