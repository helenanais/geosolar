"""Fig. 6 and Fig. A.1: global trade flows of solar PV modules (Fig. 6 is BAU 2030, Fig. A.1 (a) to (d) all scenarios)."""
import matplotlib.patches as patches
import matplotlib.pyplot as plt

from common import SCENARIOS, output_path, read_scenario, set_style

COLORS = {
    "Europe": "#72ddf7", "North America": "#b8b3e9", "China": "#d17b88", "India": "#ffe285",
    "South Korea": "#7161ef", "Malaysia": "#faa381", "Vietnam": "#84e1bc", "Thailand": "#e2ece9",
    "Rest of Asia": "#a99985", "Rest of World": "#495057",
}
FILES = {"CP": "figA1a_trade_flows_CP_2024.png", "BAU": "fig6_figA1b_trade_flows_BAU_2030.png",
         "GLOB": "figA1c_trade_flows_GLOB_2030.png", "DEGLOB": "figA1d_trade_flows_DEGLOB_2030.png"}


def positions(df, regions, column):
    """Vertical position and height of each region bar, scaled to the unit interval."""
    pos, top = {}, 0
    for region in regions:
        height = df[df[column] == region]["scaled_height"].sum()
        pos[region] = {"y": top, "h": height}
        top += height + 0.02
    scale = 1 / top
    for p in pos.values():
        p["y"] *= scale
        p["h"] *= scale
    return pos


def add_labels(ax, pos, x, ha, partners=None):
    for region, p in pos.items():
        label = f"{region} ({partners.get(region, 0)})" if partners is not None else region
        ax.text(x, p["y"] + p["h"] / 2, label, va="center", ha=ha, fontsize=18, fontweight="medium")


def plot_trade_flows(scenario):
    df = read_scenario(scenario, "trade_flows_modules").rename(columns={"Module Import Quantity [GW]": "Quantity"})
    assembly = read_scenario(scenario, "assembly").rename(columns={"Assembly Quantity [GW]": "Quantity"})
    df = df[df["Quantity"] > 0]
    df = df[df["Export Country"].notna() & df["Import Country"].notna()]
    total = df["Quantity"].sum() + float(assembly[assembly["Quantity"] > 0]["Quantity"].sum())
    df["scaled_height"] = df["Quantity"] / total

    exporters = df.groupby("Export Country")["Quantity"].sum().sort_values(ascending=False).index.tolist()
    importers = df.groupby("Import Country")["Quantity"].sum().sort_values(ascending=False).index.tolist()
    if "Europe" not in importers:
        importers.append("Europe")
    partners = df.groupby("Export Country")["Import Country"].nunique()
    export_pos = positions(df, exporters, "Export Country")
    import_pos = positions(df, importers, "Import Country")
    used_exp = {k: 0 for k in export_pos}
    used_imp = {k: 0 for k in import_pos}

    fig, ax = plt.subplots(figsize=(10, 12))
    ax.axis("off")

    # flows: width proportional to the traded quantity
    for _, r in df.iterrows():
        ex, im = r["Export Country"], r["Import Country"]
        h = (r["Quantity"] / df[df["Export Country"] == ex]["Quantity"].sum()) * export_pos[ex]["h"]
        x0, x1 = 0.08, 0.92
        y0 = export_pos[ex]["y"] + used_exp[ex]
        y1 = import_pos[im]["y"] + used_imp[im]
        verts = [(x0, y0), (x0 + 0.1, y0), (x1 - 0.1, y1), (x1, y1),
                 (x1, y1 + h), (x1 - 0.1, y1 + h), (x0 + 0.1, y0 + h), (x0, y0 + h)]
        ax.add_patch(patches.Polygon(verts, closed=True, facecolor=COLORS.get(ex, "#BBBBBB"), edgecolor="gray",
                                     alpha=1.0, linewidth=0.3))
        used_exp[ex] += h
        used_imp[im] += h

    for ex, p in export_pos.items():
        ax.add_patch(patches.Rectangle((0.0, p["y"]), 0.05, p["h"], color=COLORS.get(ex, "#AAAAAA"), lw=0))
    for im, p in import_pos.items():
        ax.add_patch(patches.Rectangle((0.95, p["y"]), 0.03, p["h"], color=COLORS.get(im, "#CCCCCC"), lw=0))

    # exporters with the number of importing regions they supply
    add_labels(ax, export_pos, x=-0.08, ha="right", partners=partners)
    add_labels(ax, import_pos, x=1.08, ha="left")
    ax.text(-0.1, -0.05, "Exporters", ha="left", va="top", fontsize=18, fontweight="bold")
    ax.text(0.83, -0.05, "Importers", ha="left", va="top", fontsize=18, fontweight="bold")
    ax.set_ylim(-0.1, 1.0)
    ax.set_xlim(-0.1, 1.1)

    plt.tight_layout()
    plt.savefig(output_path(FILES[scenario]), dpi=400, bbox_inches="tight")
    plt.close()


set_style()
for scenario in SCENARIOS:
    plot_trade_flows(scenario)
