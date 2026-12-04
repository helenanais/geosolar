"""Paths, scenario names and plot style shared by the figure and table scripts."""
import os

import matplotlib.pyplot as plt
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
# published results by default; set RESULTS_DIR to plot a rerun, e.g. ../02_model/output
RESULTS = os.environ.get("RESULTS_DIR", os.path.join(HERE, "..", "03_results"))
OUTPUT = os.environ.get("OUTPUT_DIR", os.path.join(HERE, "output"))

EU = "Europe"
SCENARIOS = {"CP": "CP_2024", "BAU": "BAU_2030", "GLOB": "GLOB_2030", "DEGLOB": "DEGLOB_2030"}
MC_RUNS = range(1, 501)


def read_scenario(scenario, name):
    """One result table of a scenario (CP, BAU, GLOB, DEGLOB)."""
    return pd.read_csv(os.path.join(RESULTS, SCENARIOS[scenario], f"{name}.csv"))


def read_mc(run, name):
    """One result table of a Monte Carlo run."""
    return pd.read_csv(os.path.join(RESULTS, "MonteCarlo", f"MC_Run_{run}", f"{name}.csv"))


def output_path(name):
    os.makedirs(OUTPUT, exist_ok=True)
    return os.path.join(OUTPUT, name)


def set_style():
    """Plot style of Figs. 2, 4, 6, 7 and A.1."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI Light", "Segoe UI", "Arial"],
        "axes.titlesize": 16,
        "axes.labelsize": 15,
        "xtick.labelsize": 13,
        "ytick.labelsize": 13,
        "legend.fontsize": 12,
        "figure.figsize": (10, 6),
        "axes.edgecolor": "black",
        "axes.linewidth": 1.0,
        "axes.labelcolor": "black",
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.alpha": 0.4,
        "grid.color": "#758D99",
        "grid.linestyle": "--",
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.major.size": 4,
        "ytick.major.size": 4,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "lines.linewidth": 2,
        "lines.markersize": 5,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.format": "png",
        "figure.dpi": 300,
    })
