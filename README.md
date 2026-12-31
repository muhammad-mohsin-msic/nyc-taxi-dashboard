# 🚕 City Pulse: NYC Green Taxi Performance Intelligence (2017–2020)

**28 million trips. Four years. One story: an 85% fall in annual trip volume.**

### 🔗 [Open the live dashboard](https://nyc-taxi-dashboard-6kjoln6x5dsjt5yxmc7gaj.streamlit.app/)
*If the app is asleep, click the wake-up button and give it a moment.*
## Streamlit dashboard
![Overview](Pages%20View/overview.png)
![Zones and flows](Pages%20View/zones.png)

## Power BI version
![Power BI overview](Pages%20View/powerbi_overview.png)
![Power BI zones and flows](Pages%20View/powerbi_zones.png)

## 📌 The business question
How did New York City's green taxi business change between 2017 and 2020, where and when is demand concentrated, and how far can the data be trusted?

## 📊 Headline numbers

| Trips analysed | Recorded revenue | Average per trip | Average distance | Peak pickup hour |
|---|---|---|---|---|
| 28.3M | USD 445M | USD 15.72 | 3.11 mi | 18:00 |

## 🔍 Key findings

### 📉 Demand fell every year
| Year | Trips | Change on prior year |
|---|---|---|
| 2017 | 11,740,470 | – |
| 2018 | 8,806,705 | -25.0% |
| 2019 | 6,043,777 | -31.4% |
| 2020 | 1,733,998 | -71.3% |

**Why it matters:** the decline was well under way before the 2020 pandemic, so a recovery plan cannot treat COVID-19 as the only cause.

### 🕕 Demand follows a clear rhythm (2018)
- Friday at 18:00 was the busiest hour of the week, with 102,157 trips across the year.
- Saturday and Sunday were far busier than weekdays between midnight and 05:00.

**Why it matters:** driver supply should differ between weekday evenings and weekend nights.

### 🛡️ Data quality is measured, not assumed
About 2.5% of trips were flagged for negative amounts, invalid durations, zero distance or extreme values. They stay in volume and revenue totals but are left out of efficiency averages.

## 🧭 What you can explore
| Tab | Question it answers |
|---|---|
| Overview | How big is the business, and where is demand? |
| Trends & YoY | How did trips and revenue change? |
| Demand Patterns | Which days and hours are busiest? |
| Zones & Flows | Where do trips start and end? Includes a zone map. |
| Revenue & Fares | What makes up the money? |
| Payments & Vendors | How do riders pay? |
| Trip Efficiency | How do speed and duration change by hour? |
| Data Quality | Which records are questionable, and why? |

Filter by year and pickup borough, and switch between dark and light modes.

## ⚙️ How it works
```
Raw CSVs (several GB)  →  DuckDB cleaning and aggregation  →  Parquet summaries  →  Streamlit + Plotly
```
- **No sampling:** every in-scope trip is counted, while the web app loads only compact summaries.
- **Consistent rules:** pickups dated outside their file's year are removed.
- **Data model:** the project was first built in Power BI with a star schema, Power Query and DAX, then rebuilt in Python for free public access.

## 🧰 Skills demonstrated
`Data modelling` `Power BI` `DAX` `Power Query` `Python` `SQL (DuckDB)` `Streamlit` `Plotly` `Data quality` `Dashboard design`

## ▶️ Run it locally
```bash
pip install -r requirements-local.txt
python prepare_data.py "path/to/csv_folder"
streamlit run app.py
```

## ℹ️ Data notes
Source: NYC Taxi & Limousine Commission green taxi trip records. Tips cover card payments only. The data shows what changed, not why.
