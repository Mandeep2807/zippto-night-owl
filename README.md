# Zippto Night Owl
### Decision room · Data Analyst (Gen AI) · India AI Open Round 2

**The business decision:** retain a measured night-delivery pilot, but stop scaling blanket free delivery. Night orders contribute INR -21.52/order after full night store cost, despite 85.72% night repeat and 80.31% on-time delivery. Free delivery raises night frequency 14.85%, but worsens variable contribution per assigned user and its lift fades by week eight.

## Open in 30 seconds

1. Extract the ZIP. Open **dashboard.html** directly in a browser: no server, account, dependencies or internet required.
2. Open **report/Zippto_Night_Owl_Report.pdf** (8-page full report) and **report/Zippto_CFO_Memo.pdf** (one page).
3. Open **analysis.ipynb** in Jupyter, or reproduce everything from the command line below.

## Reproduce from the original files

Python 3.10+; tested on Python 3.12. The source archive is already extracted under `data/raw/` in the submission ZIP. If cloning the public repo without raw data, download the competition-provided [v1.1 dataset](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip), then unzip its contents directly into `data/raw/`.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
python verify.py
python -m unittest discover -s tests -v
# Optional frontend JS checks (Node.js)
node tests/check_dashboard.js
# Run the Streamlit dashboard
streamlit run app.py
```

`run.py` rebuilds outputs and the offline dashboard, report and CFO memo. `verify.py` runs independent SQLite queries against the materialized cleaned fact table and creates `answers.sql` and `outputs/sql_verification.txt`. Hashes of raw inputs are recorded in `outputs/raw_sha256.json`. All dates are IST; all monetary amounts are INR.

## Submission checklist

| Requirement | Evidence |
|---|---|
| M1 | `outputs/data_quality.csv`, `city_mapping.csv`, `audit.json`, report page 2; assertions in run.py |
| M2 | `economics_band.csv`, `economics_city.csv`, `economics_hour.csv`, `store_nights.csv`, report page 3 |
| M3 | `outputs/12_answers.csv`, `answers.sql`, `outputs/sql_verification.txt`, report pages 7–8, dashboard Audit tab |
| M4 | `experiment.csv`, `experiment_adjusted.csv`, `experiment_weekly.csv`, `experiment_checks.json`, `experiment_fee_compliance.csv`, `novelty_contrast.json`, report pages 4–5 |
| M5 | `dashboard.html`, `app.py` (Streamlit), filters, hour/city drill-down, exact repeat rates, slice CSV export |
| M6 | `report/Zippto_CFO_Memo.pdf` |
| M7 | report page 6 and `AI_JUDGMENT.md` |
| Bonus | Day spillover, rolling-origin four-week night forecast, break-even decision lab, grounded local question router |

## Definitions and analytical judgment

- **Window:** 00:00 <= hour < 04:00 IST; post-launch starts 28 Sep 2026 inclusive. Last delivered order 22 Nov; 56 operating nights; 16 enabled stores. Source app timestamps are naive IST; legacy_pos timestamps are UTC Z. Convert before deduplication. Duplicate IDs agree after canonicalization; never dedup on raw full row only.
- **Refunds:** negative rows are identified by status and the `-R` suffix; deduct their absolute GMV from the original eligible delivered order, using parent city/time. No unmatched clean refunds. AOV is gross GMV/order; net GMV deducts refunds; refund rate is refunded GMV/gross GMV.
- **Primary margin:** cost sheet explicitly specifies 22% × (GMV − discount) + delivery fee − rider(hour) − INR 7 packaging − allocated night store cost. No explicit refund term in the cost-sheet formula; show separately a sensitivity subtracting 22% of refunded GMV. Neither is a complete company P&L. Fixed cost is accrued for every enabled store-night, even zero-demand nights. Allocate active store-night cost to its own orders and any zero-night expense across the city-week's night orders; if an entire city-week has zero orders, stop rather than silently omit cost. In this dataset every expected store-night has an order. Group/hour allocations are accounting, not causal fixed costs.
- **Dashboard:** filters apply to the full post-launch delivered facts. Repeat uses exact pseudonymous customer counts within the selected slice (not an average of segment rates). Empty selections show no orders; ratio cards display zero as a UI convention. Experiment, forecast, answers and scenario benchmark use the fixed full-market analysis and are labeled as such. Net GMV displayed in lakh for space; gross GMV shown below. Export aggregate slice only.
- **Experiment:** assigned users are the unit, including zero-order users. User-level Welch mean differences and 95% CIs; user-clustered delta ratio inference for AOV and CM/order. SRM exact binomial, city contingency test, pre-period balance and HC3 covariate adjustment. No multiplicity correction: frequency is primary for this readout, other metrics exploratory (not a preregistration claim). Late-minus-early uses within-user contrast. Fee compliance verified. No causal effect claimed for observed night-user cohorts.
- **Forecast:** rolling-origin validation with 3-week minimum training, 5 one-step folds; compare last-week, trailing 3 and damped trend. Heuristic planning ranges based on rolling residual RMSE and horizon; not calibrated prediction intervals, given eight weeks.
- **AI router:** deterministic, local and auditable. It is not a general LLM or actual generative chatbot. This avoids ungrounded business numbers.

## Public GitHub + live dashboard (required by the competition)

This ZIP is submission-ready **as code/artifacts**, but the GitHub repository and live Streamlit URL must be created in your own account. Do not submit before confirming both links work in an incognito browser.

1. Create a NEW public repository on GitHub after the brief unlocks (e.g. `zippto-night-owl`).
2. Open the extracted project folder in VS Code or terminal. The `.gitignore` excludes the supplied raw data and large clean order file so the public repo contains reproducible code, aggregated outputs and the report. Confirm the contest's dataset redistribution rules before committing it; the README provides the official download.
3. Push the project:

```bash
git init
git add .
git commit -m "Zippto Night Owl evidence-led analyst submission"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/zippto-night-owl.git
git push -u origin main
```

4. Open [Streamlit Community Cloud](https://share.streamlit.io/), choose your GitHub repo, branch `main`, main file `app.py`; deploy the app using `requirements.txt`. The prebuilt dashboard travels with the code and needs no raw CSV on the server.
5. Confirm the live dashboard loads, filters, drill-downs and export work. Use the public GitHub URL for repo, the GitHub PDF blob URL for the report (open `report/Zippto_Night_Owl_Report.pdf` in the repo and copy the address), and your generated Streamlit app URL for the live dashboard. Do not use placeholder URLs.
6. Optional alternative local: double-click `dashboard.html` or run `streamlit run app.py`. Localhost and local HTML are not public dashboard links.

## Walkthrough: the 90-second narrative

1. **CFO is right on current accounting:** night volume earns variable contribution, yet 896 store-nights cost INR 2.06m; loss INR 631.5k. Near-break-even Bengaluru vs worst Hyderabad demonstrates fixed-cost dilution.
2. **Growth isn't wrong about frequency:** ITT +14.85% orders/assigned user and 85.72% observed repeat. But conversion and AOV show no meaningful statistically supported uplift, incremental variable CM/user is negative, and week-eight lift vanishes.
3. **Decide, don't just describe:** keep a capped pilot, test offer thresholds and store-hour coverage with explicit margin and service guardrails. Use the scenario lab to show volume/revenue needed to break even.

See `WALKTHROUGH.md` for examiner questions.
