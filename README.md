# City Pulse: NYC Green Taxi Analytics (2017-2020)

An interactive Streamlit dashboard on New York City green taxi trips, rebuilt from a Power BI project.

**Tabs:** Overview, Trends & YoY, Demand Patterns, Zones & Flows (with zone map), Revenue & Fares, Payments & Vendors, Trip Efficiency, Data Quality. Includes year and pickup-borough filters and dark/light modes.

## How it handles large data
`prepare_data.py` uses DuckDB to read the multi-GB CSVs locally and write small Parquet summaries. Every trip is counted (no sampling), and the web app loads only the summaries.

## Quality rules (first match wins)
Negative amount; duration of 0 minutes or less, or over 180; zero distance; distance over 100 mi, fare over $500 or total over $1,000. Flagged trips stay in volume and revenue totals but are excluded from efficiency averages. Pickups outside the file's year are removed.

## Run locally
    pip install -r requirements-local.txt
    python prepare_data.py "path/to/csv_folder"
    streamlit run app.py

Data: NYC Taxi & Limousine Commission trip records. Tips cover card payments only.
