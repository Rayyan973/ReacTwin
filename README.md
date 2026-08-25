# ⚗️ ReacTwin

ReacTwin simulates a reversible batch esterification in a jacketed, well-mixed reactor.
Change the inputs, compare three vessel sizes, inspect limit checks and download a
standalone HTML report. The model uses illustrative parameters. It has no plant
connection or experimental calibration. A SAFE label only describes the configured
checks and cannot establish safe operating conditions.

## Run from source

Use Python 3.12 or newer. From the project root on Linux or macOS, run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run reactwin/app/main.py
```

Open the local URL printed by Streamlit. The dashboard requests Inter and JetBrains
Mono from Google Fonts and has local fallbacks. Downloaded HTML reports work offline.

For an installed command, run `python -m pip install .` and then `reactwin`.
This starts Streamlit using the installed package and its bundled YAML. Use the
source command above to pick up edits to the checkout's YAML and Streamlit theme.

## Try one batch

1. Leave the sidebar at 10 L, 350 K, UA 500 J/(min·K) and 120 min. **Simulation**
   shows 40.9% conversion, a peak of 350.0 K and no 90% crossing. Inspect the
   conversion, temperature, four concentrations, net rate and shaded heat balance.
2. Open **Scale-Up Analysis**. Compare the KPI table, four plot panels and
   per-volume cards. The default runs use the same concentrations at every scale.
3. Open **Safety Report**. The default batch gets WARNING because it misses
   the 70% minimum and the separate 90% time milestone. Expand the assumptions
   on the Simulation tab to review the model.
4. In **Export Report**, enter an author and click **Generate Report**. Download
   the timestamped HTML to view the operating conditions, assumptions, KPIs and
   warning details. With plots enabled, the file contains all five interactive charts.
   The Markdown preview is also available in this tab.
5. Change UA to zero. The old download disappears. The adiabatic case reaches
   403.81 K and triggers both T-HIGH-CRIT and UA-LOW-CRIT. Restore UA to 500 to
   return to the original batch.

## Configuration and Python API

Edit [default_reactor.yaml](reactwin/configs/default_reactor.yaml) for persistent
defaults. The sidebar overrides selected settings in memory. Use YAML for
initial ester and water, reverse kinetics, catalyst activity, density, heat
capacity, limits, solver settings, scale-up volumes and export defaults. The UI
has narrower input ranges than the Python API. Keep sidebar defaults within the
displayed limits.

Pydantic rejects unknown fields, non-finite numbers, unsupported solver names,
fewer than two output samples and invalid or repeated scale-up volumes. Initial
acid must be positive because conversion divides by that concentration. Other
initial concentrations may be zero. The default solver is Radau with relative
tolerance 1e-6, absolute tolerance 1e-8 and 500 evenly spaced output times.

```python
from reactwin.configs.config_loader import load_config
from reactwin.reports.report_generator import ReportGenerator
from reactwin.safety.safety_monitor import SafetyMonitor
from reactwin.simulation.reactor import BatchReactor

cfg = load_config()
reactor = BatchReactor(cfg)
result = reactor.run()
report = SafetyMonitor(cfg.safety).evaluate(
    result, cfg.jacket.UA, cfg.jacket.T_jacket, cfg.simulation.t_end
)
print(f"{result.final_conversion:.2%}, {result.max_temperature:.2f} K, {report.overall_status}")

generator = ReportGenerator(cfg, result, report)
print(generator.generate_markdown())
print(generator.save())
```

The first line is `40.88%, 350.00 K, WARNING`. Pass a YAML path to `load_config`
to use a different file. For a single study, `reactor.run({"UA": 0.0})` leaves
the base configuration unchanged. When reporting a modified run, use the same
settings for the solver, monitor and generator. By default `save()` creates a
timestamped file under `reports/output/`. Pass a dictionary of Plotly figures as
`figures=` to include plots in a programmatic export.

## Engineering model

The reaction is A (acid) + B (alcohol) ⇌ E (ester) + W (water). The ideal liquid
mixture has constant volume, density and heat capacity. The jacket has constant
temperature. There is no phase change, external heat loss or spatial gradient.
Time is in minutes, volume in litres, concentrations in mol/L and temperature in K.

```text
k(T) = A exp(−Ea / (R T))                 R = 8.314 J/(mol·K)
K_eq = k_f / k_r                         uncatalysed rate ratio
r = (1 + loading × activity) k_f C_A C_B − k_r C_E C_W
dC_A/dt = dC_B/dt = −r
dC_E/dt = dC_W/dt =  r
Q_gen = −ΔH_rxn r V                      J/min
Q_rem = UA (T − T_jacket)                J/min
dT/dt = (Q_gen − Q_rem) / (ρ V Cp)
UA_scaled = UA_base (V_scaled / V_base)^(2/3)
```

The empirical catalyst multiplier applies only to the forward rate. With the
default loading of 0.05 kg/L and activity of 1, the multiplier is 1.05. The
reported acid conversion is clipped to [0, 1]. Solver events locate temperature
turning points and the first 90% crossing between output samples. The cooling
check compares simultaneous heat duties at the output times. Very short
transients between samples can escape that check.

The four groups of checks cover temperature, cooling, conversion and batch time.
Temperature above the limit, UA below its minimum or conversion below half its
minimum triggers CRITICAL. The monitor also flags less than 10 K of remaining
temperature margin, a sampled cooling deficit, low conversion, excessive batch
duration and an unreached 90% milestone. Each finding includes a cause,
consequence and suggested action. The checks do not model pressure, decomposition
or equipment failure.

## Reference results

The bundled example gave these simulated values with Python 3.12.16, SciPy
1.18.1 and NumPy 2.6.0. Larger geometrically similar vessels have less jacket
area per litre. The temperature trend below depends on these inputs.

| Volume (L) | Scaled UA (J/min/K) | Peak (K) | Final conversion | Time to 90% |
|---:|---:|---:|---:|---|
| 10 | 500.0 | 350.00 | 40.88% | Unreached |
| 100 | 2320.8 | 357.05 | 68.58% | Unreached |
| 1000 | 10772.2 | 373.67 | 87.14% | Unreached |

For an independent cooling check, set initial B to zero and leave both products
at zero. The reaction stops and the energy equation reduces to
`T(t) = 300 + 50 exp(−t/36)`, since `ρ V Cp / UA = 900 × 10 × 2 / 500 = 36 min`.
At 120 min the formula gives 301.783700 K and the solver gave 301.783701 K.
The largest absolute error across 500 samples was below 0.000080 K. For the
adiabatic case the temperature rise also agrees with
`−ΔH_rxn (C_A0 − C_A) / (ρ Cp)` within 1e-8 K.

## Development and verification

In the active environment, install the development tools and run

```bash
python -m pip install -e '.[dev]'
python -m pytest -q --cov=reactwin --cov-report=term-missing
ruff check reactwin tests
ruff format --check reactwin tests
mypy reactwin tests
python -m build
```

The Python 3.12 run passed 64 tests with 97% statement coverage. For a targeted
numerical check, run `python -m pytest tests/test_solver.py -q`. The suite uses
Streamlit AppTest for tab state and recovery. The manual workflow above also
ran in headless Chromium with the downloaded report opened offline.

| Project phase | Implementation | Checks |
|---|---|---|
| 1. Architecture and configuration | `configs/`, package data, entry point | YAML validation and installed wheel |
| 2. Engineering model | `simulation/` kinetics, balances, reactor and solver | Rates, conservation, analytical cooling, sparse samples |
| 3. Dashboard | `app/` sidebar, KPI cards and four tabs | AppTest and browser reruns |
| 4. Plots | `visualization/plots.py` | Five interactive profiles in the offline report |
| 5. Scale-up | `scaleup/scaleup_engine.py` | UA scaling, tables and chart series |
| 6. Limit checks | `safety/safety_monitor.py` | Thresholds, simultaneous heat balance and warning status |
| 7. Reports | `reports/report_generator.py` | Markdown, HTML tables, escaping, plots and file collisions |

## 🔮 Future Improvements

- [ ] Semi-batch dosing strategy (variable feed rate)
- [ ] Bayesian parameter estimation from experimental data
- [ ] Sensitivity analysis (tornado plots)
- [ ] Monte Carlo uncertainty propagation
- [ ] CSTR / PFR comparisons
- [ ] Multi-reaction networks (side reactions)
- [ ] GitHub Actions CI/CD pipeline
- [ ] Docker containerisation

---

## 📚 References

1. Fogler, H.S. (2016). *Elements of Chemical Reaction Engineering*, 5th ed. Pearson.
2. Levenspiel, O. (1999). *Chemical Reaction Engineering*, 3rd ed. Wiley.
3. Doran, P.M. (2012). *Bioprocess Engineering Principles*. Academic Press.
4. SciPy Documentation — `solve_ivp` with Radau method.
5. Pydantic v2 Documentation — Data validation using Python type hints.
