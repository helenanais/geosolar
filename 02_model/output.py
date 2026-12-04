"""Result tables of one model run (one folder per scenario or Monte Carlo run)."""
import os

import numpy as np
import pandas as pd
from pyomo.environ import value

from model import ASSEMBLY, EU, GW

# component labels in the result tables
FLOW_LABEL = {"cell": "Cell", "af": "AF", "glass": "Glass", "jb": "JB", "eva": "EVA", "tsr": "TSR",
              "backsheet": "Backsheet"}
COST_LABEL = {"cell": "Cell", "glass": "Glass", "af": "A-Frame", "jb": "Junction Box", "eva": "EVA", "tsr": "TSR",
              "backsheet": "Backsheet"}
PROCESS_LABEL = {"C_ELEC": "Electricity", "C_LAB": "Labor", "C_DEP": "Depreciation", "C_MAINT": "Maintenance",
                 "C_OM": "Operating Margin", "C_RD": "R&D_SGA"}


def _csv(rows, out_dir, name):
    pd.DataFrame(rows).to_csv(os.path.join(out_dir, name), index=False)


def write_results(m, scenario, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    v = value

    # module trade flows
    rows = []
    for e in m.E:
        for i in m.I:
            q = v(m.q_imp[e, i])
            if q <= 0:
                continue
            d = v(m.D[i])
            rows.append({
                "Export Country": e,
                "Import Country": i,
                "Module Import Quantity [GW]": q / GW,
                "Demand Coverage Import [%]": (q / d * 100) if d else 0,
                "Geopolitical Risk (Module)": v(m.g_mod[e, i]),
                "Share Module Import": v(m.s_mod[e, i]),
                "Squared Share Module Import": v(m.s_mod_sq[e, i]),
            })
    _csv(rows, out_dir, "trade_flows_modules.csv")

    # component trade flows to the EU
    rows = []
    for e in m.E:
        for j in m.J:
            row = {"Export Country": e, "Assembly Country": j}
            for k in FLOW_LABEL:
                row[f"{FLOW_LABEL[k]} [GW]"] = v(m.q_comp[k, e, j]) / GW
            if any(row[f"{FLOW_LABEL[k]} [GW]"] > 0 for k in FLOW_LABEL):
                rows.append(row)
    _csv(rows, out_dir, "trade_flows_components.csv")

    # importers
    rows = []
    for i in m.I:
        imports = sum(v(m.q_imp[e, i]) for e in m.E if e != i)
        import_cost = sum(v(m.c_imp[e, i]) for e in m.E if e != i)
        assembly = v(m.q_asm[i]) if i == EU else 0
        d = v(m.D[i])
        rows.append({
            "Import Country": i,
            "Demand [GW]": d / GW,
            "Total Import Quantity [GW]": imports / GW,
            "Domestic Coverage [GW]": assembly / GW,
            "Import Coverage Rate [%]": (imports / d * 100) if d else 0,
            "Self-Sufficiency Rate [%]": (assembly / d * 100) if d else 0,
            "Import Cost [MUSD]": import_cost / 1e6,
            "Objective Cost [MUSD]": v(m.c[i]) / 1e6,
            "Objective Risk": v(m.g[i]),
            "Objective Concentration": v(m.s[i]),
        })
    _csv(rows, out_dir, "import_country.csv")

    # exporters
    rows = []
    for e in m.E:
        exports = sum(v(m.q_imp[e, i]) for i in m.I if i != e)
        rows.append({
            "Export Country": e,
            "Production Capacity [GW]": v(m.Q_MOD[e]) / GW,
            "Total production Quantity [GW]": v(m.q_prod[e]) / GW,
            "Total Export Quantity [GW]": exports / GW,
            "Utilization Rate [%]": v(m.u_util[e] * 100),
            "Export Value [USD]": v(m.C_MOD[e]) * exports,
            "U1 Cost": v(m.U_c[e]),
            "U2 Risk": v(m.U_g[e]),
            "U3 Concentration": v(m.U_s[e]),
        })
    _csv(rows, out_dir, "export_country.csv")

    # module supply cost per trade flow, Eqs. 4 to 6
    rows = []
    for e in m.E:
        for i in m.I:
            q = v(m.q_imp[e, i])
            if abs(q) < 1e-6:
                continue
            price = v(m.C_MOD[e])
            if e != i:  # Eq. 4
                trade, logistics, premium = price * v(m.TAU[e, i]), v(m.C_LOG[e, i]) / v(m.C_CONT_MOD), 0
                per_w = price + trade + logistics
            elif e != EU:  # Eq. 5
                trade, logistics, premium = 0.0, 0.0, v(m.P_PREM[i])
                per_w = price * (1 - premium)
            else:  # Eq. 6, EU assembly cost in assembly.csv
                trade, logistics, premium = 0.0, 0.0, 0
                per_w = 0.0
            total = per_w * q
            model_cost = v(m.c_imp[e, i])
            rows.append({
                "Export Country": e,
                "Import Country": i,
                "Quantity [GW]": q / GW,
                "Model Cost [MUSD]": model_cost / 1e6,
                "Base Price [USD/W]": price,
                "Trade Cost [USD/W]": trade,
                "Logistics Cost [USD/W]": logistics,
                "Premium (fraction)": premium,
                "Total Import Cost [USD]": total,
                "Total Import Cost per W [USD/W]": per_w,
                "Share Base [%]": price / per_w * 100 if per_w else 0,
                "Share Trade [%]": trade / per_w * 100 if per_w else 0,
                "Share Logistics [%]": logistics / per_w * 100 if per_w else 0,
                "Share Premium [%]": -price * premium / per_w * 100 if premium != 0 and per_w else 0,
                "Deviation [USD]": model_cost - total,
            })
    _csv(rows, out_dir, "module_cost.csv")

    # EU assembly cost, Eqs. 7 and 8
    rows = []
    for j in m.J:
        q = v(m.q_asm[j])
        if q <= 0:
            continue
        total = v(m.c_asm[j])
        material = v(m.c_comp[j])

        def pct(x):
            return (x / total) * 100 if total else 0

        def per_w(x):
            return (x / q) if q else np.nan

        components = {
            COST_LABEL[k]: sum(v(m.q_comp[k, e, j]) * (
                v(m.C_COMP[k, e]) + v(m.TAU[e, j]) * v(m.C_COMP[k, e]) + v(m.C_LOG[e, j]) / v(m.C_CONT_COMP[k])
            ) for e in m.E)
            for k in COST_LABEL}
        process = {label: v(getattr(m, p)[j]) * q for p, label in PROCESS_LABEL.items()}
        row = {
            "Assembly Country": j,
            "Assembly Quantity [GW]": q / GW,
            "Total Assembly Cost [MUSD]": total / 1e6,
            "Material Cost [MUSD]": material / 1e6,
            "Material %": pct(material),
            "Material USD/W": per_w(material),
            "Total Cost per Wp [USD/W]": total / q if q else np.nan,
        }
        for name, x in process.items():
            row[f"{name} %"] = pct(x)
            row[f"{name} USD/W"] = per_w(x)
        for name, x in components.items():
            row[f"{name} %"] = pct(x)
            row[f"{name} USD/W"] = per_w(x)
            row[f"{name} [MUSD]"] = x / 1e6
        rows.append(row)
    _csv(rows, out_dir, "assembly.csv")

    # totals
    _csv([{
        "Scenario": scenario,
        "Objective Value": v(m.objective),
        "Total Supply Cost [MUSD]": sum(v(m.c[i]) for i in m.I) / 1e6,
        "Total Geopolitical Risk": sum(v(m.g[i]) for i in m.I),
        "Total Supply Concentration": sum(v(m.s[i]) for i in m.I),
    }], out_dir, "summary.csv")


def write_mc_inputs(data, run, out_dir):
    """Sampled parameters of one Monte Carlo run (Section 3.6)."""
    os.makedirs(out_dir, exist_ok=True)
    rows = []

    def add(parameter, exporter, importer, val):
        rows.append({"Run_ID": run, "Seed": run, "Parameter": parameter, "Export Country": exporter,
                     "Import Country": importer, "Value": val})

    for (e, i), val in data["trade"]["Trade Tariff (%)"].items():
        add("Trade Tariff (%)", e, i, val)
    for i, val in data["costs"]["Max Premium (USD/W)"].items():
        add("Max Premium (USD/W)", None, i, val)
    for e, val in data["regions"]["Production Capacity Module (GW)"].items():
        add("Production Capacity Module (GW)", e, None, val)
    for e, val in data["regions"]["Utilization Rate Max"].items():
        add("Utilization Rate Max", e, None, val)
    for label, column in (("U1", "U1 2024"), ("U2", "U2 2024"), ("U3", "U3 2024")):
        for i, val in data["weights"][column].items():
            add(label, None, i, val)
    for name, values in data["assembly"].items():
        if name in ASSEMBLY.values():
            for country, val in values.items():
                add(f"Assembly Cost - {name}", country, None, val)
    _csv(rows, out_dir, "inputs_detailed.csv")
