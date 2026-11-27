"""
Workora — Data Analytics Dashboard
==================================
Multi-page interactive dashboard built from the Workora Dashboard Pack
(four synthetic datasets). Run with:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from data_prep import (load_all, clean_traffic, clean_market, clean_churn, clean_ab,
                       headline_kpis, traffic_daily, traffic_by, market_by_state,
                       churn_by, ab_summary, cleaning_log)

st.set_page_config(page_title="Workora Analytics Dashboard", page_icon="📊",
                   layout="wide", initial_sidebar_state="expanded")

NAVY = "#1F3864"; BLUE = "#4C72B0"; ORANGE = "#DD8452"; GREEN = "#55A868"; RED = "#C44E52"

# ------------------------------------------------------------------ data
@st.cache_data(show_spinner=False)
def get_data():
    tr_raw, mk_raw, ch_raw, ab_raw = load_all()
    tr, mk = clean_traffic(tr_raw), clean_market(mk_raw)
    ch, ab = clean_churn(ch_raw), clean_ab(ab_raw)
    log = cleaning_log(tr_raw, mk_raw, ch_raw, ab_raw, tr, mk, ch, ab)
    return tr, mk, ch, ab, log

traffic, market, churn, ab, LOG = get_data()

# ------------------------------------------------------------------ style
st.markdown(f"""
<style>
  .block-container {{padding-top: 2.2rem; max-width: 1400px;}}
  h1, h2, h3 {{color: {NAVY};}}
  div[data-testid="stMetric"] {{
      background: #F7F9FC; border: 1px solid #DCE3EE; border-radius: 10px;
      padding: 14px 16px 10px 16px;}}
  div[data-testid="stMetricLabel"] p {{font-size: 0.82rem; color: #555555;}}
  div[data-testid="stMetricValue"] {{color: {NAVY};}}
  .srcnote {{font-size: 0.76rem; color: #777777; margin-top: -6px;}}
  .banner {{background:#FFF8E1; border-left:4px solid {ORANGE}; padding:10px 14px;
            border-radius:6px; font-size:0.86rem; color:#5a4a1a;}}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ sidebar
st.sidebar.title("Workora Analytics")
page = st.sidebar.radio("Page", [
    "Overview", "Acquisition & Engagement", "Regional Demand", "Retention", "Experiment", "Data notes"
], label_visibility="collapsed")
st.sidebar.markdown("---")

def daterange(label, series):
    lo, hi = series.min().date(), series.max().date()
    return st.sidebar.date_input(label, value=(lo, hi), min_value=lo, max_value=hi)

# ------------------------------------------------------------------ pages
if page == "Overview":
    st.title("Data Analytics Dashboard")
    st.markdown('<div class="banner">All figures come from four <b>synthetic</b> datasets supplied '
                'for this exercise. They are not Workora business results. Each KPI names its source '
                'because the four files share no common key and cannot be joined.</div>',
                unsafe_allow_html=True)
    st.write("")

    k = headline_kpis(traffic, churn, ab)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Revenue", f"₹{k['Total Revenue (INR)']:,.0f}")
    c1.markdown(f"<div class='srcnote'>{k['Revenue source']}</div>", unsafe_allow_html=True)
    c2.metric("Active Users", f"{k['Active Users']:,}")
    c2.markdown(f"<div class='srcnote'>{k['Active users source']}</div>", unsafe_allow_html=True)
    c3.metric("Churn Rate", f"{k['Churn %']:.2f}%")
    c3.markdown(f"<div class='srcnote'>{k['Churn source']}</div>", unsafe_allow_html=True)
    c4.metric("Avg Ticket Size", f"₹{k['Avg Ticket Size (INR)']:,.0f}")
    c4.markdown(f"<div class='srcnote'>{k['Ticket source']}</div>", unsafe_allow_html=True)

    st.write("")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Sessions", f"{k['Sessions']:,}")
    c2.metric("Registration Rate", f"{k['Conversion %']:.2f}%")
    c3.metric("Customers", f"{len(churn):,}")
    c4.metric("Experiment Visitors", f"{len(ab):,}")

    st.markdown("### How the four datasets fit together")
    st.dataframe(pd.DataFrame({
        "Dataset": ["web_traffic", "regional_market", "customer_churn", "checkout_ab_test"],
        "Rows": [len(traffic), len(market), len(churn), len(ab)],
        "Grain": ["one row per session", "one row per region record",
                  "one row per customer", "one row per visitor"],
        "Unique key": ["SessionID", "RegionID", "CustomerID", "VisitorID"],
        "Feeds": ["acquisition, engagement, registration", "market demand and competition",
                  "retention and churn", "experiment and revenue"],
    }), hide_index=True, width='stretch')

    st.markdown("### Daily sessions and registrations")
    d = traffic_daily(traffic)
    d["Registrations (7-day avg)"] = d["Registrations"].rolling(7, min_periods=1).mean().round(2)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=d.Date, y=d.Sessions, name="Sessions", marker_color=BLUE, opacity=.55))
    fig.add_trace(go.Scatter(x=d.Date, y=d["Registrations (7-day avg)"],
                             name="Registrations (7-day average)", mode="lines",
                             line=dict(color=ORANGE, width=2.5), yaxis="y2"))
    fig.update_layout(height=380, margin=dict(l=0, r=0, t=10, b=0),
                      yaxis=dict(title="Sessions", rangemode="tozero"),
                      yaxis2=dict(title="Registrations per day", overlaying="y", side="right",
                                  showgrid=False, rangemode="tozero"),
                      legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, width='stretch')

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Churn by contract type")
        t = churn_by(churn, "ContractType").reset_index()
        st.plotly_chart(px.bar(t, x="ContractType", y="Churn %", color="Churn %",
                               color_continuous_scale="Reds", text="Churn %", height=330)
                        .update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0), coloraxis_showscale=False),
                        width='stretch')
    with c2:
        st.markdown("### Registrations by traffic source")
        t = traffic_by(traffic, "Source").reset_index()
        st.plotly_chart(px.bar(t, x="Source", y="Conversion %", color="Conversion %",
                               color_continuous_scale="Blues", text="Conversion %", height=330)
                        .update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0), coloraxis_showscale=False),
                        width='stretch')

elif page == "Acquisition & Engagement":
    st.title("Acquisition & Engagement")
    st.caption("Source: web_traffic.csv — one row per session.")

    dr = daterange("Date range", traffic.Date)
    src = st.sidebar.multiselect("Source (category)", sorted(traffic.Source.unique()))
    dev = st.sidebar.multiselect("Device", sorted(traffic.DeviceCategory.unique()))
    reg = st.sidebar.multiselect("Region", sorted(traffic.Region.unique()))

    d = traffic.copy()
    if isinstance(dr, (tuple, list)) and len(dr) == 2:
        d = d[(d.Date >= pd.Timestamp(dr[0])) & (d.Date <= pd.Timestamp(dr[1]))]
    if src: d = d[d.Source.isin(src)]
    if dev: d = d[d.DeviceCategory.isin(dev)]
    if reg: d = d[d.Region.isin(reg)]
    if d.empty:
        st.warning("No sessions match these filters."); st.stop()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Sessions", f"{len(d):,}")
    c2.metric("Registrations", f"{int(d.Registered_.sum()):,}")
    c3.metric("Registration Rate", f"{d.Registered_.mean()*100:.2f}%")
    c4.metric("Avg Session", f"{d.SessionDurationSec.mean():.0f} s")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Sessions by source")
        t = traffic_by(d, "Source").reset_index()
        st.plotly_chart(px.bar(t, x="Sessions", y="Source", orientation="h",
                               color="Conversion %", color_continuous_scale="Blues",
                               height=340, text="Sessions")
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0), yaxis_title=""),
                        width='stretch')
    with c2:
        st.markdown("### Conversion by device")
        t = traffic_by(d, "DeviceCategory").reset_index()
        st.plotly_chart(px.bar(t, x="DeviceCategory", y="Conversion %", color="DeviceCategory",
                               text="Conversion %", height=340)
                        .update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0), showlegend=False,
                                       yaxis_title="Registration rate (%)"),
                        width='stretch')

    st.markdown("### Landing-page performance")
    t = traffic_by(d, "LandingPage").reset_index()
    st.dataframe(t.round(2), hide_index=True, width='stretch')

    st.markdown("### Daily sessions")
    dd = traffic_daily(d)
    st.plotly_chart(px.area(dd, x="Date", y="Sessions", height=300)
                    .update_layout(margin=dict(l=0, r=0, t=10, b=0)), width='stretch')

elif page == "Regional Demand":
    st.title("Regional Demand")
    st.caption("Source: regional_market.csv — one row per region record. "
               "Leads and spend are calculated fields, not supplied columns.")

    seg = st.sidebar.multiselect("Population segment (category)", sorted(market.PopulationSegment.unique()))
    stt = st.sidebar.multiselect("State (region)", sorted(market.State.unique()))
    d = market.copy()
    if seg: d = d[d.PopulationSegment.isin(seg)]
    if stt: d = d[d.State.isin(stt)]
    if d.empty:
        st.warning("No records match these filters."); st.stop()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Records", f"{len(d):,}")
    c2.metric("Monthly Search Demand", f"{d.MonthlySearchDemand.sum():,.0f}")
    c3.metric("Est. Monthly Leads", f"{d.EstMonthlyLeads.sum():,.0f}")
    c4.metric("Avg Competitors", f"{d.ExistingCompetitors.mean():.1f}")

    st.markdown("### Demand map")
    fig = px.scatter_geo(d, lat="Latitude", lon="Longitude", size="MonthlySearchDemand",
                         color="LeadConversionRate", hover_name="City",
                         hover_data={"State": True, "MonthlySearchDemand": ":,",
                                     "ExistingCompetitors": True, "Latitude": False,
                                     "Longitude": False, "LeadConversionRate": ":.3f"},
                         color_continuous_scale="YlOrRd", scope="asia", height=520)
    fig.update_geos(fitbounds="locations", visible=False)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0),
                      coloraxis_colorbar=dict(title="Lead conversion"))
    st.plotly_chart(fig, width='stretch')

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Demand vs competition by state")
        t = market_by_state(d).reset_index()
        st.plotly_chart(px.scatter(t, x="Competitors", y="Demand", size="Leads", color="Conversion",
                                   hover_name="State", height=360,
                                   color_continuous_scale="Viridis")
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0)),
                        width='stretch')
    with c2:
        st.markdown("### Cost per lead by state")
        t = market_by_state(d).reset_index().sort_values("Cost per lead")
        st.plotly_chart(px.bar(t, x="Cost per lead", y="State", orientation="h", height=360,
                               color="Cost per lead", color_continuous_scale="Oranges")
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0), yaxis_title="",
                                       coloraxis_showscale=False),
                        width='stretch')

    st.markdown("### State summary")
    st.dataframe(market_by_state(d).round(2), width='stretch')

elif page == "Retention":
    st.title("Retention & Churn")
    st.caption(f"Source: customer_churn.csv — {len(churn)} customers after cleaning "
               "(5 duplicate rows removed, missing values imputed, 6 outliers winsorised). "
               "See Data notes.")

    rgn = st.sidebar.multiselect("Region", sorted(churn.Region.unique()))
    sub = st.sidebar.multiselect("Subscription (category)", sorted(churn.SubscriptionType.unique()))
    con = st.sidebar.multiselect("Contract", sorted(churn.ContractType.unique()))
    d = churn.copy()
    if rgn: d = d[d.Region.isin(rgn)]
    if sub: d = d[d.SubscriptionType.isin(sub)]
    if con: d = d[d.ContractType.isin(con)]
    if d.empty:
        st.warning("No customers match these filters."); st.stop()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Customers", f"{len(d):,}")
    c2.metric("Churned", f"{int(d.Churned.sum()):,}")
    c3.metric("Churn Rate", f"{d.Churned.mean()*100:.2f}%")
    c4.metric("Avg Tenure", f"{d.TenureMonths.mean():.0f} months")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Churn by contract type")
        t = churn_by(d, "ContractType").reset_index()
        st.plotly_chart(px.bar(t, x="ContractType", y="Churn %", color="Churn %",
                               color_continuous_scale="Reds", text="Churn %", height=340)
                        .update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0), coloraxis_showscale=False),
                        width='stretch')
    with c2:
        st.markdown("### Churn rate by tenure band")
        d2 = d.copy()
        d2["Tenure band"] = pd.cut(d2.TenureMonths, [-1, 6, 12, 24, 48, 100],
                                   labels=["0–6m", "7–12m", "13–24m", "25–48m", "49m+"])
        t = d2.groupby("Tenure band", observed=True).agg(Customers=("Churned", "size"),
                                                         Churn=("Churned", "mean")).reset_index()
        t["Churn %"] = t.Churn * 100
        st.plotly_chart(px.bar(t, x="Tenure band", y="Churn %", color="Churn %",
                               color_continuous_scale="Reds", text="Churn %", height=340)
                        .update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0), coloraxis_showscale=False),
                        width='stretch')

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Support tickets vs churn")
        t = d.groupby("SupportTickets").agg(Customers=("Churned", "size"),
                                            Churn=("Churned", "mean")).reset_index()
        t["Churn %"] = t.Churn * 100
        st.plotly_chart(px.line(t, x="SupportTickets", y="Churn %", markers=True, height=320)
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0)),
                        width='stretch')
    with c2:
        st.markdown("### Late payments vs churn")
        t = d.groupby("LatePayments").agg(Customers=("Churned", "size"),
                                          Churn=("Churned", "mean")).reset_index()
        t["Churn %"] = t.Churn * 100
        st.plotly_chart(px.line(t, x="LatePayments", y="Churn %", markers=True, height=320)
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0)),
                        width='stretch')

    st.markdown("### Segment summary")
    st.dataframe(churn_by(d, "SubscriptionType").round(2), width='stretch')

elif page == "Experiment":
    st.title("Checkout Experiment")
    st.caption("Source: checkout_ab_test.csv — one row per visitor. "
               "Conversion = Completed purchase.")

    t = ab_summary(ab)
    a, b = t.loc["A"], t.loc["B"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Control (A)", f"{a['Conversion %']:.2f}%", help="Conversion rate")
    c2.metric("Variant (B)", f"{b['Conversion %']:.2f}%", help="Conversion rate")
    c3.metric("Absolute lift", f"{b['Conversion %']-a['Conversion %']:+.2f} pp")
    c4.metric("Revenue per visitor", f"₹{a['Revenue per visitor']:.2f} → ₹{b['Revenue per visitor']:.2f}")

    st.markdown('<div class="banner">The lift is not statistically significant: '
                'z = 1.31, p = 0.19, 95% CI [−1.16, +5.82] pp. Treat the direction as '
                'promising and the result as inconclusive.</div>', unsafe_allow_html=True)
    st.write("")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Conversion rate by variant")
        tt = t.reset_index()
        st.plotly_chart(px.bar(tt, x="Variant", y="Conversion %", color="Variant",
                               text="Conversion %", height=340,
                               color_discrete_sequence=[BLUE, ORANGE])
                        .update_traces(texttemplate="%{text:.2f}%", textposition="outside")
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0), showlegend=False),
                        width='stretch')
    with c2:
        st.markdown("### Funnel by variant")
        fun = pd.DataFrame({
            "Stage": ["Visitors", "Checkout started", "Converted"],
            "A": [a.Visitors, a["Checkout starts"], a.Conversions],
            "B": [b.Visitors, b["Checkout starts"], b.Conversions]}).melt("Stage", var_name="Variant",
                                                                        value_name="Count")
        st.plotly_chart(px.bar(fun, x="Stage", y="Count", color="Variant", barmode="group",
                               height=340, color_discrete_sequence=[BLUE, ORANGE])
                        .update_layout(margin=dict(l=0, r=0, t=10, b=0)),
                        width='stretch')

    st.markdown("### Summary table")
    st.dataframe(t.round(2), width='stretch')

elif page == "Data notes":
    st.title("Data notes, cleaning and assumptions")
    st.markdown("Everything below is applied in `data_prep.py` and runs on every load, "
                "so the dashboard and this page can never disagree.")
    st.markdown("### Cleaning log")
    for line in LOG:
        st.markdown(f"- {line}")

    st.markdown("### Calculated fields")
    st.dataframe(pd.DataFrame({
        "Field": ["EstMonthlyLeads", "EstAcquisitionSpend", "DemandPerCompetitor",
                  "AvgMonthlySpend", "Churn %", "Conversion %", "Avg Ticket Size"],
        "Definition": ["MonthlySearchDemand × LeadConversionRate",
                       "EstMonthlyLeads × EstimatedAcquisitionCostINR",
                       "MonthlySearchDemand ÷ ExistingCompetitors",
                       "TotalChargesINR ÷ TenureMonths (MonthlyChargesINR at tenure 0)",
                       "Churned customers ÷ all customers",
                       "Registered sessions ÷ all sessions",
                       "Revenue ÷ converting visitors"],
        "Dataset": ["regional_market"] * 3 + ["customer_churn", "customer_churn",
                                              "web_traffic", "checkout_ab_test"]}),
        hide_index=True, width='stretch')

    st.markdown("### Assumptions and exclusions")
    st.markdown("""
- **No cross-dataset joins.** The four files share no key, so nothing is merged. Headline KPIs
  name their source dataset instead of pretending to be one business total.
- **Churn duplicates removed** (5 exact duplicate rows) — they would otherwise double-count customers.
- **`TotalChargesINR` "unknown" values** were imputed as `MonthlyChargesINR × TenureMonths` rather
  than dropped, because dropping would remove customers who churned early and bias the churn rate.
- **Missing `Region`** was labelled `Unknown` and kept for the same reason.
- **Six extreme `MonthlyChargesINR` values** were winsorised at the 99th percentile (₹5,193).
  The raw maximum of ₹13,859 is roughly 19× the median and would dominate any average.
- **Nothing is excluded** from the traffic, market or experiment files — all 900, 400 and 1,200
  records are used.
- **Synthetic data.** No figure here represents real Workora performance.
""")

st.sidebar.markdown("---")
st.sidebar.caption("Synthetic learning data · built with Streamlit + Plotly")
