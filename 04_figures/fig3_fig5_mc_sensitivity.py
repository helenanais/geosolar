"""Fig. 3: Monte Carlo parameters vs EU internal supply. Fig. 5: EU objective weights vs EU supply cost."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import EU, MC_RUNS, output_path, read_mc

ASSEMBLY = ["Electricity", "Labor", "Depreciation", "Maintenance", "Operating Margin", "RD SGA"]
FS = 22

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI Light", "Segoe UI", "Arial"],
    "mathtext.fontset": "dejavusans",
    "axes.edgecolor": "black",
    "xtick.direction": "in",
    "ytick.direction": "in",
})


def load_eu_runs():
    """EU result and EU sampled inputs of every Monte Carlo run."""
    rows = []
    for run in MC_RUNS:
        eu = read_mc(run, "import_country")
        eu = eu[eu["Import Country"] == EU]
        inputs = read_mc(run, "inputs_detailed")
        to_eu = inputs[inputs["Import Country"] == EU].groupby("Parameter")["Value"].mean().to_dict()
        from_eu = inputs[inputs["Export Country"] == EU].groupby("Parameter")["Value"].mean().to_dict()
        rows.append({
            "internal_supply": eu["Self-Sufficiency Rate [%]"].mean(),
            "cost_busd": eu["Objective Cost [MUSD]"].sum() / 1000,
            "premium": 100 * to_eu.get("Max Premium (USD/W)", np.nan),
            "tariff": 100 * to_eu.get("Trade Tariff (%)", np.nan),
            "capacity": from_eu.get("Production Capacity Module (GW)", np.nan),
            "utilization": 100 * from_eu.get("Utilization Rate Max", np.nan),
            "assembly_index": np.nanmean([from_eu.get(f"Assembly Cost - {c}", np.nan) for c in ASSEMBLY]),
            "U1": to_eu.get("U1", np.nan), "U2": to_eu.get("U2", np.nan), "U3": to_eu.get("U3", np.nan),
        })
    df = pd.DataFrame(rows)
    # assembly cost as deviation from its mean over all runs
    df["assembly"] = 100 * (df["assembly_index"] / df["assembly_index"].mean() - 1)
    return df


def scatter_panel(x, y, xlabel, ylabel, color, fname, xlim, ylim):
    x, y = np.asarray(x, float), np.asarray(y, float)
    fig, ax = plt.subplots(figsize=(6, 5.5))
    fig.subplots_adjust(left=0.2, right=0.96, bottom=0.2, top=0.96)
    ax.scatter(x, y, s=70, color=color, alpha=0.9, edgecolor="black", linewidth=0.5)
    slope, intercept = np.polyfit(x, y, 1)
    r2 = float(np.corrcoef(x, y)[0, 1]) ** 2
    xs = np.linspace(np.nanmin(x), np.nanmax(x), 100)
    ax.plot(xs, intercept + slope * xs, color="black", linestyle="--", lw=1.4, alpha=0.9)
    label = "$R^2$ < 0.01" if r2 < 0.01 else f"$R^2$ = {r2:.2f}"
    ax.text(0.05, 0.9, label, transform=ax.transAxes, fontsize=FS - 2, ha="left", zorder=5,
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.8, pad=2))
    for spine in ax.spines.values():
        spine.set_edgecolor("black")
        spine.set_linewidth(1.2)
    ax.set_xlabel(xlabel, fontsize=FS)
    ax.set_ylabel(ylabel, fontsize=FS)
    ax.tick_params(axis="both", labelsize=FS - 2)
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    fig.savefig(output_path(fname), dpi=400)
    plt.close(fig)
    print(f"{fname}: R2 = {r2:.2f}")


df = load_eu_runs()

# Fig. 3 (a) to (e)
fig3 = [
    ("premium", r"Policy premium $\bar{P}^{\mathrm{PREM}}_{\mathrm{EU}}$ [%]", "fig3a_premium.png", (0, 20)),
    ("tariff", r"Trade tariff $\tau^{\mathrm{TRADE}}_{e,\mathrm{EU}}$ [%]", "fig3b_tariff.png", (0, 55)),
    ("assembly", r"Assembly cost $c^{\mathrm{ASM}}_{\mathrm{EU}}$ [%]", "fig3c_assembly.png", (-20, 20)),
    ("capacity", r"Production capacity $\bar{Q}^{\mathrm{MOD}}_{\mathrm{EU}}$ [GW]", "fig3d_capacity.png", (18, 32)),
    ("utilization", r"Max. utilization $\bar{U}^{\mathrm{UTIL}}_{\mathrm{EU}}$ [%]", "fig3e_utilization.png",
     (78, 102)),
]
for col, xlabel, fname, xlim in fig3:
    scatter_panel(df[col], df["internal_supply"], xlabel, "EU internal supply [%]", "#c9def4", fname, xlim,
                  (-2, 48))

# Fig. 5 (a) to (c)
fig5 = [
    ("U1", r"Cost weight $U_{c,\mathrm{EU}}$", "#c9def4", "fig5a_cost_weight.png"),
    ("U2", r"Risk weight $U_{g,\mathrm{EU}}$", "#f5ccd4", "fig5b_risk_weight.png"),
    ("U3", r"Diversification weight $U_{s,\mathrm{EU}}$", "#b8a4c9", "fig5c_diversification_weight.png"),
]
for col, xlabel, color, fname in fig5:
    scatter_panel(df[col], df["cost_busd"], xlabel, "EU supply cost [billion USD]", color, fname, (0, 1), (12, 28))
