"""Run the four scenarios (Section 3.5) or the Monte Carlo simulation (Section 3.6).

    python run.py scenarios [--out DIR]
    python run.py mc FIRST LAST [--out DIR]            Monte Carlo runs with the inputs stored in 03_results
    python run.py mc FIRST LAST --sample [--out DIR]   Monte Carlo runs with newly sampled inputs

Results are written to 02_model/output (or DIR). The published results are in 03_results.
"""
import argparse
import os

from input import load_data, load_stored_inputs
from model import build_model, solve_model
from output import write_mc_inputs, write_results

HERE = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(HERE, "..", "01_input_data")
PUBLISHED_MC = os.path.join(HERE, "..", "03_results", "MonteCarlo")
SCENARIOS = {
    "CP 2024": "CP_2024.xlsx",
    "BAU 2030": "BAU_2030.xlsx",
    "GLOB 2030": "GLOB_2030.xlsx",
    "DEGLOB 2030": "DEGLOB_2030.xlsx",
}
MC_BASE = "BAU_2030.xlsx"


def run_scenarios(out):
    for scenario, file in SCENARIOS.items():
        m = solve_model(build_model(load_data(os.path.join(INPUT_DIR, file))))
        write_results(m, scenario, os.path.join(out, scenario.replace(" ", "_")))
        print(f"{scenario}: done")


def run_monte_carlo(first, last, out, sample=False):
    for run in range(first, last + 1):
        name = f"MC_Run_{run}"
        base = os.path.join(INPUT_DIR, MC_BASE)
        if sample:
            data = load_data(base, monte_carlo=True, seed=run)
        else:
            data = load_stored_inputs(load_data(base), os.path.join(PUBLISHED_MC, name, "inputs_detailed.csv"))
        run_dir = os.path.join(out, "MonteCarlo", name)
        write_mc_inputs(data, run, run_dir)
        write_results(solve_model(build_model(data)), name, run_dir)
        print(f"{name}: done")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["scenarios", "mc"])
    parser.add_argument("first", nargs="?", type=int, default=1)
    parser.add_argument("last", nargs="?", type=int, default=500)
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--out", default=os.path.join(HERE, "output"))
    args = parser.parse_args()
    if args.mode == "scenarios":
        run_scenarios(args.out)
    else:
        run_monte_carlo(args.first, args.last, args.out, sample=args.sample)
