"""
data_prep.py — cleaning, calculated fields and aggregates for the Workora
Dashboard Pack. All four datasets are synthetic learning data.

Every transformation here is documented in README.md and printed by
cleaning_log() so the dashboard can show exactly what was changed.
"""
from pathlib import Path
import numpy as np
import pandas as pd

_HERE = Path(__file__).parent
DATA_DIR = _HERE / "data" if (_HERE / "data" / "web_traffic.csv").exists() else _HERE


# ---------------------------------------------------------------- loading
def load_all(data_dir=DATA_DIR):
    d = Path(data_dir)
    traffic = pd.read_csv(d / "web_traffic.csv")
    market  = pd.read_csv(d / "regional_market.csv")
    churn   = pd.read_csv(d / "customer_churn.csv")
    ab      = pd.read_csv(d / "checkout_ab_test.csv")
    return traffic, market, churn, ab

# ---------------------------------------------------------------- cleaning
def clean_traffic(df):
    out = df.copy()
    out["Date"] = pd.to_datetime(out["Date"], errors="coerce")
    for c in ["SessionDurationSec", "PageViews"]:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    out = out.dropna(subset=["Date"])
    out["Registered_"] = (out["Registered"] == "Yes").astype(int)
    out["Started_"]    = (out["StartedRegistration"] == "Yes").astype(int)
    out["Bounced_"]    = (out["Bounced"] == "Yes").astype(int)
    out["Month"]       = out["Date"].dt.to_period("M").dt.to_timestamp()
    return out

def clean_market(df):
    out = df.copy()
    num = ["Latitude", "Longitude", "MonthlySearchDemand", "ExistingCompetitors",
           "MedianAnnualIncomeINR", "LeadConversionRate", "EstimatedAcquisitionCostINR"]
    for c in num:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    out = out.dropna(subset=["Latitude", "Longitude"])
    # calculated fields
    out["EstMonthlyLeads"] = out["MonthlySearchDemand"] * out["LeadConversionRate"]
    out["EstAcquisitionSpend"] = out["EstMonthlyLeads"] * out["EstimatedAcquisitionCostINR"]
    out["DemandPerCompetitor"] = out["MonthlySearchDemand"] / out["ExistingCompetitors"].replace(0, np.nan)
    return out

def clean_churn(df, log=None):
    """Returns cleaned churn frame. Records every decision in `log` if given."""
    out = df.copy()
    n0 = len(out)

    dup = int(out.duplicated().sum())
    out = out.drop_duplicates()

    out["TotalChargesINR"] = pd.to_numeric(out["TotalChargesINR"], errors="coerce")
    n_unk = int(out["TotalChargesINR"].isna().sum())
    out["TotalChargesINR"] = out["TotalChargesINR"].fillna(
        out["MonthlyChargesINR"] * out["TenureMonths"])

    n_reg = int(out["Region"].isna().sum())
    out["Region"] = out["Region"].fillna("Unknown")

    cap = out["MonthlyChargesINR"].quantile(0.99)
    n_out = int((out["MonthlyChargesINR"] > cap).sum())
    out["MonthlyChargesINR"] = out["MonthlyChargesINR"].clip(upper=cap)

    out["TenureMonths"] = out["TenureMonths"].clip(lower=0)
    out["AvgMonthlySpend"] = np.where(
        out["TenureMonths"] > 0,
        out["TotalChargesINR"] / out["TenureMonths"].replace(0, np.nan),
        out["MonthlyChargesINR"])
    out["AvgMonthlySpend"] = out["AvgMonthlySpend"].fillna(out["MonthlyChargesINR"])
    out["Churned"] = (out["Churn"] == "Yes").astype(int)

    if log is not None:
        log.extend([
            f"customer_churn.csv: {n0} rows loaded",
            f"Removed {dup} exact duplicate rows -> {len(out)} rows",
            f"TotalChargesINR stored as text with 'unknown': {n_unk} values imputed as MonthlyCharges x TenureMonths",
            f"Region missing on {n_reg} rows -> labelled 'Unknown' (kept, not dropped)",
            f"MonthlyChargesINR: {n_out} values above the 99th percentile (Rs {cap:,.0f}) winsorised to that cap",
            f"Calculated field AvgMonthlySpend = TotalChargesINR / TenureMonths (MonthlyChargesINR where tenure = 0)",
        ])
    return out

def clean_ab(df, log=None):
    out = df.copy()
    out["Timestamp"] = pd.to_datetime(out["Timestamp"], errors="coerce")
    out = out.dropna(subset=["Timestamp"])
    out["Converted_"] = (out["Converted"] == "Yes").astype(int)
    out["Checkout_"]  = (out["CheckoutStarted"] == "Yes").astype(int)
    out["Date"] = out["Timestamp"].dt.date
    if log is not None:
        log.append(f"checkout_ab_test.csv: {len(out)} visitors, "
                   f"{out['Converted_'].sum()} conversions ({out['Converted_'].mean()*100:.2f}%)")
    return out

# ---------------------------------------------------------------- KPIs
def headline_kpis(traffic, churn, ab):
    """The four cards the brief asks for, each with its source stated."""
    revenue = float(ab["OrderValueINR"].sum())
    buyers  = int(ab["Converted_"].sum())
    return {
        "Total Revenue (INR)": revenue,
        "Revenue source": "checkout_ab_test: sum of OrderValueINR",
        "Active Users": int((churn["Churned"] == 0).sum()),
        "Active users source": "customer_churn: customers with Churn = No",
        "Churn %": float(churn["Churned"].mean() * 100),
        "Churn source": "customer_churn: churned / all cleaned customers",
        "Avg Ticket Size (INR)": revenue / buyers if buyers else np.nan,
        "Ticket source": "checkout_ab_test: mean OrderValueINR among converters",
        "Sessions": int(len(traffic)),
        "Conversion %": float(traffic["Registered_"].mean() * 100),
    }

# ---------------------------------------------------------------- aggregates
def traffic_daily(df):
    g = df.groupby("Date")
    return pd.DataFrame({
        "Sessions": g.size(),
        "Registrations": g["Registered_"].sum(),
        "Bounces": g["Bounced_"].sum(),
    }).reset_index()

def traffic_by(df, dim):
    g = df.groupby(dim)
    t = pd.DataFrame({
        "Sessions": g.size(),
        "Registrations": g["Registered_"].sum(),
        "Bounces": g["Bounced_"].sum(),
        "AvgDuration": g["SessionDurationSec"].mean(),
        "Pageviews": g["PageViews"].sum(),
    })
    t["Conversion %"] = t["Registrations"] / t["Sessions"] * 100
    t["Bounce %"] = t["Bounces"] / t["Sessions"] * 100
    t["PV per session"] = t["Pageviews"] / t["Sessions"]
    return t.sort_values("Sessions", ascending=False)

def market_by_state(df):
    g = df.groupby("State")
    t = pd.DataFrame({
        "Regions": g.size(),
        "Demand": g["MonthlySearchDemand"].sum(),
        "Competitors": g["ExistingCompetitors"].mean(),
        "Conversion": g["LeadConversionRate"].mean(),
        "Income": g["MedianAnnualIncomeINR"].mean(),
        "Leads": g["EstMonthlyLeads"].sum(),
        "Spend": g["EstAcquisitionSpend"].sum(),
    })
    t["Demand per competitor"] = t["Demand"] / t["Competitors"]
    t["Cost per lead"] = t["Spend"] / t["Leads"]
    return t.sort_values("Demand", ascending=False)

def churn_by(df, dim):
    g = df.groupby(dim)
    t = pd.DataFrame({
        "Customers": g.size(),
        "Churned": g["Churned"].sum(),
        "Avg tenure": g["TenureMonths"].mean(),
        "Avg monthly": g["MonthlyChargesINR"].mean(),
        "Avg tickets": g["SupportTickets"].mean(),
    })
    t["Churn %"] = t["Churned"] / t["Customers"] * 100
    return t.sort_values("Churn %", ascending=False)

def ab_summary(df):
    g = df.groupby("Variant")
    t = pd.DataFrame({
        "Visitors": g.size(),
        "Checkout starts": g["Checkout_"].sum(),
        "Conversions": g["Converted_"].sum(),
        "Revenue": g["OrderValueINR"].sum(),
    })
    t["Conversion %"] = t["Conversions"] / t["Visitors"] * 100
    t["Checkout %"] = t["Checkout starts"] / t["Visitors"] * 100
    t["Revenue per visitor"] = t["Revenue"] / t["Visitors"]
    return t

# ---------------------------------------------------------------- audit
def cleaning_log(traffic_raw, market_raw, churn_raw, ab_raw, traffic, market, churn, ab):
    log = []
    log.append(f"web_traffic.csv: {len(traffic_raw)} rows -> {len(traffic)} after date parsing; "
               f"{len(traffic)} unique SessionIDs")
    log.append(f"regional_market.csv: {len(market_raw)} rows, {market_raw['RegionID'].nunique()} unique RegionIDs; "
               f"calculated EstMonthlyLeads = demand x conversion, Cost per lead = spend / leads")
    clean_churn(churn_raw, log)
    clean_ab(ab_raw, log)
    log.append("No rows were joined across datasets: the four files share no key. "
               "Each page reports its own source, and headline KPIs state their origin.")
    log.append("All records are synthetic learning data, not Workora business results.")
    return log

if __name__ == "__main__":
    tr, mk, ch, ab = load_all()
    tr, mk = clean_traffic(tr), clean_market(mk)
    ch, ab = clean_churn(ch), clean_ab(ab)
    k = headline_kpis(tr, ch, ab)
    for key, val in k.items():
        print(f"{key:26s} {val}")
    print()
    for line in cleaning_log(*load_all(), tr, mk, ch, ab):
        print("-", line)
    print("\nTop sources:\n", traffic_by(tr, "Source").round(2).head())
    print("\nChurn by contract:\n", churn_by(ch, "ContractType").round(2))
    print("\nA/B:\n", ab_summary(ab).round(2))
