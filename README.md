# Ethiopia Household Socioeconomic and Consumption Analysis Dashboard

An interactive data analysis dashboard developed using Python and Streamlit to explore household socioeconomic characteristics and consumption patterns in Ethiopia.

## 1. Project Overview

This project analyzes household consumption and socioeconomic characteristics using data from the **Ethiopia Socio-Economic Panel Survey (ESPS), Wave 5 (2021–2022)**.

The project aims to transform household survey data into meaningful statistical summaries and interactive visualizations that support the exploration of consumption patterns across regions, residence types, household sizes, and consumption quintiles.

This is an independent academic project developed as part of a Data Science learning experience. It is not an official Ethiopian Statistical Service (ESS) application.

## 2. Objectives

- Explore household socioeconomic and consumption characteristics.
- Compare household consumption patterns across regions.
- Examine urban and rural consumption differences.
- Analyze household consumption components.
- Present survey data through interactive visualizations.
- Demonstrate practical applications of Python and data visualization in socioeconomic research.

## 3. Dataset

**Source:** Ethiopia Socio-Economic Panel Survey (ESPS), Wave 5 (2021–2022).

The analysis uses the household-level consumption aggregate dataset.

- Original household records: 4,959
- Original variables: 22
- Dashboard variables: 12
- Household records with valid positive survey weights: 4,959

The dashboard dataset excludes direct household identifiers.

## 4. Methodology

The project follows these main stages:

1. Data loading and inspection.
2. Data cleaning and preparation.
3. Data-quality auditing.
4. Survey-weighted descriptive analysis.
5. Group comparisons and statistical summaries.
6. Interactive dashboard development.

Weighted descriptive statistics are used where appropriate, subject to verification of the official survey documentation and weight specifications.

## 5. Dashboard Features

The dashboard includes seven sections:

- **Overview:** Key indicators and general household consumption patterns.
- **Regional Analysis:** Comparison of consumption across regions.
- **Consumption Analysis:** Examination of food, non-food, education, and other consumption components.
- **Household Profile:** Household size and consumption quintile analysis.
- **Data Quality:** Missing values, invalid weights, and data consistency checks.
- **Data Explorer:** Interactive exploration and aggregated data downloads.
- **Methodology:** Data source, analytical approach, and project limitations.

## 6. Technologies Used

- Python
- Pandas
- Streamlit
- Plotly

## 7. Installation and Usage

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/ethiopia-household-dashboard.git
cd ethiopia-household-dashboard
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
streamlit run app.py
```

## 8. Project Structure

```text
ethiopia-household-dashboard/
│
├── app.py
├── ess_dashboard_data.csv
├── requirements.txt
└── README.md
```

## 9. Limitations

- The analysis is descriptive and does not establish causal relationships.
- Official survey documentation must be consulted to confirm the correct household weights and survey design variables.
- Standard errors, confidence intervals, and significance tests are not presented without verification of the complex survey design.
- Monetary units and reference periods should be interpreted according to the official ESPS documentation.
- Dashboard findings should not be interpreted as official ESS estimates until the survey methodology has been fully verified.

## 10. Live Dashboard

[Open the Ethiopia Household Dashboard](https://ethiopia-household-dashboard-nnesxagejdzgeueh8bahn8.streamlit.app/)

## 11. Academic Context

Developed as an independent academic Data Science project inspired by exposure to statistical data and survey operations during an internship at the Ethiopian Statistical Service (ESS), Dessie Branch.

**Developer:** Shambel Alemu  
**Department:** Data Science  
**Academic Year:** 2026

## 12. Disclaimer

This dashboard is an independent academic project. It is not developed, endorsed, or officially maintained by the Ethiopian Statistical Service. The ESPS data remain subject to the original data provider's terms of use.
