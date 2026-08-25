# ⚗️ ReacTwin

> **A Digital Twin for Batch Esterification Reactor Analysis**

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-45%20passed-brightgreen.svg)]()
[![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-ff4b4b.svg)](https://streamlit.io)

ReacTwin is a production-quality industrial digital twin for a generic **reversible batch esterification reactor**. It combines rigorous chemical engineering mathematics with a polished interactive dashboard — built to demonstrate both software engineering discipline and process engineering depth.

---

## 📋 Phase Checklist

### Phase 1 — Project Architecture ✅
- [x] Module folder structure (`simulation/`, `visualization/`, `scaleup/`, `safety/`, `reports/`, `app/`, `configs/`, `tests/`, `docs/`)
- [x] `pyproject.toml` with all dependencies and tooling config
- [x] `requirements.txt`
- [x] YAML configuration system (`default_reactor.yaml`)
- [x] Pydantic v2 typed config loader with full validation

### Phase 2 — Engineering Model & ODE Solver ✅
- [x] Arrhenius kinetics (`kinetics.py`) — forward, reverse, net rate
- [x] Catalyst enhancement model
- [x] Coupled mass balance ODEs (`balances.py`)
- [x] Coupled energy balance ODE with heat generation & removal
- [x] `BatchReactor` facade with override support (`reactor.py`)
- [x] `run_simulation` with SciPy Radau solver (`solver.py`)
- [x] `SimulationResult` dataclass with all KPIs
- [x] Conversion, Q_gen, Q_rem post-processing
- [x] 32 unit + integration tests — all passing

### Phase 3 — Dashboard ✅
- [x] Streamlit multi-tab app with dark engineering theme
- [x] Google Fonts (Inter, JetBrains Mono) via CSS
- [x] Styled sidebar with all parameter inputs
- [x] Engineering KPI cards with delta indicators
- [x] Simulation summary metrics
- [x] Engineering assumptions expander
- [x] Session state for cross-tab result sharing

### Phase 4 — Visualizations ✅
- [x] Conversion vs Time chart
- [x] Temperature vs Time (with safety limit & jacket reference)
- [x] Species Concentrations vs Time (4 species)
- [x] Net Reaction Rate vs Time
- [x] Heat Generated vs Heat Removed (with shaded area)
- [x] Consistent dark engineering theme across all plots
- [x] Interactive Plotly figures only (hover, zoom, pan)

### Phase 5 — Scale-Up Module ✅
- [x] Geometric similarity UA scaling: `UA ∝ V^(2/3)`
- [x] 3-volume comparison (10 L, 100 L, 1000 L) via config
- [x] Scale-up KPI summary table (Pandas DataFrame)
- [x] 4-panel comparative Plotly figure
- [x] Per-volume insight cards with all KPIs
- [x] Engineering explanation of thermal scale-up effects
- [x] 7 tests — all passing

### Phase 6 — Safety System ✅
- [x] HAZOP-style `SafetyMonitor` with 4 independent checks
- [x] Temperature check (CRITICAL / WARNING / INFO)
- [x] Cooling adequacy check (UA vs UA_min, Q_gen vs Q_rem)
- [x] Conversion check (CRITICAL if <50% of X_min)
- [x] Batch time check (WARNING if exceeds practical limit)
- [x] Structured `SafetyWarning`: code, severity, cause, consequence, action
- [x] Overall `SafetyReport` with is_safe flag and status
- [x] Dashboard safety status banner with colour-coded alerts
- [x] 6 safety tests — all passing

### Phase 7 — Report Generation ✅
- [x] `ReportGenerator` producing Markdown + styled HTML
- [x] Operating conditions table
- [x] Engineering assumptions section
- [x] Summary KPI table
- [x] Safety assessment with per-warning detail
- [x] Embedded interactive Plotly figures (optional)
- [x] Download button in Streamlit export tab
- [x] Timestamped filenames with author field
- [x] Dark-themed HTML output

---

## 🚀 Features

| Feature | Description |
|---|---|
| **Rigorous ODE Model** | Coupled mass + energy balances, Radau stiff solver |
| **Arrhenius Kinetics** | Forward/reverse rates, equilibrium constant, catalyst factor |
| **Interactive Dashboard** | 4-tab Streamlit app with dark engineering theme |
| **5 Plotly Charts** | Conversion, Temperature, Concentrations, Rate, Heat balance |
| **Scale-Up Analysis** | Geometric similarity UA scaling across 3 volumes |
| **Safety Monitor** | HAZOP-style checks with cause/consequence/action |
| **Report Export** | Self-contained HTML with embedded interactive plots |
| **Configuration-Driven** | YAML → Pydantic v2 → typed access throughout |
| **45 Unit Tests** | Mass balance, kinetics, solver, safety, scale-up |

---

## 🗂️ Software Architecture

```
reactwin/
├── app/
│   ├── main.py              # Streamlit entry point, CSS, tab routing
│   ├── sidebar.py           # Parameter input panel
│   ├── ui_helpers.py        # Reusable KPI cards, section headers
│   ├── tab_simulation.py    # Simulation tab (KPIs + charts)
│   ├── tab_scaleup.py       # Scale-up analysis tab
│   ├── tab_safety.py        # Safety assessment tab
│   └── tab_report.py        # Report export tab
├── simulation/
│   ├── kinetics.py          # Arrhenius rate constants, net rate
│   ├── balances.py          # Mass & energy balance ODEs
│   ├── reactor.py           # BatchReactor facade
│   └── solver.py            # ODE integration, SimulationResult
├── visualization/
│   └── plots.py             # Plotly figure factory (5 chart types)
├── scaleup/
│   └── scaleup_engine.py    # UA scaling, scenario runner, summary table
├── safety/
│   └── safety_monitor.py    # HAZOP checks, SafetyReport
├── reports/
│   └── report_generator.py  # Markdown + HTML report builder
├── configs/
│   ├── default_reactor.yaml # All default parameters
│   └── config_loader.py     # Pydantic v2 typed loader
tests/
├── test_config.py
├── test_kinetics.py
├── test_solver.py
├── test_scaleup.py
└── test_safety.py
```

---

## 🔬 Engineering Background

### Reaction

```
A (Acid) + B (Alcohol) ⇌ Ester + Water
```

A generic reversible esterification (e.g. Fischer esterification of acetic acid + ethanol → ethyl acetate + water).

### Reaction Kinetics

**Arrhenius equation:**
```
k(T) = A · exp(−Ea / R·T)
```

**Net rate law (elementary, liquid-phase):**
```
r_net = k_f(T)·[A]·[B] − k_r(T)·[E]·[W]
```

**Equilibrium constant:**
```
Keq(T) = k_f(T) / k_r(T) = (A_f/A_r) · exp(−(Ea_f − Ea_r)/RT)
```

### Mass Balances (batch, well-mixed)

```
dC_A/dt = −r_net
dC_B/dt = −r_net
dC_E/dt = +r_net
dC_W/dt = +r_net
```

### Energy Balance

```
ρ·Cp · dT/dt = (−ΔHr)·r_net − (UA/V)·(T − T_jacket)
```

Where:
- `Q_gen = −ΔHr · r_net · V`  (positive when exothermic)
- `Q_rem = UA · (T − T_jacket)` (positive when T > T_jacket)

### Scale-Up Methodology

Geometric similarity → heat transfer area scales as `V^(2/3)`:
```
UA_scaled = UA_base × (V_scaled / V_base)^(2/3)
```

---

## 📦 Installation

```bash
# Clone
git clone https://github.com/yourname/ReacTwin.git
cd ReacTwin

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## ▶️ Usage

```bash
# Launch the dashboard
streamlit run reactwin/app/main.py

# Run tests
PYTHONPATH=. python -m pytest tests/ -v

# Run with coverage
PYTHONPATH=. python -m pytest tests/ --cov=reactwin --cov-report=term-missing
```

---

## ⚙️ Configuration

All parameters are editable in `reactwin/configs/default_reactor.yaml`. The Streamlit sidebar overrides these at runtime without modifying the file.

Key parameters:

| Parameter | Symbol | Default | Units |
|---|---|---|---|
| Pre-exponential (fwd) | A_f | 1×10⁷ | L/(mol·min) |
| Activation energy (fwd) | Ea_f | 60,000 | J/mol |
| Heat of reaction | ΔH_rxn | −50,000 | J/mol |
| Initial temperature | T₀ | 350 | K |
| Reactor volume | V | 10 | L |
| Jacket temperature | T_j | 300 | K |
| Heat transfer coeff. | UA | 500 | J/(min·K) |

---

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

---