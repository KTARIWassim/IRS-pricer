# Interest Rate Swap Pricer

A Python toolkit for pricing, valuing, and analyzing interest rate swaps — built from real-world experience structuring an IRS contract between a leasing company and a commercial bank in Tunisia.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)

---

## Overview

Interest rate swaps are the most traded OTC derivative globally. This toolkit provides:

- **Yield Curve Construction** — Bootstrap zero rates from market instruments (deposits, FRAs, swaps)
- **Swap Pricing** — Compute par swap rates and fair values for fixed-for-floating swaps
- **Mark-to-Market Valuation** — Revalue existing swaps under shifting yield curves
- **Risk Analytics** — DV01, PV01, duration, convexity, and key rate durations
- **Scenario Engine** — Parallel shifts, steepeners, flatteners, and custom curve shocks
- **Cash Flow Scheduling** — Generate full amortization and payment schedules
- **Visualization** — Yield curves, PV profiles, sensitivity charts

## Project Structure

```
irs-pricer/
├── data/
│   ├── market_rates.csv          # Market instrument rates for bootstrapping
│   └── swap_portfolio.csv        # Portfolio of existing swap positions
├── src/
│   ├── __init__.py
│   ├── yield_curve.py            # Yield curve bootstrapping and interpolation
│   ├── swap_pricer.py            # IRS pricing and valuation engine
│   ├── risk_analytics.py         # DV01, duration, key rate durations
│   ├── cash_flows.py             # Payment schedule generation
│   ├── scenario_engine.py        # Curve scenario and stress testing
│   └── visualization.py          # Charts and dashboards
├── notebooks/
│   └── irs_analysis.ipynb        # Full walkthrough notebook
├── tests/
│   └── test_pricer.py            # Unit tests
├── outputs/                      # Generated charts
├── requirements.txt
├── .gitignore
└── README.md
```

## Quick Start

```bash
git clone https://github.com/wassimktari/irs-pricer.git
cd irs-pricer
pip install -r requirements.txt
python -m src.swap_pricer
```

Or explore interactively:

```bash
jupyter notebook notebooks/irs_analysis.ipynb
```

## Key Features

### Yield Curve Bootstrapping

Build discount factor and zero-rate curves from market data using piecewise linear interpolation on zero rates, with support for deposits (short end), FRAs (middle), and swap rates (long end).

### Swap Pricing Engine

Price plain vanilla fixed-for-floating swaps with configurable:
- Notional (amortizing or bullet)
- Fixed rate and floating index
- Payment frequency (quarterly, semi-annual, annual)
- Day count conventions (ACT/360, ACT/365, 30/360)

### Risk Analytics

Compute first and second order sensitivities:
- **DV01 / PV01** — P&L impact of a 1bp parallel shift
- **Modified Duration** — percentage price sensitivity
- **Convexity** — curvature of the price-yield relationship
- **Key Rate Durations** — sensitivity to individual tenor points

### Scenario Analysis

Stress-test swap portfolios under:
- Parallel shifts (+/- 50bp, 100bp, 200bp)
- Bull/bear steepeners and flatteners
- Historical replay scenarios
- Custom point-by-point curve shocks

## Context

This project is based on my work structuring a real interest rate swap between **TLF Leasing Company** and **BNA Bank** in Tunisia, where I designed the instrument to manage interest rate risk and optimize financing costs for both counterparties.

## Tech Stack

| Tool | Purpose |
|------|---------|
| Python | Core language |
| NumPy / SciPy | Numerical methods |
| Pandas | Data handling |
| Matplotlib / Seaborn | Visualization |
| Jupyter | Interactive analysis |

## License

MIT License — see [LICENSE](LICENSE) for details.

## Author

**Wassim Ktari**
- Portfolio: [wassimktari.com](https://wassimktari.com)
- LinkedIn: [/in/wassimktari](https://linkedin.com/in/wassimktari)
- Email: wassim.ktari23@gmail.com
