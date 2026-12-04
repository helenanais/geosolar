"""Fig. 2: EU supply composition (internal supply and imports) in CP 2024 and the 2030 scenarios."""
import matplotlib.pyplot as plt
import numpy as np

from common import EU, SCENARIOS, output_path, read_scenario, set_style

set_style()

internal, imported = [], []
for scenario in SCENARIOS:
    flows = read_scenario(scenario, "trade_flows_modules")
    to_eu = flows[flows["Import Country"] == EU]
    internal.append(to_eu[to_eu["Export Country"] == EU]["Module Import Quantity [GW]"].sum())
    imported.append(to_eu[to_eu["Export Country"] != EU]["Module Import Quantity [GW]"].sum())

x = np.arange(len(SCENARIOS))
fig, ax = plt.subplots(figsize=(5.5, 4.5))
ax.bar(x, internal, 0.6, label="Internal Supply", color="#8ecae6", edgecolor="black", linewidth=0.5)
ax.bar(x, imported, 0.6, bottom=internal, label="Import Dependence", color="#014f86", edgecolor="black",
       linewidth=0.5)

# share of imports in EU demand
for i in range(len(x)):
    total = imported[i] + internal[i]
    if total > 0:
        ax.text(x[i], internal[i] + imported[i] / 2, f"{int(imported[i] / total * 100)}%", ha="center",
                va="center", fontsize=12, color="white")

ax.set_xticks(x)
ax.set_xticklabels(list(SCENARIOS), ha="center")
ax.text(x[0], -10, "2024", ha="center", va="top", fontsize=12, color="black")
ax.text(np.mean(x[1:]), -10, "2030", ha="center", va="top", fontsize=12, color="black")
ax.set_ylabel("Installed Solar PV Modules (GW) - EU", fontsize=15)
ax.grid(True, axis="y", linestyle="--", alpha=0.5)

handles, labels = ax.get_legend_handles_labels()
ax.legend(handles[::-1], labels[::-1], loc="lower right", frameon=True, fontsize=12, facecolor="white",
          edgecolor="black")
for spine in ax.spines.values():
    spine.set_linewidth(0.6)

plt.tight_layout(pad=1.2)
plt.savefig(output_path("fig2_eu_supply.png"), dpi=300)
plt.close()
