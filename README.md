# Workora — Interactive Analytics Dashboard (Streamlit)

A five-page interactive dashboard built from the **Workora Dashboard Pack**:
acquisition and engagement, regional demand, customer retention, and a checkout
experiment — plus a data-notes page that documents every cleaning decision.

**All four datasets are synthetic learning data.** Nothing here represents real
Workora business results.

---

## What is in this folder

```
app.py                  the dashboard (Streamlit)
data_prep.py            loading, cleaning, calculated fields, aggregates
requirements.txt        Python dependencies
README.md               this file
data/
  web_traffic.csv       900 sessions
  regional_market.csv   400 region records
  customer_churn.csv    605 customer records (deliberately messy)
  checkout_ab_test.csv  1,200 experiment visitors
```

## Pages

| Page | What it shows |
|---|---|
| **Overview** | The four headline KPI cards (Total Revenue, Active Users, Churn %, Avg Ticket Size), each labelled with the dataset it comes from; daily sessions vs registrations; churn by contract; registrations by source |
| **Acquisition & Engagement** | Date-range, source, device and region filters; sessions, registration rate, average session; sessions by source; conversion by device; landing-page table; daily trend |
| **Regional Demand** | Population-segment and state filters; a demand map sized by search demand and coloured by lead conversion; demand vs competition; cost per lead by state; full state table |
| **Retention** | Region, subscription and contract filters; churn by contract type, tenure band, support tickets and late payments |
| **Experiment** | Control vs variant conversion, funnel and revenue per visitor, with the significance result stated |
| **Data notes** | The live cleaning log, calculated-field definitions, assumptions and exclusions |

## Run it locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

It opens at `http://localhost:8501`.

## Publish a live link (Streamlit Community Cloud — free)

The submission needs a public URL. Streamlit Community Cloud deploys straight
from a GitHub repository, so the steps are:

1. **Create a GitHub account** (if you do not have one) at github.com.
2. **Create a new repository** — name it `workora-dashboard`, set it **Public**.
3. **Upload these files** into the repository, keeping the folder structure:
   `app.py`, `data_prep.py`, `requirements.txt`, `README.md`, and the four CSVs
   inside a folder called `data`.
   - On the repository page use **Add file → Upload files**, drag them in, then
     **Commit changes**. To create the `data` folder, upload the CSVs with the
     path `data/web_traffic.csv` — GitHub creates the folder automatically if you
     type `data/` before the filename, or drag the folder itself.
4. **Go to** share.streamlit.io and sign in with GitHub.
5. **New app** → choose your repository → branch `main` → main file path `app.py`
   → **Deploy**.
6. Wait two to three minutes. You get a URL like
   `https://workora-dashboard-xxxx.streamlit.app`.
7. **Test it in a private browser window** — the reviewer will open it without
   your login. Then submit that URL.

### If deployment stalls

- Check the build log on Streamlit Cloud; the usual cause is a missing file or a
  CSV not inside `data/`.
- Make sure the repository is **Public** — private repos need extra permissions.
- If you cannot get a URL at all, record a short screen walkthrough instead:
  show each of the five pages, click a filter on two of them, and narrate what
  changes. Workora accepts a video walkthrough as the proof.

## Data notes (also shown inside the app)

- **No cross-dataset joins.** The four files share no key (`SessionID`,
  `RegionID`, `CustomerID`, `VisitorID` are unrelated), so nothing is merged.
  Each KPI names its source dataset instead of pretending to be one business total.
- **customer_churn.csv cleaning:** 5 exact duplicate rows removed; 10
  `TotalChargesINR` values stored as `"unknown"` imputed as
  `MonthlyChargesINR × TenureMonths`; 13 missing `Region` values labelled
  `Unknown` and kept; 6 extreme `MonthlyChargesINR` values winsorised at the 99th
  percentile (₹5,193).
- **Calculated fields:** `EstMonthlyLeads = demand × conversion`,
  `EstAcquisitionSpend = leads × acquisition cost`,
  `DemandPerCompetitor = demand ÷ competitors`,
  `AvgMonthlySpend = TotalCharges ÷ Tenure`.
- **Nothing excluded** from the traffic (900), market (400) or experiment (1,200)
  files.
- **Churn figures are computed after cleaning**, so the dashboard shows 600
  customers and a 41.2% churn rate rather than the raw file's numbers.
