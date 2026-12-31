import json, pathlib
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="City Pulse | NYC Green Taxi", page_icon=":material/local_taxi:", layout="wide")
HERE = pathlib.Path(__file__).parent

@st.cache_data
def load():
    d = {n: pd.read_parquet(HERE / "data" / f"{n}.parquet") for n in ("time", "hourly", "mix", "flows", "daily")}
    zones = pd.read_csv(HERE / "assets" / "taxi_zones.csv").fillna("Unknown")
    geo = json.loads((HERE / "assets" / "zones.geojson").read_text())
    return d, zones, geo

data, zones, geo = load()
borough = dict(zip(zones.LocationID, zones.Borough))
zone = dict(zip(zones.LocationID, zones.Zone))
WEEK = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 7: "Sun"}
MONTH = dict(enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1))
VENDOR = {0: "Not recorded", 1: "Creative Mobile", 2: "VeriFone"}
RATE = {0: "Not recorded", 1: "Standard", 2: "JFK", 3: "Newark", 4: "Nassau/Westchester", 5: "Negotiated", 6: "Group ride", 99: "Unknown"}
PAY = {0: "Not recorded", 1: "Credit card", 2: "Cash", 3: "No charge", 4: "Dispute", 5: "Unknown", 6: "Voided"}
METHOD = {0: "Not recorded", 1: "Street hail", 2: "Dispatch"}
BANDS = ["0-1 mi", "1-3 mi", "3-5 mi", "5-10 mi", "10+ mi"]

PAGES = {
    "Overview": (":material/grid_view:", "Move smarter.", "A clear read on trip volume, revenue and zone demand."),
    "Trends & YoY": (":material/monitoring:", "Follow the trend.", "Year-over-year change."),
    "Demand Patterns": (":material/schedule:", "Ride the rhythm.", "When riders need a taxi."),
    "Zones & Flows": (":material/location_on:", "Know the flow.", "Where trips start and end."),
    "Revenue & Fares": (":material/attach_money:", "Follow the money.", "What makes up recorded revenue."),
    "Payments & Vendors": (":material/credit_card:", "How riders pay.", "Payment, vendor and booking mix."),
    "Trip Efficiency": (":material/route:", "Move efficiently.", "Distance, duration and speed for valid trips."),
    "Data Quality": (":material/verified_user:", "Trust the data.", "Flagged trips stay in totals, not in efficiency averages."),
}

# ---------- sidebar ----------
sb = st.sidebar
sb.markdown("## :material/trending_up: CITY / PULSE\nNYC GREEN TAXI")
page = sb.radio("Workspace", list(PAGES), format_func=lambda p: f"{PAGES[p][0]} {p}")
years = sorted(data["time"].year.unique())
year = sb.selectbox("Year", ["All years"] + [int(y) for y in years])
area = sb.selectbox("Pickup borough", ["All boroughs"] + sorted(set(borough.values())))
light = sb.toggle(":material/light_mode: Light mode")

C = (dict(bg="#F3F6F1", panel="#FFFFFF", rail="#F8FAF6", text="#17251B", muted="#4E5E53", line="#DCE4D9", accent="#548622", heat="#B4D97A") if light
     else dict(bg="#080D0B", panel="#111A16", rail="#0C120F", text="#EEF4ED", muted="#C3CEC5", line="#25332A", accent="#C9F36A", heat="#4F6B1F"))
COLORS = ["#7FA82B", "#2BA892", "#5B8DEF", "#E09A35", "#D9668A", "#9B7BE0", "#8C9B5A"]
st.markdown(f"""<style>
.stApp, header[data-testid="stHeader"] {{background:{C['bg']};}}
section[data-testid="stSidebar"] {{background:{C['rail']}; border-right:1px solid {C['line']};}}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label,.stApp span {{color:{C['text']};}}
[data-testid="stSelectbox"] [role="group"], [data-testid="stSelectbox"] input, [data-testid="stSelectbox"] button,
[data-testid="stSelectboxVirtualDropdown"] {{background:{C['panel']}!important; color:{C['text']}!important;}}
[data-testid="stSelectboxVirtualDropdown"] [role="option"] {{color:{C['text']}!important;}}
[data-testid="stRadioOption"]:not([data-selected="true"]) > div > div:first-child {{background:{C['line']}!important;}}
[data-testid="stRadioOption"]:not([data-selected="true"]) > div > div:first-child > div {{background:{C['panel']}!important;}}
.kpi,.tbl {{background:{C['panel']}; border:1px solid {C['line']}; border-radius:14px; padding:14px 16px;}}
.kpi {{height:128px; overflow:hidden; margin-bottom:8px;}} .kpi small {{color:{C['muted']}; font-size:.85rem;}}
.kpi div {{font-size:1.7rem; font-weight:700; color:{C['text']}; line-height:1.25; margin-top:8px;}}
.tbl {{overflow-x:auto;}} .tbl table {{width:100%; border-collapse:collapse; font-size:.9rem; color:{C['text']};}}
.tbl th {{color:{C['accent']}; text-align:right; padding:6px 8px;}} .tbl td {{text-align:right; padding:6px 8px; border-top:1px solid {C['line']};}}
.eyebrow {{color:{C['accent']}!important; font-weight:700; letter-spacing:.14em; font-size:.75rem;}}
</style>""", unsafe_allow_html=True)

# ---------- helpers ----------
def filt(df, use_year=True):
    if use_year and year != "All years": df = df[df.year == year]
    if area != "All boroughs": df = df[df.pu_id.map(borough) == area]
    return df

def div(a, b): return a / b if b else 0
def short(v):
    for lim, s in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= lim: return f"{v/lim:,.1f}{s}"
    return f"{v:,.0f}"
def money(v): return "$" + short(v)

def cards(items):
    for col, (label, value) in zip(st.columns(len(items)), items):
        col.markdown(f'<div class="kpi"><small>{label}</small><div style="font-size:{"1.15rem" if len(value) > 10 else "1.7rem"}">{value}</div></div>', unsafe_allow_html=True)

def show(fig, title, height=360, tweak=None):
    fig.update_layout(title=dict(text=title, x=0.02, font=dict(color=C["text"], size=16)), height=height,
        paper_bgcolor=C["panel"], plot_bgcolor=C["panel"], font=dict(color=C["muted"], size=13),
        margin=dict(l=16, r=16, t=56, b=16), legend=dict(title=None, font=dict(color=C["muted"])))
    fig.update_xaxes(title=None, gridcolor=C["line"], tickfont=dict(color=C["muted"]), automargin=True)
    fig.update_yaxes(title=None, gridcolor=C["line"], tickfont=dict(color=C["muted"]), automargin=True)
    if tweak: tweak(fig)
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False})

def bar(df, x, y, title, horizontal=False, color=None, height=360):
    kw = dict(color=color, color_discrete_sequence=COLORS if color else [C["accent"]])
    fig = px.bar(df, x=y, y=x, orientation="h", **kw) if horizontal else px.bar(df, x=x, y=y, **kw)
    if horizontal: fig.update_yaxes(autorange="reversed", type="category")
    else: fig.update_xaxes(type="category")
    show(fig, title, height)

def line(df, y, title):
    df = df.assign(Month=df.month.map(MONTH), Year=df.year.astype(str))
    show(px.line(df, x="Month", y=y, color="Year", markers=True, color_discrete_sequence=COLORS,
                 category_orders={"Month": list(MONTH.values())}), title)

def heat(pivot, title, fmt, height=380):
    fig = px.imshow(pivot, aspect="auto", text_auto=fmt, color_continuous_scale=[C["panel"], C["heat"]])
    fig.update_coloraxes(showscale=False); fig.update_xaxes(type="category"); fig.update_yaxes(type="category")
    show(fig, title, height)

def show_map(trips_by_zone):
    low, high = ("#E3EFD0", "#3F6B12") if light else ("#1F2E19", "#C9F36A")
    top_value = max(trips_by_zone.max(), 1)
    fig = go.Figure()
    for f in geo["features"]:
        i, g = f["properties"]["id"], f["geometry"]
        n = trips_by_zone.get(i, 0)
        xs, ys = [], []
        for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            x, y = zip(*poly[0]); xs += [*x, None]; ys += [*y, None]
        colour = px.colors.sample_colorscale([[0, low], [1, high]], (n / top_value) ** 0.5)[0]
        fig.add_scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=colour, line=dict(color=C["line"], width=0.7),
                        name=f"{zone.get(i, 'Unknown')}, {borough.get(i, '')}<br>{n:,.0f} trips", hoveron="fills", hoverinfo="name", showlegend=False)
    fig.update_layout(hoverlabel=dict(namelength=-1))
    show(fig, "Pickup zone map (brighter means busier)" if not light else "Pickup zone map (darker means busier)", 620,
         lambda f: (f.update_xaxes(visible=False), f.update_yaxes(visible=False, scaleanchor="x", scaleratio=1.32)))

def table(df, title, fmt=None):
    st.markdown(f"**{title}**")
    st.markdown(f'<div class="tbl">{df.style.format(fmt or "{:,.0f}", na_rep="–").to_html()}</div>', unsafe_allow_html=True)

def total(df, key): return df.groupby(key, as_index=False, observed=True).sum(numeric_only=True)
def top(df, col, names, n):
    s = df.groupby(col).trips.sum().nlargest(n)
    return pd.DataFrame({"Zone": [f"{names.get(i, 'Unknown')} ({i})" for i in s.index], "Trips": s.values})

# ---------- data ----------
T, H, M, F, D = (filt(data[n]) for n in ("time", "hourly", "mix", "flows", "daily"))
if not len(T):
    st.info("No trips for this selection."); st.stop()
s = T.sum(numeric_only=True)
trips, revenue = s.trips, s.revenue
peak = f"{int(H.groupby('hour').trips.sum().idxmax()):02d}:00"
top_zone = zone.get(T.groupby("pu_id").trips.sum().idxmax(), "Unknown")
daily_avg = div(trips, D.date.nunique())

icon, head, sub = PAGES[page]
st.markdown(f'<span class="eyebrow">NYC · GREEN TAXI  /  {page.upper()}</span>', unsafe_allow_html=True)
st.title(head, anchor=False); st.markdown(sub)
if page == "Overview":
    with st.expander(":material/info: About this project"):
        st.markdown("""
**28.3 million NYC green taxi trips, 2017–2020.**

- Annual trips fell 85% from 2017 to 2020.
- The decline began before the pandemic: -25% in 2018 and -31% in 2019.
- About 2.5% of records are flagged for data quality.

Built with DuckDB, Streamlit and Plotly, after a first version in Power BI.

[📖 Read the full project description](https://github.com/muhammad-mohsin-msic/nyc-taxi-dashboard#readme)
""")
# ---------- pages ----------
if page == "Overview":
    cards([("Total trips", short(trips)), ("Total revenue", money(revenue)), ("Avg per trip", f"${div(revenue, trips):,.2f}"),
           ("Avg miles", f"{div(s.valid_dist, s.valid_trips):,.2f}"), ("Top pickup zone", top_zone), ("Peak hour", peak)])
    a, b = st.columns([2, 1])
    with a: line(total(T, ["year", "month"]), "trips", "Monthly trip pulse")
    with b: bar(total(H, "hour"), "hour", "trips", "Pickup rhythm (hour)")
    a, b = st.columns([2, 1])
    with a: bar(top(T, "pu_id", zone, 6), "Zone", "Trips", "Pickup hotspots", True)
    with b: show(px.pie(total(M.assign(Vendor=M.VendorID.map(VENDOR)), "Vendor"), names="Vendor", values="trips", hole=.65, color_discrete_sequence=COLORS), "Trips by vendor")

elif page == "Trends & YoY":
    hist = filt(data["time"], use_year=False).groupby("year")[["trips", "revenue"]].sum()
    prior = hist.loc[year - 1] if year != "All years" and year - 1 in hist.index else None
    yoy = lambda now, k: f"{now / prior[k] - 1:+.1%}" if prior is not None else "Pick 2018+"
    cards([("Trips", short(trips)), ("Trips vs prior year", yoy(trips, "trips")), ("Revenue", money(revenue)),
           ("Revenue vs prior year", yoy(revenue, "revenue")), ("Avg daily trips", short(daily_avg))])
    line(total(T, ["year", "month"]), "revenue", "Monthly revenue")
    a, b = st.columns(2)
    with a:
        card = hist.assign(**{"Trips YoY": hist.trips.pct_change(), "Revenue YoY": hist.revenue.pct_change()})
        card = card.rename(columns={"trips": "Trips", "revenue": "Revenue"})
        table(card, "Annual scorecard (all years)", {"Trips": "{:,.0f}", "Revenue": "${:,.0f}", "Trips YoY": "{:+.1%}", "Revenue YoY": "{:+.1%}"})
    with b:
        q = T.assign(Quarter="Q" + ((T.month - 1) // 3 + 1).astype(str)).pivot_table(index="year", columns="Quarter", values="trips", aggfunc="sum")
        table(q, "Trips by year and quarter")

elif page == "Demand Patterns":
    cards([("Avg daily trips", short(daily_avg)), ("Peak hour", peak), ("Avg passengers", f"{div(s.pax, s.pax_n):,.2f}")])
    p = H.pivot_table(index="weekday", columns="hour", values="trips", aggfunc="sum", fill_value=0).rename(index=WEEK)
    heat(p / 1000, "Heatmap: weekday by hour (trips, thousands)", ".1f", 420)
    a, b = st.columns(2)
    with a: bar(total(H, "weekday").assign(Day=lambda d: d.weekday.map(WEEK)), "Day", "trips", "Trips by weekday")
    with b: bar(total(H, ["hour", "year"]).assign(Year=lambda d: d.year.astype(str)), "hour", "trips", "Trips by hour and year", color="Year")

elif page == "Zones & Flows":
    cards([("Top pickup zone", top_zone), ("Trips", short(trips)), ("Revenue", money(revenue))])
    z = F.groupby("pu_id", as_index=False).trips.sum()
    z["Zone"] = z.pu_id.map(zone); z["Borough"] = z.pu_id.map(borough)
    show_map(z.set_index("pu_id").trips)
    a, b = st.columns(2)
    with a: bar(top(F, "pu_id", zone, 10), "Zone", "Trips", "Top 10 pickup zones", True)
    with b: bar(top(F, "do_id", zone, 10), "Zone", "Trips", "Top 10 drop-off zones", True)
    flow = F.assign(Pickup=F.pu_id.map(borough), Dropoff=F.do_id.map(borough)).pivot_table(index="Pickup", columns="Dropoff", values="trips", aggfunc="sum", fill_value=0)
    heat(flow / 1000, "Borough flow: pickup (rows) to drop-off (columns), thousands", ".1f", 420)

elif page == "Revenue & Fares":
    cards([("Fares", money(s.fare)), ("Tips", money(s.tips)), ("Tolls", money(s.tolls)),
           ("Congestion surcharge", money(s.congestion)), ("Avg fare", f"${div(s.fare, trips):,.2f}")])
    parts = {"fare": "Fare", "tips": "Tips", "tolls": "Tolls", "extras": "Extras", "mta": "MTA tax", "improvement": "Improvement", "congestion": "Congestion"}
    a, b = st.columns(2)
    with a:
        long = total(T, "year")[["year", *parts]].rename(columns=parts).melt("year", var_name="Part", value_name="Amount")
        bar(long, "year", "Amount", "Revenue components by year", color="Part")
    with b: bar(total(M.assign(Rate=M.RatecodeID.map(RATE).fillna("Unknown")), "Rate").sort_values("revenue", ascending=False), "Rate", "revenue", "Revenue by rate code", True)
    a, b = st.columns(2)
    with a: bar(total(T.assign(Borough=T.pu_id.map(borough)), "Borough").sort_values("revenue", ascending=False), "Borough", "revenue", "Revenue by pickup borough", True)
    with b:
        h = total(H, "hour"); h["per_mile"] = h.valid_fare / h.valid_dist
        bar(h, "hour", "per_mile", "Fare per mile by hour ($)")

elif page == "Payments & Vendors":
    mix = M.assign(Payment=M.payment_type.map(PAY).fillna("Unknown"), Vendor=M.VendorID.map(VENDOR), Method=M.trip_type.map(METHOD))
    card = mix[mix.Payment == "Credit card"]
    cards([("Card tip %", f"{div(card.tips.sum(), card.fare.sum()):.1%}"), ("Trips", short(trips)), ("Avg per trip", f"${div(revenue, trips):,.2f}")])
    for col, key, title in zip(st.columns(2), ["Payment", "Vendor"], ["Payment mix", "Vendor share"]):
        with col: show(px.pie(total(mix, key), names=key, values="trips", hole=.65, color_discrete_sequence=COLORS), title)
    a, b = st.columns(2)
    with a: bar(total(mix, ["year", "Payment"]), "year", "trips", "Payment trend by year", color="Payment")
    with b:
        g = mix.groupby("Method")[["trips", "revenue", "valid_dist", "valid_trips"]].sum()
        t = pd.DataFrame({"Trips": g.trips, "Share": g.trips / g.trips.sum(), "Avg per trip": g.revenue / g.trips, "Avg miles": g.valid_dist / g.valid_trips})
        table(t, "Street hail vs dispatch", {"Trips": "{:,.0f}", "Share": "{:.1%}", "Avg per trip": "${:,.2f}", "Avg miles": "{:,.2f}"})

elif page == "Trip Efficiency":
    cards([("Avg miles", f"{div(s.valid_dist, s.valid_trips):,.2f}"), ("Avg minutes", f"{div(s.valid_dur, s.valid_trips):,.1f}"),
           ("Avg speed (mph)", f"{div(s.valid_dist, s.valid_dur / 60):,.1f}"), ("Fare per mile", f"${div(s.valid_fare, s.valid_dist):,.2f}")])
    h = total(H, "hour"); h["speed"] = h.valid_dist / (h.valid_dur / 60); h["minutes"] = h.valid_dur / h.valid_trips
    a, b = st.columns(2)
    with a: show(px.line(h, x="hour", y="speed", markers=True, color_discrete_sequence=[C["accent"]]), "Speed by hour (mph)")
    with b: bar(h, "hour", "minutes", "Duration by hour (minutes)")
    a, b = st.columns(2)
    with a: bar(total(M, "band").set_index("band").reindex(BANDS).reset_index(), "band", "trips", "Trips by distance band")
    with b:
        g = total(T.assign(Borough=T.pu_id.map(borough)), "Borough"); g["speed"] = g.valid_dist / (g.valid_dur / 60)
        bar(g.sort_values("speed", ascending=False), "Borough", "speed", "Speed by pickup borough (mph)", True)

else:
    bad = M[M.flag != "Valid"]
    cards([("All trips", short(trips)), ("Valid trips", short(s.valid_trips)), ("Flagged trips", short(bad.trips.sum())),
           ("Flagged share", f"{div(bad.trips.sum(), trips):.2%}"), ("Net revenue on flagged", money(bad.revenue.sum()))])
    a, b = st.columns(2)
    with a: bar(total(bad, "flag").sort_values("trips", ascending=False), "flag", "trips", "Flagged trips by reason", True)
    with b: table(M.pivot_table(index="flag", columns="year", values="trips", aggfunc="sum", fill_value=0), "Quality flag by year")
    share = lambda key: (total(M.assign(bad=M.trips.where(M.flag != "Valid", 0)), key).assign(pct=lambda d: 100 * d.bad / d.trips))
    line(share(["year", "month"]), "pct", "Flagged share by month (%)")
    a, b = st.columns(2)
    with a: bar(share("VendorID").assign(Vendor=lambda d: d.VendorID.map(VENDOR)), "Vendor", "pct", "Flagged share by vendor (%)")
    with b: bar(share("year"), "year", "pct", "Flagged share by year (%)")
