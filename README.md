# geosolar

Code and data for the article

> Fischer, H.A., and Zwickl-Bernhard, S. (2027). The solar PV supply strategy of the European Union:
> A cost-risk-diversification trade-off. Energy Policy 221, 115721.
> https://doi.org/10.1016/j.enpol.2026.115721

The repository contains the input data, the global trade model for solar PV modules, the published
model results, and the scripts for all figures and tables. Section, equation, figure and table numbers
refer to the article.

## Structure

| Folder | Content |
|---|---|
| `01_input_data/` | One input file per scenario (Section 3.5, Table 4): `CP_2024.xlsx`, `BAU_2030.xlsx`, `GLOB_2030.xlsx`, `DEGLOB_2030.xlsx`. |
| `02_model/` | The multi-objective linear program (Section 3.1). `model.py` holds the sets, parameters, variables and constraints (Eqs. 3 to 20) and the normalized weighted objective (Eqs. 1 and 2), `input.py` reads the input files and samples the Monte Carlo parameters (Section 3.6), `output.py` writes the result tables, `run.py` runs the scenarios and the Monte Carlo simulation. |
| `03_results/` | Published results: one folder per scenario and `MonteCarlo/MC_Run_1` to `MC_Run_500`. |
| `04_figures/` | One script per figure or table. `common.py` holds the paths and the plot style. |

### Input files

| Sheet | Content |
|---|---|
| `Import` | Governance indicator (WGI), demand, module production capacity, maximum utilization rate and component production capacity per region |
| `Costs_Module_Components` | Module and component prices per region and the maximum premium for domestic supply |
| `Costs_Assembly_Manufacturing` | Assembly costs per region (electricity, labor, depreciation, operating margin, maintenance, R&D and SGA) |
| `TradeLogistics` | Trade tariff and logistics costs (low and high) per exporter and importer |
| `Objective` | Objective weights per region: cost (U1), geopolitical risk (U2), supply concentration (U3) |
| `Component` | Watt peak per container for modules and components |
| `Pre_GWBI` | Calculation of the governance index from the six World Governance Indicators |

The sheet `Strategy` is not read by the model.

### Result files

| File | Content |
|---|---|
| `trade_flows_modules.csv` | Module trade flows per exporter and importer (GW), with the geopolitical risk and the supplier shares |
| `trade_flows_components.csv` | Component supply for EU assembly per supplier (GW) |
| `import_country.csv` | Per importer: demand, imports, internal supply, and the cost, geopolitical risk and supply concentration objectives |
| `export_country.csv` | Per exporter: production capacity, production, exports and utilization rate |
| `module_cost.csv` | Supply cost per trade flow split into module price, trade tariff, logistics and premium (Eqs. 4 to 6) |
| `assembly.csv` | EU assembly quantity and its cost split into components and other costs (Eq. 7) |
| `summary.csv` | Objective value and the sum of the three objectives over all regions |
| `inputs_detailed.csv` | Monte Carlo runs only: the sampled parameters of the run |

## Installation

1. Python environment (conda):

   ```
   conda env create -f environment.yml
   conda activate geosolar
   ```

2. Gurobi with a valid licence (free for academic use). The published runs used Gurobi 11.0.3.
   Pyomo calls Gurobi through its command line interface (`gurobi.bat` on Windows, `gurobi.sh` on
   Linux and macOS), which must be on the `PATH`.

## How to run

Run the model from `02_model/`:

```
cd 02_model
python run.py scenarios          # CP 2024, BAU 2030, GLOB 2030, DEGLOB 2030
python run.py mc                 # Monte Carlo runs 1 to 500 with the published inputs
python run.py mc 1 10 --sample   # Monte Carlo runs 1 to 10 with newly sampled inputs
```

Results are written to `02_model/output/` (or to the folder given with `--out`), in the same structure
as `03_results/`. Files in `01_input_data/` and `03_results/` are never changed. On a computer with
6 cores and 12 threads, the four scenarios take about 20 seconds and the 500 Monte Carlo runs about
12 minutes.

Figures and tables are built from the published results in `03_results/` and written to
`04_figures/output/`:

```
cd 04_figures
python fig2_eu_supply.py
```

| Script | Output |
|---|---|
| `fig2_eu_supply.py` | Fig. 2 |
| `fig3_fig5_mc_sensitivity.py` | Fig. 3 (a) to (e) and Fig. 5 (a) to (c) |
| `fig4_mc_tradeoff.py` | Fig. 4 |
| `fig6_figA1_trade_flows.py` | Fig. 6 and Fig. A.1 (a) to (d) |
| `fig7_trade_partnerships.py` | Fig. 7 |
| `table5_cost_decomposition.py` | Table 5 and the additional cost ranges for both benchmarks (Section 4.2) |
| `text_numbers.py` | Tables A.2 and A.3 and the numbers in the results section |

To plot a rerun instead of the published results, set the environment variable `RESULTS_DIR`, for
example to `../02_model/output`.

## Reproducibility

The published results in `03_results/` are the reference for all numbers in the article. On the
authors' computer, a rerun with Gurobi 11.0.3 reproduces every file in `03_results/` byte for byte.

The single-objective runs set the normalization of the weighted objective (Eq. 2). If a solver returns
another of several optimal solutions in these runs, the normalization and therefore all results change.
For the same reason, the model must be built in the same order: `model.py` keeps some variables and
constraints that are not part of the objective (for example the component risk), because they fix the
order of the columns in the LP file passed to Gurobi.

Each Monte Carlo run stores its sampled inputs in `inputs_detailed.csv`. `python run.py mc` reruns
all 500 runs from these stored values. With `--sample`, the parameters are sampled again from the
ranges in Section 3.6, with seeds derived from the run number. This reproduces runs 2 to 500; run 1 of
the published simulation was sampled without a seed. Fig. 4 shows runs 1 to 499, as in the published figure.

The published figures were made with matplotlib 3.8 on Windows with the font Segoe UI. On other
systems, the figures show the same content but can differ in font rendering.

## Data

The sources of the input data are given in Section 3.3 and Table 4 of the article. Third-party data
remain subject to the terms of their original providers.

## License and citation

The code is licensed under the GNU General Public License v3.0 (`LICENSE`). Please cite the article
above.

## Contact

Helen Anais Fischer, Energy System Economics Lab, Technische Universität Wien
(fischer@eselab.tuwien.ac.at)
