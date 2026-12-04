"""Table 5: EU supply cost by cost category in CP 2024 and its change in the Monte Carlo runs with the lowest and
highest additional cost among all runs that reach the geopolitical risk benchmark (BAU 2030 level).
Also prints the additional cost ranges for both benchmarks (risk at BAU level, supply concentration below 0.15)."""
import pandas as pd

from common import EU, MC_RUNS, output_path, read_mc, read_scenario

CONC_BENCHMARK = 0.15
CATEGORIES = ["Imported modules: price", "Imported modules: trade tariffs", "Imported modules: logistics",
              "EU assembly: components", "EU assembly: other costs", "EU assembly: premium"]
OTHER_COSTS = ["Electricity USD/W", "Labor USD/W", "Depreciation USD/W", "Maintenance USD/W",
               "Operating Margin USD/W", "R&D_SGA USD/W"]


def eu_cost(read):
    """EU supply cost per kW of EU demand by category (Eqs. 4 to 7), with risk and concentration."""
    eu = read("import_country").set_index("Import Country").loc[EU]
    imports = read("module_cost")
    imports = imports[(imports["Import Country"] == EU) & (imports["Export Country"] != EU)]
    q = imports["Quantity [GW]"]
    cost = {CATEGORIES[0]: (q * imports["Base Price [USD/W]"] * 1000).sum(),
            CATEGORIES[1]: (q * imports["Trade Cost [USD/W]"] * 1000).sum(),
            CATEGORIES[2]: (q * imports["Logistics Cost [USD/W]"] * 1000).sum()}
    assembly = read("assembly").set_index("Assembly Country").loc[EU]
    components = assembly["Material Cost [MUSD]"]
    other = assembly[OTHER_COSTS].sum() * assembly["Assembly Quantity [GW]"] * 1000
    cost[CATEGORIES[3]] = components
    cost[CATEGORIES[4]] = other
    cost[CATEGORIES[5]] = assembly["Total Assembly Cost [MUSD]"] - components - other
    # MUSD per GW = USD per kW
    per_kw = {c: v / eu["Demand [GW]"] for c, v in cost.items()}
    per_kw["Total"] = eu["Objective Cost [MUSD]"] / eu["Demand [GW]"]
    return pd.Series({**per_kw, "risk": eu["Objective Risk"] / 1e10, "conc": eu["Objective Concentration"]})


cp = eu_cost(lambda name: read_scenario("CP", name))
risk_benchmark = read_scenario("BAU", "import_country").set_index("Import Country").loc[EU, "Objective Risk"] / 1e10
mc = pd.DataFrame({f"MC_Run_{run}": eu_cost(lambda name: read_mc(run, name)) for run in MC_RUNS}).T
mc["additional"] = mc["Total"] - cp["Total"]

risk_group = mc[mc["risk"] <= risk_benchmark].sort_values("additional")
conc_group = mc[mc["conc"] < CONC_BENCHMARK].sort_values("additional")
low, high = risk_group.iloc[0], risk_group.iloc[-1]

table = pd.DataFrame({"CP 2024": cp[CATEGORIES + ["Total"]],
                      f"Min change ({low.name})": (low - cp)[CATEGORIES + ["Total"]],
                      f"Max change ({high.name})": (high - cp)[CATEGORIES + ["Total"]]}).round(1)
table.to_csv(output_path("table5_cost_decomposition.csv"), index_label="Cost category (USD/kW)")
print(table.to_string())
print(f"Total change in % of CP 2024: {low['additional'] / cp['Total'] * 100:+.0f} % (min), "
      f"{high['additional'] / cp['Total'] * 100:+.0f} % (max)")
for label, group in ((f"Geopolitical risk <= {risk_benchmark:.1f} (BAU)", risk_group),
                     (f"Supply concentration < {CONC_BENCHMARK}", conc_group)):
    print(f"{label}: {len(group)} runs, additional cost {group['additional'].min():.0f} to "
          f"{group['additional'].max():.0f} USD/kW")
