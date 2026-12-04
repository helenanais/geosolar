"""Input data and Monte Carlo sampling (Sections 3.3 and 3.6)."""
import numpy as np
import pandas as pd

# Monte Carlo ranges (Section 3.6)
MC_TARIFF = (0.00, 0.50)  # trade tariff
MC_PREMIUM = (0.02, 0.15)  # premium for domestic supply
MC_CAPACITY = (0.8, 1.2)  # factor on module production capacity
MC_UTILIZATION = (0.8, 1.0)  # maximum utilization rate
MC_ASSEMBLY = (0.8, 1.2)  # factor on EU assembly costs
ASSEMBLY_COSTS = ["Electricity", "Labor", "Depreciation", "Maintenance", "Operating Margin", "RD SGA"]


def _read_sheet(path, sheet):
    df = pd.read_excel(path, sheet_name=sheet)
    df.columns = [col.strip() for col in df.columns]
    if "Country" in df.columns:
        df = df[df["Country"] != "Total"]
    for col in df.columns:
        if isinstance(df[col].iloc[0], str) and "%" in df[col].iloc[0]:
            df[col] = df[col].str.replace("%", "").astype(float) / 100
    return df


def _by_country(df):
    df = df.set_index("Country")
    return {col: df[col].to_dict() for col in df.columns}


def _trade(path):
    df = pd.read_excel(path, sheet_name="TradeLogistics")
    df.columns = [col.strip() for col in df.columns]
    col = "Trade Tariff (%)"
    if df[col].dtype == "object":
        df[col] = df[col].str.replace("%", "").astype(float) / 100
    elif df[col].dtype in ["float64", "int64"]:
        df[col] = df[col] / 100 if df[col].max() > 1 else df[col]
    df = df.set_index(["Export", "Import"])
    return {key: df[key].to_dict() for key in ("Trade Tariff (%)", "LogisticsLow", "LogisticsHigh")}


def _containers(path):
    df = pd.read_excel(path, sheet_name="Component")
    df.columns = [col.strip() for col in df.columns]
    return df.set_index("Material")["Wp per Container"].to_dict()


def _assembly(path):
    raw = _by_country(_read_sheet(path, "Costs_Assembly_Manufacturing"))
    out = {}
    for name, values in raw.items():
        out[name.strip()] = {str(k).strip().title(): v for k, v in values.items() if k is not None and not pd.isna(k)}
    return out


def _weights(seed):
    np.random.seed(seed)
    draws = np.random.uniform(0, 1, 3)
    return draws / np.sum(draws)


def load_data(path, monte_carlo=False, seed=None):
    """Read one scenario file; with monte_carlo=True, sample the uncertain parameters of run `seed`."""
    data = {
        "regions": _by_country(_read_sheet(path, "Import")),
        "costs": _by_country(_read_sheet(path, "Costs_Module_Components")),
        "assembly": _assembly(path),
        "containers": _containers(path),
        "trade": _trade(path),
    }
    weights = pd.read_excel(path, sheet_name="Objective")
    weights.columns = [col.strip() for col in weights.columns]

    if monte_carlo:
        # random state left by run seed - 1, so that each run can be started on its own
        # (with this, sampling reproduces the stored inputs of runs 2 to 500; run 1 started unseeded)
        if seed > 1:
            np.random.seed(seed - 1 + len(weights) - 1)
            np.random.uniform(0, 1, 3)

        cap = data["regions"]["Production Capacity Module (GW)"]
        data["regions"]["Production Capacity Module (GW)"] = {
            k: v * np.random.uniform(*MC_CAPACITY) if pd.notna(v) else v for k, v in cap.items()}
        data["regions"]["Utilization Rate Max"] = {
            k: np.random.uniform(*MC_UTILIZATION) for k in data["regions"]["Utilization Rate Max"]}
        data["costs"]["Max Premium (USD/W)"] = {
            k: np.random.uniform(*MC_PREMIUM) for k in data["costs"]["Max Premium (USD/W)"]}
        data["trade"]["Trade Tariff (%)"] = {
            k: np.random.uniform(*MC_TARIFF) for k in data["trade"]["Trade Tariff (%)"]}
        for name in ASSEMBLY_COSTS:
            if name in data["assembly"]:
                data["assembly"][name] = {
                    k: v * np.random.uniform(*MC_ASSEMBLY) if pd.notna(v) else v
                    for k, v in data["assembly"][name].items()}
        for idx in weights.index:
            u_c, u_g, u_s = _weights(seed + idx)
            weights.loc[idx, "U1 2024"] = u_c
            weights.loc[idx, "U2 2024"] = u_g
            weights.loc[idx, "U3 2024"] = u_s

    data["weights"] = _by_country(weights)
    return data


def load_stored_inputs(data, path):
    """Replace the sampled parameters by the values stored for a published Monte Carlo run."""
    stored = pd.read_csv(path, float_precision="round_trip")
    replaced = {}
    for parameter, exporter, importer, val in stored[["Parameter", "Export Country", "Import Country",
                                                      "Value"]].itertuples(index=False):
        if parameter == "Trade Tariff (%)":
            target, key = data["trade"][parameter], (exporter, importer)
        elif parameter == "Max Premium (USD/W)":
            target, key = data["costs"][parameter], importer
        elif parameter in ("Production Capacity Module (GW)", "Utilization Rate Max"):
            target, key = data["regions"][parameter], exporter
        elif parameter in ("U1", "U2", "U3"):
            target, key = data["weights"][f"{parameter} 2024"], importer
        else:
            target, key = data["assembly"][parameter.removeprefix("Assembly Cost - ")], exporter
        if key not in target:
            raise KeyError(f"{parameter}: {key}")
        target[key] = val
        replaced.setdefault(id(target), set()).add(key)
    for target in (data["trade"]["Trade Tariff (%)"], data["costs"]["Max Premium (USD/W)"],
                   data["regions"]["Production Capacity Module (GW)"], data["regions"]["Utilization Rate Max"],
                   *[data["weights"][f"U{n} 2024"] for n in (1, 2, 3)],
                   *[data["assembly"][name] for name in ASSEMBLY_COSTS]):
        if replaced.get(id(target)) != set(target):
            raise ValueError(f"{path} does not cover all sampled parameters")
    return data
