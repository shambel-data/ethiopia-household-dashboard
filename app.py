"""
ESS Household Socioeconomic & Consumption Dashboard
Data: Ethiopia Socio-Economic Panel Survey (ESPS), Wave 5 (2021–2022)

Run:
    pip install -r requirements.txt
    streamlit run app.py

Expected data file in the same folder:
    ess_dashboard_data.csv

Required columns:
    saq01, saq14, pw_w5, hh_size, food_cons_ann,
    nonfood_cons_ann, educ_cons_ann, fafh_cons_ann,
    utilities_cons_ann, total_cons_ann, spat_totcons_aeq,
    cons_quint

This dashboard is a student analytical project. It is not an official ESS product.
Confirm variable definitions, monetary units, and the full survey design from the
official ESPS documentation before making population-representative or inferential
claims.
"""

from pathlib import Path
import io
import warnings

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ---------------------------------------------------------------------
# PAGE CONFIGURATION & THEME
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="Ethiopia Household Insights | ESPS Wave 5",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: #f5f7fb; }
    .block-container { padding-top: 1.5rem; padding-bottom: 2.5rem; max-width: 1500px; }
    .hero {
        background: linear-gradient(115deg, #102a43 0%, #176b87 58%, #2a9d8f 100%);
        padding: 2rem 2.2rem; border-radius: 18px; color: white;
        margin-bottom: 1.2rem; box-shadow: 0 10px 28px rgba(16,42,67,.13);
    }
    .hero h1 { font-family: 'Manrope', sans-serif; font-size: 2rem; margin: 0 0 .35rem 0; color: white; }
    .hero p { color: #e6f3f5; margin: 0; font-size: 1rem; }
    .eyebrow { text-transform: uppercase; letter-spacing: .13em; font-size: .72rem; font-weight: 700; color: #b9e5e5; }
    .section-note { color: #526477; font-size: .91rem; }
    .metric-card {
        background: white; border: 1px solid #e6ebf2; border-radius: 14px;
        padding: 1rem 1.1rem; min-height: 112px;
        box-shadow: 0 3px 12px rgba(16,42,67,.045);
    }
    .metric-label { color: #617286; font-size: .78rem; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; }
    .metric-value { color: #102a43; font-family: 'Manrope', sans-serif; font-size: 1.55rem; font-weight: 800; margin-top: .35rem; }
    .metric-help { color: #7b8998; font-size: .75rem; margin-top: .15rem; }
    .insight {
        background: white; border-left: 4px solid #2a9d8f; border-radius: 9px;
        padding: .85rem 1rem; margin: .45rem 0; color: #263849;
        box-shadow: 0 2px 8px rgba(16,42,67,.035);
    }
    .small-muted { color: #718096; font-size: .8rem; }
    div[data-testid="stMetric"] { background: white; border: 1px solid #e6ebf2; padding: 14px 16px; border-radius: 13px; }
    div[data-testid="stMetricLabel"] { color: #617286; }
    div[data-testid="stMetricValue"] { color: #102a43; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------
DATA_PATH = Path(__file__).parent / "ess_dashboard_data.csv"

REQUIRED_COLUMNS = [
    "saq01", "saq14", "pw_w5", "hh_size",
    "food_cons_ann", "nonfood_cons_ann", "educ_cons_ann",
    "fafh_cons_ann", "utilities_cons_ann", "total_cons_ann",
    "spat_totcons_aeq", "cons_quint",
]

CONSUMPTION_COLUMNS = [
    "food_cons_ann", "nonfood_cons_ann", "educ_cons_ann",
    "fafh_cons_ann", "utilities_cons_ann",
]

CONSUMPTION_LABELS = {
    "food_cons_ann": "Food consumption",
    "nonfood_cons_ann": "Non-food consumption",
    "educ_cons_ann": "Education consumption",
    "fafh_cons_ann": "Food away from home",
    "utilities_cons_ann": "Utilities consumption",
    "total_cons_ann": "Total annual consumption",
    "spat_totcons_aeq": "Spatially adjusted consumption per adult equivalent",
}

COLOR_SEQUENCE = ["#176B87", "#2A9D8F", "#E9C46A", "#F4A261", "#E76F51", "#6574CD"]


# ---------------------------------------------------------------------
# DATA LOADING & VALIDATION
# ---------------------------------------------------------------------
@st.cache_data(show_spinner="Loading and validating the household dataset...")
def load_data(file_path: str):
    df = pd.read_csv(file_path, low_memory=False)
    original_rows = len(df)
    missing_required = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_required:
        raise ValueError(
            "The dataset is missing required columns: " + ", ".join(missing_required)
        )

    # Keep a copy of the source labels for transparent cleaning diagnostics.
    raw_region = df["saq01"].copy()
    raw_residence = df["saq14"].copy()

    # Convert analytical variables to numeric without silently fabricating values.
    numeric_cols = [
        "pw_w5", "hh_size", *CONSUMPTION_COLUMNS,
        "total_cons_ann", "spat_totcons_aeq", "cons_quint",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["saq01"] = df["saq01"].astype("string").str.strip().str.upper()
    df["saq14"] = df["saq14"].astype("string").str.strip().str.upper()
    df["saq01"] = df["saq01"].replace({
        "SNNP": "SNNP",
        "SNnp".upper(): "SNNP",
        "SOUTHERN NATIONS, NATIONALITIES AND PEOPLES": "SNNP",
    })
    df["saq14"] = df["saq14"].replace({
        "URBAN": "URBAN", "RURAL": "RURAL",
    })

    # Do not expose household identifiers in the dashboard or downloads.
    if "household_id" in df.columns:
        df = df.drop(columns=["household_id"])

    # Record invalid weights before excluding them from weighted analysis.
    invalid_weight_mask = df["pw_w5"].isna() | (df["pw_w5"] <= 0)
    invalid_weight_rows = int(invalid_weight_mask.sum())
    df = df.loc[~invalid_weight_mask].copy()

    # Negative values in consumption/size variables are not valid for these measures.
    negative_counts = {}
    for col in ["hh_size", *CONSUMPTION_COLUMNS, "total_cons_ann", "spat_totcons_aeq"]:
        negative_counts[col] = int((df[col] < 0).sum())

    # Do not automatically delete missing analytical values. Each calculation below
    # uses available complete observations and reports its denominator where relevant.
    diagnostics = {
        "original_rows": original_rows,
        "rows_after_valid_weight_filter": len(df),
        "invalid_weight_rows": invalid_weight_rows,
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_by_column": df.isna().sum().to_dict(),
        "negative_values": negative_counts,
        "region_labels_before_cleaning": sorted(raw_region.dropna().astype(str).unique().tolist()),
        "residence_labels_before_cleaning": sorted(raw_residence.dropna().astype(str).unique().tolist()),
        "household_id_removed": "household_id" not in df.columns,
    }
    return df, diagnostics


def weighted_mean(data: pd.DataFrame, value_col: str, weight_col: str = "pw_w5"):
    temp = data[[value_col, weight_col]].dropna()
    temp = temp.loc[temp[weight_col] > 0]
    if temp.empty or temp[weight_col].sum() == 0:
        return np.nan
    return float(np.average(temp[value_col], weights=temp[weight_col]))


def weighted_group_mean(data: pd.DataFrame, group_col: str, value_col: str):
    rows = []
    temp = data[[group_col, value_col, "pw_w5"]].dropna()
    for group, part in temp.groupby(group_col, observed=True):
        rows.append({
            group_col: group,
            "weighted_mean": weighted_mean(part, value_col),
            "unweighted_n": len(part),
        })
    return pd.DataFrame(rows)


def weighted_share(data: pd.DataFrame, category_col: str):
    temp = data[[category_col, "pw_w5"]].dropna()
    if temp.empty or temp["pw_w5"].sum() <= 0:
        return pd.DataFrame(columns=[category_col, "weighted_share"])
    out = temp.groupby(category_col, observed=True)["pw_w5"].sum().div(temp["pw_w5"].sum()).mul(100)
    return out.rename("weighted_share").reset_index()


def fmt_number(value, decimals=1):
    if pd.isna(value):
        return "Not available"
    return f"{value:,.{decimals}f}"


def metric_card(label, value, help_text=""):
    st.markdown(
        f"""
        <div class="metric-card">
          <div class="metric-label">{label}</div>
          <div class="metric-value">{value}</div>
          <div class="metric-help">{help_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def add_insight(message):
    st.markdown(f'<div class="insight">• {message}</div>', unsafe_allow_html=True)


def chart_layout(fig, height=420):
    fig.update_layout(
        height=height,
        margin=dict(l=18, r=18, t=55, b=25),
        font=dict(family="DM Sans, sans-serif", color="#334155"),
        title_font=dict(size=17, color="#102A43"),
        paper_bgcolor="white",
        plot_bgcolor="white",
        legend_title_text="",
    )
    fig.update_xaxes(showgrid=False, linecolor="#e6ebf2")
    fig.update_yaxes(gridcolor="#edf1f5", zeroline=False)
    return fig


def safe_download_csv(df):
    return df.to_csv(index=False).encode("utf-8-sig")


# ---------------------------------------------------------------------
# LOAD
# ---------------------------------------------------------------------
if not DATA_PATH.exists():
    st.error(
        f"Dataset not found: `{DATA_PATH.name}`. Place `ess_dashboard_data.csv` "
        "in the same GitHub repository folder as `app.py`."
    )
    st.stop()

try:
    data, diagnostics = load_data(str(DATA_PATH))
except Exception as exc:
    st.error(f"Unable to load the dataset: {exc}")
    st.info("Check the CSV filename, column names, and encoding.")
    st.stop()

if data.empty:
    st.error("No records remain after validating the survey weights.")
    st.stop()


# ---------------------------------------------------------------------
# HEADER
# ---------------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">ESPS WAVE 5 · 2021–2022</div>
      <h1>Ethiopia Household Insights</h1>
      <p>Interactive analysis of household socioeconomic characteristics and consumption patterns</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.caption(
    "An independent student data-analysis project using Ethiopia Socio-Economic Panel Survey data. "
    "This dashboard is not an official Ethiopian Statistical Service system."
)


# ---------------------------------------------------------------------
# SIDEBAR FILTERS
# ---------------------------------------------------------------------
st.sidebar.markdown("## Analysis filters")
st.sidebar.caption("Filters update the indicators, charts, and insights across the dashboard.")

regions = sorted(data["saq01"].dropna().astype(str).unique().tolist())
residences = sorted(data["saq14"].dropna().astype(str).unique().tolist())
quintiles = sorted(data["cons_quint"].dropna().unique().tolist())

selected_regions = st.sidebar.multiselect("Region", regions, default=regions)
selected_residences = st.sidebar.multiselect("Residence", residences, default=residences)
selected_quintiles = st.sidebar.multiselect("Consumption quintile", quintiles, default=quintiles)

filtered = data[
    data["saq01"].astype(str).isin(selected_regions)
    & data["saq14"].astype(str).isin(selected_residences)
    & data["cons_quint"].isin(selected_quintiles)
].copy()

st.sidebar.divider()
st.sidebar.markdown("### Dataset information")
st.sidebar.write(f"Valid records: **{len(data):,}**")
st.sidebar.write(f"Filtered records: **{len(filtered):,}**")
st.sidebar.write("Weight variable: `pw_w5`")
st.sidebar.caption("Weighted descriptive statistics are shown where applicable.")

if filtered.empty:
    st.warning("No records match the selected filters. Change one or more filters.")
    st.stop()


# ---------------------------------------------------------------------
# TOP-LEVEL METRICS
# ---------------------------------------------------------------------
st.markdown("### Selected-sample indicators")
k1, k2, k3, k4 = st.columns(4)
with k1:
    metric_card("Households in filtered sample", f"{len(filtered):,}", "Unweighted record count")
with k2:
    metric_card("Average household size", fmt_number(weighted_mean(filtered, "hh_size"), 2), "Survey-weighted mean")
with k3:
    metric_card("Annual total consumption", fmt_number(weighted_mean(filtered, "total_cons_ann"), 1), "Survey-weighted mean; source units")
with k4:
    metric_card("Consumption per adult equivalent", fmt_number(weighted_mean(filtered, "spat_totcons_aeq"), 1), "Spatially adjusted; source units")

st.caption(
    "The consumption measures are displayed in the units stored in the source dataset. "
    "Do not label them as Ethiopian birr (ETB) until the official ESPS codebook confirms the units."
)


# ---------------------------------------------------------------------
# TABS
# ---------------------------------------------------------------------
tabs = st.tabs([
    "Overview",
    "Regional Analysis",
    "Consumption Analysis",
    "Household Profile",
    "Data Quality",
    "Data Explorer",
    "Methodology",
])


# ---------------------------------------------------------------------
# TAB 1: OVERVIEW
# ---------------------------------------------------------------------
with tabs[0]:
    st.markdown("### Household and welfare overview")
    st.markdown(
        '<p class="section-note">A descriptive snapshot of the selected households using survey-weighted summaries.</p>',
        unsafe_allow_html=True,
    )

    left, right = st.columns(2)
    with left:
        region_share = weighted_share(filtered, "saq01").sort_values("weighted_share", ascending=True)
        fig = px.bar(
            region_share, x="weighted_share", y="saq01", orientation="h",
            title="Weighted distribution of the sample by region",
            labels={"weighted_share": "Weighted share (%)", "saq01": "Region"},
            color="weighted_share", color_continuous_scale=["#b9e5e5", "#176b87"],
        )
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(chart_layout(fig, 430), use_container_width=True)

    with right:
        residence_share = weighted_share(filtered, "saq14")
        fig = px.pie(
            residence_share, names="saq14", values="weighted_share",
            title="Weighted urban–rural distribution",
            hole=.58, color_discrete_sequence=["#176B87", "#2A9D8F"],
        )
        fig.update_traces(textposition="inside", textinfo="label+percent")
        st.plotly_chart(chart_layout(fig, 430), use_container_width=True)

    quintile_share = weighted_share(filtered, "cons_quint")
    if not quintile_share.empty:
        quintile_share["Quintile"] = quintile_share["cons_quint"].map(
            lambda x: f"Q{int(x)}" if pd.notna(x) else str(x)
        )
        fig = px.bar(
            quintile_share, x="Quintile", y="weighted_share",
            title="Weighted distribution across consumption quintiles",
            labels={"weighted_share": "Weighted share (%)"},
            color="weighted_share", color_continuous_scale=["#b9e5e5", "#176b87"],
        )
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(chart_layout(fig, 350), use_container_width=True)

    st.markdown("### What the selected data suggest")
    if "URBAN" in filtered["saq14"].values and "RURAL" in filtered["saq14"].values:
        ur = weighted_mean(filtered.loc[filtered["saq14"] == "URBAN"], "total_cons_ann")
        ru = weighted_mean(filtered.loc[filtered["saq14"] == "RURAL"], "total_cons_ann")
        if pd.notna(ur) and pd.notna(ru):
            if ur > ru:
                add_insight(
                    f"The weighted mean annual total consumption is higher among urban households "
                    f"({fmt_number(ur)}) than rural households ({fmt_number(ru)}) in the selected data."
                )
            elif ru > ur:
                add_insight(
                    f"The weighted mean annual total consumption is higher among rural households "
                    f"({fmt_number(ru)}) than urban households ({fmt_number(ur)}) in the selected data."
                )
            else:
                add_insight("Urban and rural households have the same weighted mean annual total consumption in the selected data.")
    top_region = weighted_group_mean(filtered, "saq01", "total_cons_ann")
    if not top_region.empty:
        top_region = top_region.dropna(subset=["weighted_mean"]).sort_values("weighted_mean", ascending=False)
        if len(top_region):
            add_insight(
                f"{top_region.iloc[0]['saq01']} has the highest weighted mean annual total consumption "
                f"among the regions currently selected ({fmt_number(top_region.iloc[0]['weighted_mean'])})."
            )
    add_insight(
        "These are descriptive associations in the selected survey data. They do not establish that "
        "region or residence causes differences in household consumption."
    )


# ---------------------------------------------------------------------
# TAB 2: REGIONAL ANALYSIS
# ---------------------------------------------------------------------
with tabs[1]:
    st.markdown("### Regional consumption comparison")
    regional = weighted_group_mean(filtered, "saq01", "total_cons_ann")
    if not regional.empty:
        regional = regional.sort_values("weighted_mean", ascending=False)
        fig = px.bar(
            regional, x="saq01", y="weighted_mean",
            title="Weighted mean annual total consumption by region",
            labels={"saq01": "Region", "weighted_mean": "Weighted mean (source units)"},
            color="weighted_mean", color_continuous_scale=["#b9e5e5", "#176b87"],
            hover_data={"unweighted_n": True, "weighted_mean": ":,.2f"},
        )
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(chart_layout(fig, 460), use_container_width=True)

        st.markdown("#### Regional summary table")
        display_regional = regional.rename(columns={
            "saq01": "Region",
            "weighted_mean": "Weighted mean annual total consumption",
            "unweighted_n": "Unweighted household records",
        })
        st.dataframe(
            display_regional.style.format({
                "Weighted mean annual total consumption": "{:,.2f}",
                "Unweighted household records": "{:,.0f}",
            }),
            use_container_width=True, hide_index=True,
        )

    urban_rural = weighted_group_mean(filtered, "saq14", "total_cons_ann")
    if not urban_rural.empty:
        fig = px.bar(
            urban_rural, x="saq14", y="weighted_mean",
            title="Weighted mean annual total consumption by residence",
            labels={"saq14": "Residence", "weighted_mean": "Weighted mean (source units)"},
            color="saq14", color_discrete_sequence=["#176B87", "#2A9D8F"],
        )
        st.plotly_chart(chart_layout(fig, 360), use_container_width=True)


# ---------------------------------------------------------------------
# TAB 3: CONSUMPTION ANALYSIS
# ---------------------------------------------------------------------
with tabs[2]:
    st.markdown("### Household consumption structure")
    component_rows = []
    for col in CONSUMPTION_COLUMNS:
        component_rows.append({
            "Consumption component": CONSUMPTION_LABELS[col],
            "Weighted mean": weighted_mean(filtered, col),
        })
    components = pd.DataFrame(component_rows).dropna()

    if not components.empty:
        fig = px.bar(
            components.sort_values("Weighted mean", ascending=True),
            x="Weighted mean", y="Consumption component", orientation="h",
            title="Weighted mean annual consumption by component",
            labels={"Weighted mean": "Weighted mean (source units)"},
            color="Weighted mean", color_continuous_scale=["#b9e5e5", "#176b87"],
        )
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(chart_layout(fig, 430), use_container_width=True)

    st.markdown("#### Consumption by household size")
    size_data = filtered.loc[filtered["hh_size"].notna() & (filtered["hh_size"] > 0)].copy()
    size_data["Household size"] = size_data["hh_size"].round().astype(int).astype(str)
    size_summary = weighted_group_mean(size_data, "Household size", "total_cons_ann")
    if not size_summary.empty:
        size_summary["Household size"] = pd.to_numeric(size_summary["Household size"], errors="coerce")
        size_summary = size_summary.sort_values("Household size")
        fig = px.line(
            size_summary, x="Household size", y="weighted_mean", markers=True,
            title="Weighted mean annual total consumption by household size",
            labels={"weighted_mean": "Weighted mean (source units)"},
        )
        st.plotly_chart(chart_layout(fig, 390), use_container_width=True)

    st.markdown("#### Key consumption indicators")
    c1, c2 = st.columns(2)
    with c1:
        st.metric("Weighted mean food consumption", fmt_number(weighted_mean(filtered, "food_cons_ann")))
    with c2:
        st.metric("Weighted mean non-food consumption", fmt_number(weighted_mean(filtered, "nonfood_cons_ann")))
    st.caption(
        "The component chart uses the separate consumption component variables. "
        "It is not a percentage composition chart; each bar is a weighted mean."
    )


# ---------------------------------------------------------------------
# TAB 4: HOUSEHOLD PROFILE
# ---------------------------------------------------------------------
with tabs[3]:
    st.markdown("### Household characteristics")
    a, b = st.columns(2)
    with a:
        hist_data = filtered.loc[filtered["hh_size"].notna() & (filtered["hh_size"] > 0)]
        fig = px.histogram(
            hist_data, x="hh_size", nbins=17,
            title="Observed distribution of household size",
            labels={"hh_size": "Number of household members", "count": "Household records"},
            color_discrete_sequence=["#176B87"],
        )
        st.plotly_chart(chart_layout(fig, 390), use_container_width=True)
        st.caption("Histogram displays unweighted record counts.")
    with b:
        qsize = weighted_group_mean(filtered, "cons_quint", "hh_size")
        if not qsize.empty:
            qsize["Quintile"] = qsize["cons_quint"].map(lambda x: f"Q{int(x)}")
            fig = px.bar(
                qsize, x="Quintile", y="weighted_mean",
                title="Weighted mean household size by consumption quintile",
                labels={"weighted_mean": "Weighted mean household size"},
                color="weighted_mean", color_continuous_scale=["#b9e5e5", "#176b87"],
            )
            fig.update_coloraxes(showscale=False)
            st.plotly_chart(chart_layout(fig, 390), use_container_width=True)

    st.markdown("#### Household size summary")
    size_summary = pd.DataFrame({
        "Measure": ["Unweighted mean", "Median", "Minimum", "Maximum", "Survey-weighted mean"],
        "Value": [
            filtered["hh_size"].mean(),
            filtered["hh_size"].median(),
            filtered["hh_size"].min(),
            filtered["hh_size"].max(),
            weighted_mean(filtered, "hh_size"),
        ],
    })
    st.dataframe(size_summary.style.format({"Value": "{:,.2f}"}), use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------
# TAB 5: DATA QUALITY
# ---------------------------------------------------------------------
with tabs[4]:
    st.markdown("### Data quality and validation")
    st.markdown(
        '<p class="section-note">Checks performed by the dashboard at load time. These checks do not replace the official survey documentation.</p>',
        unsafe_allow_html=True,
    )
    q1, q2, q3, q4 = st.columns(4)
    with q1:
        st.metric("Rows in input file", f"{diagnostics['original_rows']:,}")
    with q2:
        st.metric("Rows with valid positive weights", f"{diagnostics['rows_after_valid_weight_filter']:,}")
    with q3:
        st.metric("Invalid/missing weights excluded", f"{diagnostics['invalid_weight_rows']:,}")
    with q4:
        st.metric("Duplicate complete rows", f"{diagnostics['duplicate_rows']:,}")

    missing_df = pd.DataFrame({
        "Variable": list(diagnostics["missing_by_column"].keys()),
        "Missing values": list(diagnostics["missing_by_column"].values()),
    }).sort_values("Missing values", ascending=False)
    missing_df["Missing (%)"] = missing_df["Missing values"] / max(len(data), 1) * 100

    left, right = st.columns(2)
    with left:
        st.markdown("#### Missing values by variable")
        fig = px.bar(
            missing_df, x="Missing values", y="Variable", orientation="h",
            title="Missing-value count",
            color="Missing values", color_continuous_scale=["#b9e5e5", "#e76f51"],
        )
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(chart_layout(fig, 450), use_container_width=True)
    with right:
        st.markdown("#### Missingness table")
        st.dataframe(missing_df, use_container_width=True, hide_index=True)

    negative_df = pd.DataFrame(
        [{"Variable": k, "Negative values": v} for k, v in diagnostics["negative_values"].items()]
    )
    st.markdown("#### Negative-value checks")
    st.dataframe(negative_df, use_container_width=True, hide_index=True)

    weight_summary = data["pw_w5"].describe().to_frame("Survey weight")
    st.markdown("#### Survey-weight summary")
    st.dataframe(weight_summary.style.format("{:,.3f}"), use_container_width=True)

    st.markdown("#### Validation notes")
    if diagnostics["invalid_weight_rows"] == 0:
        add_insight("All retained records have positive, non-missing values in `pw_w5`.")
    else:
        add_insight(
            f"{diagnostics['invalid_weight_rows']:,} records with missing or non-positive weights "
            "were excluded from weighted analysis."
        )
    if sum(diagnostics["negative_values"].values()) == 0:
        add_insight("No negative values were found in the selected household-size and consumption measures.")
    else:
        add_insight("Negative values were detected in one or more analytical variables; inspect the source records.")
    add_insight(
        "A duplicate-row check is not the same as a household-ID uniqueness check. "
        "If a household identifier is retained in a private working copy, verify that it is unique "
        "for this one-record-per-household analytical file."
    )
    add_insight(
        "The dashboard does not calculate standard errors, confidence intervals, or significance tests "
        "because the complete survey design (including strata and primary sampling units) has not been "
        "verified and implemented here."
    )


# ---------------------------------------------------------------------
# TAB 6: DATA EXPLORER
# ---------------------------------------------------------------------
with tabs[5]:
    st.markdown("### Aggregated data explorer")
    st.info(
        "For privacy and responsible data handling, this tab provides grouped summaries rather than "
        "downloadable household-level microdata."
    )
    group_options = {
        "Region": "saq01",
        "Residence": "saq14",
        "Consumption quintile": "cons_quint",
    }
    group_label = st.selectbox("Group results by", list(group_options.keys()))
    group_col = group_options[group_label]
    value_options = {
        "Annual total consumption": "total_cons_ann",
        "Food consumption": "food_cons_ann",
        "Non-food consumption": "nonfood_cons_ann",
        "Education consumption": "educ_cons_ann",
        "Food away from home": "fafh_cons_ann",
        "Utilities consumption": "utilities_cons_ann",
        "Household size": "hh_size",
        "Consumption per adult equivalent": "spat_totcons_aeq",
    }
    value_label = st.selectbox("Measure", list(value_options.keys()))
    value_col = value_options[value_label]

    summary = weighted_group_mean(filtered, group_col, value_col)
    if not summary.empty:
        summary = summary.rename(columns={
            group_col: group_label,
            "weighted_mean": f"Weighted mean — {value_label}",
            "unweighted_n": "Unweighted household records",
        })
        st.dataframe(
            summary.style.format({
                f"Weighted mean — {value_label}": "{:,.2f}",
                "Unweighted household records": "{:,.0f}",
            }),
            use_container_width=True, hide_index=True,
        )
        st.download_button(
            "Download grouped summary (CSV)",
            data=safe_download_csv(summary),
            file_name="esps_grouped_summary.csv",
            mime="text/csv",
        )

    report_rows = []
    for label, col in value_options.items():
        report_rows.append({
            "Indicator": label,
            "Weighted mean": weighted_mean(filtered, col),
            "Unweighted non-missing records": int(filtered[col].notna().sum()),
        })
    report = pd.DataFrame(report_rows)
    st.markdown("#### Selected-sample indicator report")
    st.dataframe(report.style.format({"Weighted mean": "{:,.2f}"}), use_container_width=True, hide_index=True)
    st.download_button(
        "Download selected-sample indicator report (CSV)",
        data=safe_download_csv(report),
        file_name="esps_selected_sample_indicators.csv",
        mime="text/csv",
    )


# ---------------------------------------------------------------------
# TAB 7: METHODOLOGY
# ---------------------------------------------------------------------
with tabs[6]:
    st.markdown("### Data source and analytical methodology")
    st.markdown(
        r"""
        **Data source:** Ethiopia Socio-Economic Panel Survey (ESPS), Wave 5 (2021–2022).

        **Unit of analysis:** Household. The analytical file is expected to contain one record
        per household for the selected household consumption indicators.

        **Main analytical variables:**
        - Household size (`hh_size`)
        - Annual food, non-food, education, food-away-from-home, and utilities consumption
        - Annual total consumption (`total_cons_ann`)
        - Spatially adjusted consumption per adult equivalent (`spat_totcons_aeq`)
        - Region (`saq01`) and residence (`saq14`)
        - Consumption quintile (`cons_quint`)
        - Household survey weight (`pw_w5`)

        **Descriptive weighting:** Weighted means are calculated as:

        \[
        \\bar{x}_w = \\frac{\\sum_i w_i x_i}{\\sum_i w_i}
        \]

        where \(x_i\) is the household measure and \(w_i\) is the survey weight.

        **Data preparation:** Numeric conversion, standardization of region/residence labels,
        exclusion of records with missing or non-positive weights from weighted summaries,
        and removal of household identifiers from the public dashboard view.

        **Interpretation:** Results are descriptive comparisons. They do not establish causal
        relationships. Weighted point estimates alone do not provide standard errors or
        confidence intervals.
        """
    )

    st.warning(
        "Before describing results as nationally representative, verify from the official ESPS "
        "Wave 5 documentation that `pw_w5` is the appropriate household weight for each analysis "
        "and identify the correct strata and primary sampling unit variables. Do not report "
        "confidence intervals or statistical significance until the complex survey design is handled."
    )
    st.warning(
        "The dashboard deliberately labels consumption values as 'source units'. Confirm the "
        "currency, reference period, and variable construction from the official codebook before "
        "labeling values as ETB or birr."
    )

    st.markdown("#### Technology")
    st.write("Python · Pandas · NumPy · Plotly · Streamlit")

    st.markdown("#### Project scope")
    st.write(
        "This is an independent academic dashboard developed by a Data Science student after "
        "exposure to official statistical work. It is not an ESS-owned dashboard and should not "
        "be presented as a system developed or used by ESS."
    )


# ---------------------------------------------------------------------
# FOOTER
# ---------------------------------------------------------------------
st.divider()
st.markdown(
    """
    <div style="text-align:center; color:#718096; font-size:.82rem; padding:.5rem 0 1rem 0;">
      Ethiopia Household Insights · ESPS Wave 5 (2021–2022)<br>
      Independent academic project · Descriptive analysis · Not an official ESS product
    </div>
    """,
    unsafe_allow_html=True,
)
