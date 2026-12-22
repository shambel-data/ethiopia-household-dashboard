
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Ethiopia Household Socioeconomic Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================================
# 2. PROFESSIONAL STYLING
# =========================================================

st.markdown("""
<style>
    .main {
        background-color: #f7f9fc;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }

    .dashboard-header {
        padding: 1.5rem 1.8rem;
        border-radius: 12px;
        background: linear-gradient(110deg, #102a43, #176b87);
        color: white;
        margin-bottom: 1.2rem;
    }

    .dashboard-header h1 {
        color: white;
        font-size: 2rem;
        margin-bottom: 0.3rem;
    }

    .dashboard-header p {
        color: #e5f1f5;
        margin-bottom: 0;
        font-size: 1rem;
    }

    div[data-testid="stMetric"] {
        background-color: white;
        border: 1px solid #e4eaf0;
        padding: 15px;
        border-radius: 10px;
    }

    .section-note {
        color: #526477;
        font-size: 0.9rem;
    }

    .insight {
        background-color: #edf4f8;
        padding: 14px 18px;
        border-radius: 8px;
        border-left: 4px solid #176b87;
        margin: 10px 0;
    }

    footer {
        visibility: hidden;
    }
</style>
""", unsafe_allow_html=True)

# =========================================================
# 3. LOAD AND VALIDATE DATA
# =========================================================

@st.cache_data
def load_data():

    data = pd.read_csv("ess_dashboard_data.csv")

    required_columns = [
        "saq01",
        "saq14",
        "pw_w5",
        "hh_size",
        "food_cons_ann",
        "nonfood_cons_ann",
        "educ_cons_ann",
        "fafh_cons_ann",
        "utilities_cons_ann",
        "total_cons_ann",
        "spat_totcons_aeq",
        "cons_quint"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Standardize region labels
    data["saq01"] = (
        data["saq01"]
        .astype(str)
        .str.strip()
        .replace({
            "Snnp": "SNNP",
            "Snnp ": "SNNP"
        })
        .str.upper()
    )

    # Standardize residence labels
    data["saq14"] = (
        data["saq14"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    numeric_columns = [
        "pw_w5",
        "hh_size",
        "food_cons_ann",
        "nonfood_cons_ann",
        "educ_cons_ann",
        "fafh_cons_ann",
        "utilities_cons_ann",
        "total_cons_ann",
        "spat_totcons_aeq",
        "cons_quint"
    ]

    for col in numeric_columns:
        data[col] = pd.to_numeric(
            data[col],
            errors="coerce"
        )

    # Exclude invalid survey weights
    data = data[
        data["pw_w5"].notna()
        & (data["pw_w5"] > 0)
    ].copy()

    # Remove individual household identifiers from the
    # dashboard's in-memory display dataset.
    data = data.drop(
        columns=["household_id"],
        errors="ignore"
    )

    return data


try:
    df = load_data()
except Exception as error:
    st.error(f"Unable to load the dataset: {error}")
    st.stop()

# =========================================================
# 4. WEIGHTED STATISTICAL FUNCTIONS
# =========================================================

def weighted_average(data, variable, weight="pw_w5"):

    valid = data[
        [variable, weight]
    ].dropna()

    valid = valid[valid[weight] > 0]

    if valid.empty:
        return 0

    return (
        (valid[variable] * valid[weight]).sum()
        / valid[weight].sum()
    )


def weighted_percentage(data, condition):

    valid = data[
        data["pw_w5"].notna()
        & (data["pw_w5"] > 0)
    ]

    if valid.empty:
        return 0

    numerator = valid.loc[
        condition.loc[valid.index],
        "pw_w5"
    ].sum()

    denominator = valid["pw_w5"].sum()

    if denominator == 0:
        return 0

    return numerator / denominator * 100


def weighted_group(data, group_column, value_column):

    result = []

    for group, subset in data.groupby(
        group_column,
        dropna=True
    ):

        result.append({
            group_column: group,
            "Weighted Average": weighted_average(
                subset,
                value_column
            )
        })

    return pd.DataFrame(result)


def weighted_share(data, group_column):

    valid = data.dropna(
        subset=[group_column, "pw_w5"]
    )

    result = (
        valid.groupby(group_column)["pw_w5"]
        .sum()
        .reset_index()
    )

    total_weight = result["pw_w5"].sum()

    if total_weight > 0:
        result["Weighted Share (%)"] = (
            result["pw_w5"] / total_weight * 100
        )
    else:
        result["Weighted Share (%)"] = 0

    return result


def format_number(value):
    return f"{value:,.2f}"


# =========================================================
# 5. DASHBOARD HEADER
# =========================================================

st.markdown("""
<div class="dashboard-header">
    <h1>🇪🇹 Ethiopia Household Socioeconomic Dashboard</h1>
    <p>
        Interactive analysis of household consumption,
        living conditions and socioeconomic patterns
        using Ethiopia Socio-Economic Panel Survey data.
    </p>
</div>
""", unsafe_allow_html=True)

st.caption(
    "Independent student Data Science project inspired by "
    "the Ethiopian Statistical Service internship experience."
)

# =========================================================
# 6. SIDEBAR FILTERS
# =========================================================

st.sidebar.title("Dashboard Controls")

st.sidebar.markdown(
    "Select the population groups you want to analyze."
)

regions = sorted(
    df["saq01"].dropna().unique().tolist()
)

residences = sorted(
    df["saq14"].dropna().unique().tolist()
)

quintiles = sorted(
    df["cons_quint"].dropna().unique().tolist()
)

selected_regions = st.sidebar.multiselect(
    "Select regions",
    regions,
    default=regions
)

selected_residences = st.sidebar.multiselect(
    "Select residence type",
    residences,
    default=residences
)

selected_quintiles = st.sidebar.multiselect(
    "Select consumption quintiles",
    quintiles,
    default=quintiles
)

filtered_df = df[
    df["saq01"].isin(selected_regions)
    & df["saq14"].isin(selected_residences)
    & df["cons_quint"].isin(selected_quintiles)
].copy()

st.sidebar.divider()

st.sidebar.markdown("**Data information**")
st.sidebar.write(f"Records available: {len(df):,}")
st.sidebar.write(f"Filtered records: {len(filtered_df):,}")

if filtered_df.empty:
    st.warning(
        "No records match the selected filters. "
        "Please change your selections."
    )
    st.stop()

# =========================================================
# 7. KEY PERFORMANCE INDICATORS
# =========================================================

st.subheader("National and Selected-Sample Indicators")

kpi1, kpi2, kpi3, kpi4 = st.columns(4)

weighted_households = filtered_df["pw_w5"].sum()

average_household_size = weighted_average(
    filtered_df,
    "hh_size"
)

average_consumption = weighted_average(
    filtered_df,
    "total_cons_ann"
)

consumption_per_adult = weighted_average(
    filtered_df,
    "spat_totcons_aeq"
)

with kpi1:
    st.metric(
        "Sample Households",
        f"{len(filtered_df):,}"
    )

with kpi2:
    st.metric(
        "Average Household Size",
        format_number(average_household_size)
    )

with kpi3:
    st.metric(
        "Annual Total Consumption",
        format_number(average_consumption)
    )

with kpi4:
    st.metric(
        "Consumption per Adult Equivalent",
        format_number(consumption_per_adult)
    )

st.caption(
    "Consumption indicators are weighted averages based on pw_w5. "
    "Values are shown in the dataset's original units; "
    "the currency and measurement definitions should be "
    "confirmed from the survey documentation."
)

st.divider()

# =========================================================
# 8. NAVIGATION TABS
# =========================================================

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Overview",
    "Regional Analysis",
    "Consumption Analysis",
    "Household Profile",
    "Data Explorer",
    "Methodology"
])

# =========================================================
# TAB 1: OVERVIEW
# =========================================================

with tab1:

    st.subheader("Socioeconomic Overview")

    st.write(
        "This section provides an overview of household "
        "consumption and the distribution of the selected sample."
    )

    col1, col2 = st.columns(2)

    with col1:

        region_share = weighted_share(
            filtered_df,
            "saq01"
        )

        fig = px.bar(
            region_share.sort_values(
                "Weighted Share (%)",
                ascending=False
            ),
            x="saq01",
            y="Weighted Share (%)",
            title="Weighted Sample Share by Region",
            labels={
                "saq01": "Region",
                "Weighted Share (%)": "Weighted share (%)"
            },
            text_auto=".1f"
        )

        fig.update_layout(
            xaxis_title="Region",
            yaxis_title="Weighted share (%)"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        residence_share = weighted_share(
            filtered_df,
            "saq14"
        )

        fig = px.pie(
            residence_share,
            names="saq14",
            values="Weighted Share (%)",
            title="Weighted Urban–Rural Distribution",
            hole=0.45
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.subheader("Consumption Quintile Distribution")

    quintile_data = weighted_share(
        filtered_df,
        "cons_quint"
    )

    fig = px.bar(
        quintile_data,
        x="cons_quint",
        y="Weighted Share (%)",
        title="Weighted Household Share by Consumption Quintile",
        labels={
            "cons_quint": "Consumption Quintile",
            "Weighted Share (%)": "Weighted share (%)"
        },
        text_auto=".1f"
    )

    fig.update_layout(
        xaxis_title="Consumption Quintile",
        yaxis_title="Weighted share (%)"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.markdown("""
    <div class="insight">
        <b>Interpretation:</b> Consumption quintiles divide
        households into five groups. Their weighted shares
        describe the distribution under the selected survey
        weighting approach.
    </div>
    """, unsafe_allow_html=True)


# =========================================================
# TAB 2: REGIONAL ANALYSIS
# =========================================================

with tab2:

    st.subheader("Regional Socioeconomic Comparison")

    regional_consumption = weighted_group(
        filtered_df,
        "saq01",
        "total_cons_ann"
    )

    regional_consumption = regional_consumption.sort_values(
        "Weighted Average",
        ascending=False
    )

    fig = px.bar(
        regional_consumption,
        x="saq01",
        y="Weighted Average",
        title="Weighted Annual Total Consumption by Region",
        labels={
            "saq01": "Region",
            "Weighted Average": "Weighted average consumption"
        },
        text_auto=".2s"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Urban–Rural Comparison")

    residence_consumption = weighted_group(
        filtered_df,
        "saq14",
        "total_cons_ann"
    )

    fig = px.bar(
        residence_consumption,
        x="saq14",
        y="Weighted Average",
        title="Annual Total Consumption by Residence",
        labels={
            "saq14": "Residence",
            "Weighted Average": "Weighted average consumption"
        },
        text_auto=".2s"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Regional Results Table")

    st.dataframe(
        regional_consumption.rename(
            columns={
                "saq01": "Region"
            }
        ),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "These are descriptive weighted comparisons. "
        "They do not establish that location causes differences "
        "in household consumption."
    )


# =========================================================
# TAB 3: CONSUMPTION ANALYSIS
# =========================================================

with tab3:

    st.subheader("Household Consumption Patterns")

    components = {
        "Food": "food_cons_ann",
        "Non-food": "nonfood_cons_ann",
        "Education": "educ_cons_ann",
        "Food Away From Home": "fafh_cons_ann",
        "Utilities": "utilities_cons_ann"
    }

    component_results = []

    for label, column in components.items():

        component_results.append({
            "Consumption Component": label,
            "Weighted Average": weighted_average(
                filtered_df,
                column
            )
        })

    component_df = pd.DataFrame(component_results)

    fig = px.bar(
        component_df.sort_values(
            "Weighted Average",
            ascending=False
        ),
        x="Consumption Component",
        y="Weighted Average",
        title="Weighted Average Annual Consumption Components",
        text_auto=".2s"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Household Size and Consumption")

    size_consumption = weighted_group(
        filtered_df,
        "hh_size",
        "total_cons_ann"
    )

    size_consumption = size_consumption.sort_values(
        "hh_size"
    )

    fig = px.line(
        size_consumption,
        x="hh_size",
        y="Weighted Average",
        markers=True,
        title="Average Consumption Across Household Sizes",
        labels={
            "hh_size": "Household size",
            "Weighted Average": "Weighted average annual consumption"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Consumption Summary")

    st.dataframe(
        component_df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "The component values are descriptive weighted averages. "
        "The total consumption measure should be interpreted "
        "according to the survey's official definitions."
    )


# =========================================================
# TAB 4: HOUSEHOLD PROFILE
# =========================================================

with tab4:

    st.subheader("Household Characteristics")

    col1, col2 = st.columns(2)

    with col1:

        fig = px.histogram(
            filtered_df,
            x="hh_size",
            nbins=17,
            title="Distribution of Household Size",
            labels={
                "hh_size": "Number of household members"
            }
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        quintile_profile = weighted_group(
            filtered_df,
            "cons_quint",
            "hh_size"
        )

        fig = px.bar(
            quintile_profile,
            x="cons_quint",
            y="Weighted Average",
            title="Average Household Size by Consumption Quintile",
            labels={
                "cons_quint": "Consumption quintile",
                "Weighted Average": "Weighted average household size"
            },
            text_auto=".2f"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.subheader("Household Profile Summary")

    profile = pd.DataFrame({
        "Indicator": [
            "Average household size",
            "Average annual food consumption",
            "Average annual non-food consumption",
            "Average annual education consumption",
            "Average annual total consumption"
        ],
        "Weighted Average": [
            weighted_average(filtered_df, "hh_size"),
            weighted_average(filtered_df, "food_cons_ann"),
            weighted_average(filtered_df, "nonfood_cons_ann"),
            weighted_average(filtered_df, "educ_cons_ann"),
            weighted_average(filtered_df, "total_cons_ann")
        ]
    })

    st.dataframe(
        profile,
        use_container_width=True,
        hide_index=True
    )


# =========================================================
# TAB 5: SAFE AGGREGATE DATA EXPLORER
# =========================================================

with tab5:

    st.subheader("Aggregate Data Explorer")

    st.write(
        "Explore summarized indicators without displaying "
        "individual household records or household identifiers."
    )

    summary_type = st.selectbox(
        "Choose an aggregate analysis",
        [
            "Consumption by region",
            "Consumption by residence",
            "Consumption by quintile"
        ]
    )

    if summary_type == "Consumption by region":

        result = weighted_group(
            filtered_df,
            "saq01",
            "total_cons_ann"
        )

        result = result.rename(
            columns={
                "saq01": "Region"
            }
        )

    elif summary_type == "Consumption by residence":

        result = weighted_group(
            filtered_df,
            "saq14",
            "total_cons_ann"
        )

        result = result.rename(
            columns={
                "saq14": "Residence"
            }
        )

    else:

        result = weighted_group(
            filtered_df,
            "cons_quint",
            "total_cons_ann"
        )

        result = result.rename(
            columns={
                "cons_quint": "Consumption Quintile"
            }
        )

    st.dataframe(
        result,
        use_container_width=True,
        hide_index=True
    )

    csv_data = result.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Aggregate Results (CSV)",
        data=csv_data,
        file_name="ethiopia_household_aggregate_results.csv",
        mime="text/csv"
    )

    st.info(
        "Only grouped summary results are available for download. "
        "Individual household records are not exposed."
    )


# =========================================================
# TAB 6: METHODOLOGY AND LIMITATIONS
# =========================================================

with tab6:

    st.subheader("Research Methodology")

    st.markdown("""
    ### 1. Data Source

    The analysis uses the Ethiopia Socio-Economic Panel Survey
    (ESPS) Wave 5, 2021–2022, household consumption aggregate data.

    ### 2. Data Preparation

    - Loaded the household consumption aggregate dataset.
    - Checked required variables and data types.
    - Standardized region and residence labels.
    - Excluded records with missing or non-positive survey weights.
    - Removed household identifiers from the dashboard display.

    ### 3. Statistical Analysis

    The dashboard uses descriptive statistics, including:

    - Weighted averages.
    - Weighted group comparisons.
    - Weighted category shares.
    - Regional comparisons.
    - Urban–rural comparisons.
    - Household consumption component analysis.

    ### 4. Survey Weighting

    The variable `pw_w5` is used to calculate weighted averages:

    \[
    \\bar{x}_w =
    \\frac{\\sum_i w_i x_i}{\\sum_i w_i}
    \]

    Where:

    - \(x_i\) = observed household indicator.
    - \(w_i\) = household survey weight.
    - \(\\bar{x}_w\) = weighted average.

    The final survey documentation must be consulted to confirm
    the correct weight, survey design, strata, and cluster
    specifications before making population-level or
    inferential claims.

    ### 5. Limitations

    - The dashboard presents descriptive analysis.
    - It does not establish causal relationships.
    - Standard errors and confidence intervals are not currently
      estimated using the full complex survey design.
    - Currency and measurement units must be verified against
      the official codebook.
    - Results depend on the selected filters and available data.
    """)

    st.subheader("Project Scope")

    st.success(
        "This is an independent academic Data Science project "
        "developed using public-use survey data. It is not an "
        "official ESS dashboard or a system developed on behalf "
        "of the Ethiopian Statistical Service."
    )

    st.subheader("Technology Stack")

    tech1, tech2, tech3 = st.columns(3)

    with tech1:
        st.markdown("**Python**")
        st.caption("Data processing and analysis")

    with tech2:
        st.markdown("**Pandas**")
        st.caption("Data manipulation")

    with tech3:
        st.markdown("**Streamlit + Plotly**")
        st.caption("Interactive dashboard and visualization")


# =========================================================
# 9. FOOTER
# =========================================================

st.divider()

st.markdown("""
<div style="text-align:center; color:#64748b; padding:10px;">
    <b>Ethiopia Household Socioeconomic Dashboard</b><br>
    Independent Academic Data Science Project |
    ESPS Wave 5 (2021–2022)
</div>
""", unsafe_allow_html=True)
