# Capstone: Data Science for Public Health in Python
# Lauren Massie
# March 17, 2026

import csv
import io
from datetime import datetime

import requests
import streamlit as st
import plotly.graph_objects as go


# --------------------------------------------------
# Page settings
# --------------------------------------------------
st.set_page_config(
    page_title="COVID-19 Country Tracker",
    layout="wide"
)


# --------------------------------------------------
# Custom styling
# --------------------------------------------------
st.markdown("""
<style>
    .stApp {
        background-color: #f7f8fc;
        font-family: Georgia, "Times New Roman", serif;
    }

    html, body, [class*="css"]  {
        font-family: Georgia, "Times New Roman", serif;
    }

    h1, h2, h3, h4 {
        color: #24324a;
        font-family: Georgia, "Times New Roman", serif;
    }

    p, div, label, span {
        color: #334155;
        font-size: 17px;
        font-family: Georgia, "Times New Roman", serif;
    }

    section[data-testid="stSidebar"] {
        background-color: #eef2f7;
    }

    .main-card {
        background-color: white;
        padding: 1.5rem 1.5rem 1rem 1.5rem;
        border-radius: 18px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.06);
        margin-bottom: 1rem;
    }

    .small-note {
        color: #5b6472;
        font-size: 15px;
        font-family: Georgia, "Times New Roman", serif;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# App title and introduction
# --------------------------------------------------
st.markdown('<div class="main-card">', unsafe_allow_html=True)

st.title("COVID-19 Tracker by Country")
st.write(
    "This dashboard explores country-level COVID-19 trends using the Johns Hopkins CSSE global time series dataset."
)
st.write(
    "Users can select one or more countries and switch between confirmed cases and deaths, as well as cumulative and daily counts."
)

st.markdown(
    '<p class="small-note"><b>Tip:</b> Cumulative counts show total burden over time, while daily counts highlight trends and surges.</p>',
    unsafe_allow_html=True
)

st.markdown('</div>', unsafe_allow_html=True)


# --------------------------------------------------
# Data source URLs
# --------------------------------------------------
confirmed_url = "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_confirmed_global.csv"
deaths_url = "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_deaths_global.csv"


# --------------------------------------------------
# Download CSV from GitHub
# --------------------------------------------------
@st.cache_data
def download_csv(url):
    response = requests.get(url)
    response.raise_for_status()
    return list(csv.reader(io.StringIO(response.text)))


# --------------------------------------------------
# Clean one COVID dataset
# --------------------------------------------------
@st.cache_data
def clean_covid_data(url, metric_name):
    rows = download_csv(url)

    header = rows[0]
    data_rows = rows[1:]
    date_columns = header[4:]

    country_totals = {}

    for row in data_rows:
        country = row[1]
        counts = row[4:]

        cleaned_counts = []
        for value in counts:
            if value == "":
                cleaned_counts.append(0)
            else:
                cleaned_counts.append(int(float(value)))

        if country not in country_totals:
            country_totals[country] = cleaned_counts
        else:
            for i in range(len(cleaned_counts)):
                country_totals[country][i] += cleaned_counts[i]

    cleaned_rows = []

    for country in country_totals:
        previous_value = 0

        for i in range(len(date_columns)):
            date_string = date_columns[i]
            cumulative_value = country_totals[country][i]
            daily_value = cumulative_value - previous_value

            if daily_value < 0:
                daily_value = 0

            cleaned_rows.append({
                "Date": date_string,
                "Country": country,
                metric_name: cumulative_value,
                "Daily " + metric_name: daily_value
            })

            previous_value = cumulative_value

    return cleaned_rows


# --------------------------------------------------
# Merge confirmed and deaths datasets
# --------------------------------------------------
@st.cache_data
def merge_datasets(confirmed_rows, deaths_rows):
    merged_data = {}

    for row in confirmed_rows:
        key = (row["Date"], row["Country"])
        merged_data[key] = {
            "Date": row["Date"],
            "Country": row["Country"],
            "Confirmed": row["Confirmed"],
            "Daily Confirmed": row["Daily Confirmed"],
            "Deaths": 0,
            "Daily Deaths": 0
        }

    for row in deaths_rows:
        key = (row["Date"], row["Country"])

        if key in merged_data:
            merged_data[key]["Deaths"] = row["Deaths"]
            merged_data[key]["Daily Deaths"] = row["Daily Deaths"]
        else:
            merged_data[key] = {
                "Date": row["Date"],
                "Country": row["Country"],
                "Confirmed": 0,
                "Daily Confirmed": 0,
                "Deaths": row["Deaths"],
                "Daily Deaths": row["Daily Deaths"]
            }

    merged_rows = list(merged_data.values())

    def sort_key(row):
        return (row["Country"], datetime.strptime(row["Date"], "%m/%d/%y"))

    merged_rows.sort(key=sort_key)

    return merged_rows


# --------------------------------------------------
# Load and prepare the data
# --------------------------------------------------
confirmed_data = clean_covid_data(confirmed_url, "Confirmed")
deaths_data = clean_covid_data(deaths_url, "Deaths")
covid_data = merge_datasets(confirmed_data, deaths_data)


# --------------------------------------------------
# Sidebar controls
# --------------------------------------------------
st.sidebar.header("Options")

country_list = sorted(list(set(row["Country"] for row in covid_data)))

default_country = ["US"] if "US" in country_list else []

selected_countries = st.sidebar.multiselect(
    "Select one or more countries",
    options=country_list,
    default=default_country
)

metric_display = st.sidebar.selectbox(
    "Select a metric",
    options=["Confirmed Cases", "Deaths"]
)

if metric_display == "Confirmed Cases":
    selected_metric = "Confirmed"
else:
    selected_metric = "Deaths"

selected_view = st.sidebar.radio(
    "Select the type of count",
    options=["Cumulative", "Daily"]
)


# --------------------------------------------------
# Choose the correct data column
# --------------------------------------------------
if selected_view == "Cumulative":
    y_column = selected_metric
else:
    y_column = "Daily " + selected_metric


# --------------------------------------------------
# Filter selected countries
# --------------------------------------------------
filtered_data = []

for row in covid_data:
    if row["Country"] in selected_countries:
        filtered_data.append(row)


# --------------------------------------------------
# Build chart and output
# --------------------------------------------------
if len(selected_countries) > 0:
    st.markdown('<div class="main-card">', unsafe_allow_html=True)

    fig = go.Figure()

    for country in selected_countries:
        country_rows = []

        for row in filtered_data:
            if row["Country"] == country:
                country_rows.append(row)

        dates = []
        values = []

        for row in country_rows:
            dates.append(datetime.strptime(row["Date"], "%m/%d/%y"))
            values.append(row[y_column])

        fig.add_trace(
            go.Scatter(
                x=dates,
                y=values,
                mode="lines",
                name=country
            )
        )

    fig.update_layout(
        title=f"{selected_view} {selected_metric} COVID-19 Counts by Country",
        xaxis_title="Date",
        yaxis_title=selected_metric,
        template="plotly_white",
        height=550,
        legend_title="Country",
        margin=dict(l=40, r=40, t=70, b=40)
    )

    st.plotly_chart(fig, use_container_width=True)

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="main-card">', unsafe_allow_html=True)

    st.subheader("Data Preview (last 20 rows)")

    preview = filtered_data[-20:]
    cols = ["Date", "Country", "Confirmed", "Daily Confirmed", "Deaths", "Daily Deaths"]

    header = "| " + " | ".join(cols) + " |"
    separator = "| " + " | ".join(["---"] * len(cols)) + " |"

    rows = []
    for r in preview:
        row_text = "| " + " | ".join(str(r.get(c, "")) for c in cols) + " |"
        rows.append(row_text)

    st.markdown("\n".join([header, separator] + rows))

    st.markdown('</div>', unsafe_allow_html=True)

else:
    st.warning("Please select at least one country.")

st.markdown('<div class="main-card">', unsafe_allow_html=True)

latest_data = filtered_data[-1]

st.subheader("Key Insight")

if selected_view == "Cumulative":
    st.write(
        f"As of {latest_data['Date']}, the selected countries have a total of "
        f"{latest_data[selected_metric]:,} {selected_metric.lower()}."
    )
else:
    st.write(
        f"On {latest_data['Date']}, the selected countries reported "
        f"{latest_data[y_column]:,} new {selected_metric.lower()}."
    )

st.markdown('</div>', unsafe_allow_html=True)

fig.update_layout(
    hovermode="x unified"
)

# --------------------------------------------------
# Project description
# --------------------------------------------------
st.markdown('<div class="main-card">', unsafe_allow_html=True)

st.subheader("About this project")
st.write(
    "This dashboard uses the Johns Hopkins CSSE global time series dataset. "
    "Province and state rows were combined to create country totals. "
    "Daily counts were calculated by taking the difference between each day and the previous day. "
    "Negative daily values were set to zero to avoid misleading drops caused by reporting corrections."
)

st.markdown('</div>', unsafe_allow_html=True)