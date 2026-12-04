"""Numbers cited in the results section and Tables A.2 and A.3; written to output/text_numbers.txt."""
import io
from contextlib import redirect_stdout

import numpy as np
import pandas as pd

from common import EU, MC_RUNS, SCENARIOS, output_path, read_mc, read_scenario


def scenario_tables():
    """Market share, internal supply, supply cost, geopolitical risk and supply concentration per region."""
    share, internal, cost, risk, conc = {}, {}, {}, {}, {}
    for s in SCENARIOS:
        flows = read_scenario(s, "trade_flows_modules")
        regions = read_scenario(s, "import_country").set_index("Import Country")
        q = "Module Import Quantity [GW]"
        domestic = flows[flows["Export Country"] == flows["Import Country"]].set_index("Export Country")[q]
        share[s] = flows.groupby("Export Country")[q].sum() / flows[q].sum() * 100
        internal[s] = (domestic / regions["Demand [GW]"] * 100).reindex(regions.index).fillna(0)
        cost[s] = regions["Objective Cost [MUSD]"] / regions["Demand [GW]"]
        risk[s] = regions["Objective Risk"] / 1e10
        conc[s] = regions["Objective Concentration"]
    tables = []
    for x in (share, internal, cost, risk, conc):
        df = pd.DataFrame(x).reindex(regions.index).fillna(0).rename(index={EU: "EU"}).sort_index()
        df.index.name = "Region"
        tables.append(df)
    return tables


def mc_eu():
    """EU results and EU sampled inputs per Monte Carlo run."""
    rows = []
    for run in MC_RUNS:
        eu = read_mc(run, "import_country").set_index("Import Country").loc[EU]
        inputs = read_mc(run, "inputs_detailed")
        value = lambda p, col: inputs[(inputs["Parameter"] == p) & (inputs[col] == EU)]["Value"].iloc[0]
        rows.append({"cost_kw": eu["Objective Cost [MUSD]"] / eu["Demand [GW]"],
                     "cost_bn": eu["Objective Cost [MUSD]"] / 1000,
                     "risk": eu["Objective Risk"] / 1e10, "conc": eu["Objective Concentration"],
                     "internal": eu["Self-Sufficiency Rate [%]"],
                     "capacity": value("Production Capacity Module (GW)", "Export Country"),
                     "utilization": value("Utilization Rate Max", "Export Country")})
    return pd.DataFrame(rows)


def partnership_frequency():
    """Share of Monte Carlo runs (%) in which an exporter supplies an importer."""
    count = {}
    for run in MC_RUNS:
        flows = read_mc(run, "trade_flows_modules")
        for pair in zip(*[flows[flows["Module Import Quantity [GW]"] > 0][c] for c in ("Export Country",
                                                                                       "Import Country")]):
            count[pair] = count.get(pair, 0) + 1
    return pd.Series(count) / len(MC_RUNS) * 100


buf = io.StringIO()
with redirect_stdout(buf):
    share, internal, cost, risk, conc = scenario_tables()
    print("Table A.2: market share (%)\n", share.round(1).to_string())
    print("\nTable A.2: internal supply (%)\n", internal.round(1).to_string())
    print("\nTable A.3: supply cost (USD/kW)\n", cost.round(1).to_string())
    print("\nTable A.3: geopolitical risk (x 1e-10)\n", risk.round(1).to_string())
    print("\nTable A.3: supply concentration (HHI)\n", conc.round(2).to_string())

    eu = pd.DataFrame({"cost": cost.loc["EU"], "risk": risk.loc["EU"], "conc": conc.loc["EU"]})
    print("\nSection 4.2: EU change vs CP 2024 (%)\n", ((eu / eu.loc["CP"] - 1) * 100).round(0).to_string())

    m = mc_eu()
    print(f"\nMonte Carlo (n = {len(m)})")
    print(f"  EU supply cost {m.cost_kw.min():.0f} to {m.cost_kw.max():.0f} USD/kW, "
          f"total {m.cost_bn.min():.1f} to {m.cost_bn.max():.1f} billion USD")
    print(f"  EU geopolitical risk {m.risk.min():.1f} to {m.risk.max():.1f}, "
          f"supply concentration {m.conc.min():.2f} to {m.conc.max():.2f}")
    print(f"  R (geopolitical risk, supply cost) = {np.corrcoef(m.risk, m.cost_kw)[0, 1]:.2f}")
    product = m.capacity * m.utilization
    print(f"  Fig. 3: R2 (capacity x utilization, internal supply) = {np.corrcoef(product, m.internal)[0, 1] ** 2:.2f}; "
          f"utilization {m.utilization.min():.2f} to {m.utilization.max():.2f}, "
          f"+-{(m.utilization.max() - m.utilization.mean()) / m.utilization.mean() * 100:.0f} % around its mean")

    freq = partnership_frequency()
    print("\nSection 4.3: trade partnership frequency (%) of EU, India and North America imports")
    for importer in (EU, "India", "North America"):
        s = freq[[k for k in freq.index if k[1] == importer and k[0] != importer]].sort_values(ascending=False)
        print(f"  {importer}:", {k[0]: round(x, 1) for k, x in s.items()})

out = buf.getvalue()
print(out)
with open(output_path("text_numbers.txt"), "w", encoding="utf-8") as f:
    f.write(out)
