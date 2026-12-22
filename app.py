
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Ethiopia Household Socioeconomic Dashboard",
    page_icon="📊",
    layout="wide"
)

@st.cache_data
def load_data():
    data = pd.read_csv("/content/ess_dashboard_data.csv")

    data["saq01"] = data["saq01"].replace({
        "Snnp": "SNNP",
        "Benishangul Gumuz": "Benishangul Gumuz",
        "Dire Dawa": "Dire Dawa",
        "Addis Ababa": "Addis Ababa"
    })

    return data

df = load_data()

def weighted_average(data, column):
    valid = data[[column, "pw_w5"]].dropna()
    if len(valid) == 0 or valid["pw_w5"].sum() == 0:
        return 0
    return (valid[column] * valid["pw_w5"]).sum() / valid["pw_w5"].sum()

def weighted_group(data, group, measure):
    result = []
    for name, part in data.groupby(group):
        result.append({
            group: name,
            "Weighted average": weighted_average(part, measure)
        })
    return pd.DataFrame(result)

# Sidebar
st.sidebar.title("Dashboard Filters")

regions = sorted(df["saq01"].dropna().unique())
selected_regions = st.sidebar.multiselect(
    "Select regions",
    regions,
    default=regions
)

residences = sorted(df["saq14"].dropna().unique())
selected_residences = st.sidebar.multiselect(
    "Residence type",
    residences,
    default=residences
)

quintiles = sorted(df["cons_quint"].dropna().unique())
selected_quintiles = st.sidebar.multiselect(
    "Consumption quintile",
    quintiles,
    default=quintiles
)

filtered = df[
    df["saq01"].isin(selected_regions) &
    df["saq14"].isin(selected_residences) &
    df["cons_quint"].isin(selected_quintiles)
].copy()

st.title("Ethiopia Household Socioeconomic Dashboard")
st.caption(
    "Analysis of Ethiopia Socio-Economic Panel Survey, Wave 5 (2021–2022)"
)

if filtered.empty:
    st.warning("No households match the selected filters.")
    st.stop()

# KPI section
st.subheader("Key Indicators")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Households in sample", f"{len(filtered):,}")
c2.metric("Weighted household size", f"{weighted_average(filtered, 'hh_size'):.2f}")
c3.metric("Weighted annual consumption", f"{weighted_average(filtered, 'total_cons_ann'):,.2f}")
c4.metric("Weighted consumption per adult equivalent",
          f"{weighted_average(filtered, 'spat_totcons_aeq'):,.2f}")

st.divider()

overview, regional, consumption, explorer = st.tabs([
    "National Overview",
    "Regional Comparison",
    "Consumption Analysis",
    "Data Explorer"
])

with overview:
    st.subheader("Household Distribution")

    left, right = st.columns(2)

    with left:
        region_counts = filtered["saq01"].value_counts().reset_index()
        region_counts.columns = ["Region", "Households"]
        fig = px.bar(
            region_counts,
            x="Region",
            y="Households",
            title="Sample households by region"
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        residence_counts = filtered["saq14"].value_counts().reset_index()
        residence_counts.columns = ["Residence", "Households"]
        fig = px.pie(
            residence_counts,
            names="Residence",
            values="Households",
            title="Urban and rural sample distribution"
        )
        st.plotly_chart(fig, use_container_width=True)

    quintile_data = filtered["cons_quint"].value_counts().sort_index().reset_index()
    quintile_data.columns = ["Quintile", "Households"]

    fig = px.bar(
        quintile_data,
        x="Quintile",
        y="Households",
        title="Households by consumption quintile"
    )
    st.plotly_chart(fig, use_container_width=True)

with regional:
    st.subheader("Weighted Annual Consumption by Region")

    regional_data = weighted_group(
        filtered, "saq01", "total_cons_ann"
    ).sort_values("Weighted average", ascending=False)

    fig = px.bar(
        regional_data,
        x="saq01",
        y="Weighted average",
        title="Weighted average annual consumption by region",
        labels={
            "saq01": "Region",
            "Weighted average": "Weighted average consumption"
        }
    )
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(regional_data, use_container_width=True)

    residence_data = weighted_group(
        filtered, "saq14", "total_cons_ann"
    )

    fig = px.bar(
        residence_data,
        x="saq14",
        y="Weighted average",
        title="Weighted urban–rural consumption comparison"
    )
    st.plotly_chart(fig, use_container_width=True)

with consumption:
    st.subheader("Household Consumption Structure")

    measures = {
        "Food consumption": "food_cons_ann",
        "Non-food consumption": "nonfood_cons_ann",
        "Education consumption": "educ_cons_ann",
        "Food away from home": "fafh_cons_ann",
        "Utilities consumption": "utilities_cons_ann"
    }

    component_data = pd.DataFrame([
        {
            "Category": label,
            "Weighted average": weighted_average(filtered, col)
        }
        for label, col in measures.items()
    ])

    fig = px.bar(
        component_data,
        x="Category",
        y="Weighted average",
        title="Weighted average annual consumption by component"
    )
    st.plotly_chart(fig, use_container_width=True)

    fig = px.scatter(
        filtered,
        x="hh_size",
        y="total_cons_ann",
        size="pw_w5",
        color="saq14",
        hover_data=["saq01", "cons_quint"],
        title="Household size and annual consumption"
    )
    st.plotly_chart(fig, use_container_width=True)

with explorer:
    st.subheader("Household-Level Data Explorer")

    st.write(f"Showing {len(filtered):,} household records.")

    st.dataframe(filtered, use_container_width=True)

    csv = filtered.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download filtered data",
        data=csv,
        file_name="ess_filtered_households.csv",
        mime="text/csv"
    )

st.divider()

st.caption(
    "Source: Ethiopia Socio-Economic Panel Survey, Wave 5. "
    "Descriptive weighted estimates using pw_w5. "
    "Interpretation requires verification of survey weights, "
    "survey design, variable definitions and units."
)
