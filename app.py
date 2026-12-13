from datetime import datetime, timedelta
import math
from zoneinfo import ZoneInfo
from astral import LocationInfo
from astral.sun import sun
import pandas as pd
import streamlit as st
import yfinance as yf


# 1. મુલાંક અને ભાગ્યાંક ગણતરી માટેના ફંક્શન
def get_moolank(date_str):
    day = int(date_str.split("-")[2])
    return (day - 1) % 9 + 1


def get_bhagyank(date_str):
    digits = [int(d) for d in date_str.replace("-", "")]
    total = sum(digits)
    while total > 9:
        total = sum(int(d) for d in str(total))
    return total


# 2. લાઈવ ચોઘડિયા ગણતરી માટેનું ફંક્શન (Vapi IST મુજબ)
def get_live_choghadiya(dt_ist, lat=20.3893, lon=72.9106):
    ist = ZoneInfo("Asia/Kolkata")
    loc = LocationInfo("Vapi", "India", "Asia/Kolkata", lat, lon)
    s_today = sun(loc.observer, date=dt_ist.date(), tzinfo=ist)
    sunrise = s_today["sunrise"]
    sunset = s_today["sunset"]

    day_sequences = {
        6: ["Udveg", "Chal", "Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg"],
        0: ["Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Chal", "Labh", "Amrit"],
        1: ["Rog", "Udveg", "Chal", "Labh", "Amrit", "Kaal", "Shubh", "Rog"],
        2: ["Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Chal", "Labh"],
        3: ["Shubh", "Rog", "Udveg", "Chal", "Labh", "Amrit", "Kaal", "Shubh"],
        4: ["Chal", "Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Chal"],
        5: ["Kaal", "Shubh", "Rog", "Udveg", "Chal", "Labh", "Amrit", "Kaal"],
    }

    night_sequences = {
        6: ["Shubh", "Amrit", "Chal", "Rog", "Kaal", "Labh", "Udveg", "Shubh"],
        0: ["Chal", "Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Chal"],
        1: ["Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Chal", "Rog", "Kaal"],
        2: ["Udveg", "Shubh", "Amrit", "Chal", "Rog", "Kaal", "Labh", "Udveg"],
        3: ["Amrit", "Chal", "Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit"],
        4: ["Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Chal", "Rog"],
        5: ["Labh", "Udveg", "Shubh", "Amrit", "Chal", "Rog", "Kaal", "Labh"],
    }

    guj_map = {
        "Amrit": "અમૃત (Amrit)",
        "Shubh": "શુભ (Shubh)",
        "Labh": "લાભ (Labh)",
        "Chal": "ચલ (Chal)",
        "Rog": "રોગ (Rog)",
        "Kaal": "કાળ (Kaal)",
        "Udveg": "ઉદ્વેગ (Udveg)",
    }
    good_set = {"Amrit", "Shubh", "Labh", "Chal"}

    if sunrise <= dt_ist < sunset:
        slot_dur = (sunset - sunrise) / 8
        idx = min(int((dt_ist - sunrise) // slot_dur), 7)
        name = day_sequences[dt_ist.weekday()][idx]
        start_t = sunrise + idx * slot_dur
        end_t = start_t + slot_dur
        period = "દિવસ"
    elif dt_ist >= sunset:
        s_next = sun(
            loc.observer, date=dt_ist.date() + timedelta(days=1), tzinfo=ist
        )
        slot_dur = (s_next["sunrise"] - sunset) / 8
        idx = min(int((dt_ist - sunset) // slot_dur), 7)
        name = night_sequences[dt_ist.weekday()][idx]
        start_t = sunset + idx * slot_dur
        end_t = start_t + slot_dur
        period = "રાત્રિ"
    else:
        yesterday = dt_ist.date() - timedelta(days=1)
        s_prev = sun(loc.observer, date=yesterday, tzinfo=ist)
        slot_dur = (sunrise - s_prev["sunset"]) / 8
        idx = min(int((dt_ist - s_prev["sunset"]) // slot_dur), 7)
        name = night_sequences[yesterday.weekday()][idx]
        start_t = s_prev["sunset"] + idx * slot_dur
        end_t = start_t + slot_dur
        period = "રાત્રિ"

    window = f"{start_t.strftime('%I:%M %p')} - {end_t.strftime('%I:%M %p')}"
    return guj_map[name], (name in good_set), window, period


# 3. Gann Square of 9 નજીકનું લેવલ ચેક કરવાનું ફંક્શન
def get_gann_near_level(price, tolerance_pct=0.35):
    if not price or price <= 0:
        return "-"
    root = math.sqrt(price)
    nearest_step = round(root * 4) / 4
    gann_lvl = nearest_step**2
    diff_pct = abs(price - gann_lvl) / gann_lvl * 100
    if diff_pct <= tolerance_pct:
        return f"🎯 ₹{gann_lvl:.2f}"
    return f"₹{gann_lvl:.2f}"


# 4. સ્ટોક ડેટા અને Change % ફેચ કરવાનું ફંક્શન (Top 10 by Weightage)
@st.cache_data(ttl=60)
def get_nifty_top_10():
    stocks_info = [
        {
            "Ticker": "HDFCBANK.NS",
            "Company": "HDFC Bank Ltd.",
            "Weightage": "11.09%",
        },
        {
            "Ticker": "ICICIBANK.NS",
            "Company": "ICICI Bank Ltd.",
            "Weightage": "9.99%",
        },
        {
            "Ticker": "RELIANCE.NS",
            "Company": "Reliance Industries Ltd.",
            "Weightage": "7.65%",
        },
        {
            "Ticker": "BHARTIARTL.NS",
            "Company": "Bharti Airtel Ltd.",
            "Weightage": "5.40%",
        },
        {
            "Ticker": "LT.NS",
            "Company": "Larsen & Toubro Ltd.",
            "Weightage": "4.07%",
        },
        {
            "Ticker": "SBIN.NS",
            "Company": "State Bank of India",
            "Weightage": "3.98%",
        },
        {"Ticker": "INFY.NS", "Company": "Infosys Ltd.", "Weightage": "3.46%"},
        {
            "Ticker": "AXISBANK.NS",
            "Company": "Axis Bank Ltd.",
            "Weightage": "3.31%",
        },
        {
            "Ticker": "KOTAKBANK.NS",
            "Company": "Kotak Mahindra Bank Ltd.",
            "Weightage": "3.12%",
        },
        {
            "Ticker": "M&M.NS",
            "Company": "Mahindra & Mahindra Ltd.",
            "Weightage": "2.59%",
        },
    ]

    tickers = [s["Ticker"] for s in stocks_info]
    hist_data = yf.download(tickers, period="5d", interval="1d", progress=False)[
        "Close"
    ]

    rows = []
    price_lookup = {}
    for stock in stocks_info:
        t = stock["Ticker"]
        series = hist_data[t].dropna()

        if len(series) >= 2:
            prev_close = series.iloc[-2]
            curr_price = float(series.iloc[-1])
            pct_change = ((curr_price - prev_close) / prev_close) * 100
            price_lookup[t] = curr_price

            rows.append({
                "Company": stock["Company"],
                "Ticker": t,
                "Weightage": stock["Weightage"],
                "Live Price (₹)": round(curr_price, 2),
                "Change %": f"{pct_change:+.2f}%",
                "Gann Sq9": get_gann_near_level(curr_price),
            })

    return pd.DataFrame(rows), price_lookup


# Streamlit UI
st.set_page_config(page_title="Nifty Astro-Finance", layout="wide")
st.title("🌟 Nifty Live Price & Astro Insights")

IST = ZoneInfo("Asia/Kolkata")
now_ist = datetime.now(IST)
today = now_ist.strftime("%Y-%m-%d")
curr_time = now_ist.strftime("%H:%M:%S")

col1, col2 = st.columns([1, 2])

with col1:
    st.header("📅 Today's Astro Info")
    st.write(f"**Date:** {today}")
    st.write(f"**Current Time (IST):** {curr_time}")

    moolank = get_moolank(today)
    bhagyank = get_bhagyank(today)

    st.success(f"🔢 આજનો મુલાંક: {moolank}")
    st.success(f"💎 આજનો ભાગ્યાંક: {bhagyank}")

    chog_name, is_auspicious, chog_window, chog_period = get_live_choghadiya(
        now_ist
    )
    if is_auspicious:
        st.info(
            f"🕒 **ચોઘડિયું ({chog_period}):** **{chog_name}** ({chog_window}) — અનુકૂળ સમય"
        )
    else:
        st.warning(
            f"🕒 **ચોઘડિયું ({chog_period}):** **{chog_name}** ({chog_window}) — સાવચેતી રાખવી"
        )

with col2:
    st.header("📈 Nifty Top 10 Live (By Weightage)")
    df_prices, price_lookup = get_nifty_top_10()
    st.dataframe(df_prices, use_container_width=True, hide_index=True)

# 5. સ્ટોક અનુકૂળતા (મુલાંક + ભાગ્યાંક + Gann Confluence)
st.header("🎯 આજ માટે અનુકૂળ સ્ટોક્સ (Based on Numerology)")

logic_map = {
    1: ["RELIANCE.NS", "SBIN.NS"],
    2: ["HDFCBANK.NS", "ICICIBANK.NS", "KOTAKBANK.NS"],
    3: ["LT.NS", "AXISBANK.NS"],
    5: ["INFY.NS", "BHARTIARTL.NS"],
    8: ["M&M.NS", "SBIN.NS"],
}

moolank_stocks = logic_map.get(moolank, [])
bhagyank_stocks = logic_map.get(bhagyank, [])

st.subheader(f"મુલાંક {moolank} મુજબ આજના લકી સ્ટોક્સ:")
if moolank_stocks:
    for stock in moolank_stocks:
        gann_tag = get_gann_near_level(price_lookup.get(stock, 0))
        gann_msg = (
            f" | 📐 Gann Sq9: **{gann_tag}**" if "🎯" in gann_tag else ""
        )
        st.write(
            f"✅ **{stock}** - આ સ્ટોક માટે આજનો સમય અને તારીખ અનુકૂળ જણાય છે.{gann_msg}"
        )
else:
    st.write(
        "ℹ️ આજના મુલાંક માટે લિસ્ટમાં કોઈ ચોક્કસ સ્ટોક નથી — **NIFTY 50 INDEX** પર ફોકસ રાખવું."
    )

if bhagyank != moolank:
    st.subheader(f"ભાગ્યાંક {bhagyank} મુજબ સપોર્ટિંગ સ્ટોક્સ:")
    if bhagyank_stocks:
        for stock in bhagyank_stocks:
            gann_tag = get_gann_near_level(price_lookup.get(stock, 0))
            gann_msg = (
                f" | 📐 Gann Sq9: **{gann_tag}**" if "🎯" in gann_tag else ""
            )
            st.write(
                f"🔹 **{stock}** - ભાગ્યાંક {bhagyank} મુજબ સપોર્ટિંગ મૂવમેન્ટ સંભવ.{gann_msg}"
            )
    else:
        st.write(
            f"ℹ️ ભાગ્યાંક {bhagyank} માટે કોઈ અલગ સ્ટોક મેચ થયેલ નથી."
        )

if st.button("Refresh Data"):
    st.cache_data.clear()
    st.rerun()

import datetime
import math
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np


def julian_day(dt: datetime.datetime) -> float:
    """Convert UTC datetime to Julian Day."""
    a = (14 - dt.month) // 12
    y = dt.year + 4800 - a
    m = dt.month + 12 * a - 3
    jdn = (
        dt.day
        + (153 * m + 2) // 5
        + 365 * y
        + y // 4
        - y // 100
        + y // 400
        - 32045
    )
    day_fraction = (dt.hour - 12) / 24.0 + dt.minute / 1440.0 + dt.second / 86400.0
    return jdn + day_fraction


def moon_illumination(dt: datetime.datetime) -> float:
    """Return lunar illuminated fraction (0.0 = New Moon, 1.0 = Full Moon)."""
    jd = julian_day(dt)
    T = (jd - 2451545.0) / 36525.0

    # Mean elongation of the Moon (degrees)
    D = (
        297.8501921
        + 445267.1114034 * T
        - 0.0018819 * T**2
        + T**3 / 545868.0
        - T**4 / 113065000.0
    )
    # Sun's mean anomaly (degrees)
    M = 357.5291092 + 35999.0502909 * T - 0.0001536 * T**2 + T**3 / 24490000.0
    # Moon's mean anomaly (degrees)
    M_prime = (
        134.9633964
        + 477198.8675055 * T
        + 0.0087414 * T**2
        + T**3 / 69699.0
        - T**4 / 14712000.0
    )

    D_rad, M_rad, Mp_rad = map(math.radians, (D, M, M_prime))

    # Phase angle (degrees)
    i = (
        180.0
        - (D % 360.0)
        - 6.289 * math.sin(Mp_rad)
        + 2.100 * math.sin(M_rad)
        - 1.274 * math.sin(2 * D_rad - Mp_rad)
        - 0.658 * math.sin(2 * D_rad)
        - 0.214 * math.sin(2 * Mp_rad)
        - 0.110 * math.sin(D_rad)
    )
    return (1.0 + math.cos(math.radians(i))) / 2.0


def solar_ecliptic_longitude(dt: datetime.datetime) -> float:
    """Return apparent solar ecliptic longitude in degrees [0, 360)."""
    jd = julian_day(dt)
    n = jd - 2451545.0
    L = (280.460 + 0.9856474 * n) % 360.0
    g = math.radians((357.528 + 0.9856003 * n) % 360.0)
    lam = L + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g)
    return lam % 360.0


def find_seasonal_events(
    start_dt: datetime.datetime, end_dt: datetime.datetime
) -> list[tuple[datetime.datetime, str]]:
    """Detect Equinoxes and Solstices by tracking solar ecliptic longitude crossings."""
    targets = [
        (0.0, "Vernal Equinox"),
        (90.0, "Longest Day (Summer Solstice)"),
        (180.0, "Autumnal Equinox"),
        (270.0, "Longest Night (Winter Solstice)"),
    ]
    events = []
    step = datetime.timedelta(hours=6)
    curr = start_dt
    prev_lon = solar_ecliptic_longitude(curr)

    while curr <= end_dt:
        nxt = curr + step
        curr_lon = solar_ecliptic_longitude(nxt)
        for deg, label in targets:
            # Handle 360 -> 0 wrap-around for Vernal Equinox
            if deg == 0.0:
                crossed = prev_lon > 350.0 and curr_lon < 10.0
            else:
                crossed = prev_lon <= deg < curr_lon
            if crossed:
                events.append((nxt, label))
        prev_lon = curr_lon
        curr = nxt
    return events


# 1. Configuration
start_date = datetime.datetime(1986, 2, 1)
num_54_day_cycles = 14  # 14 * 54 = 756 days (~2 years)
total_days = num_54_day_cycles * 54
end_date = start_date + datetime.timedelta(days=total_days)

# 2. Generate daily lunar illumination curve
dates = [start_date + datetime.timedelta(days=i) for i in range(total_days + 1)]
illumination = np.array([moon_illumination(d) for d in dates])

# 3. Detect Full Moons (local maxima) & New Moons (local minima)
full_moons = [
    dates[i]
    for i in range(1, len(illumination) - 1)
    if illumination[i] > illumination[i - 1]
    and illumination[i] >= illumination[i + 1]
    and illumination[i] > 0.95
]
new_moons = [
    dates[i]
    for i in range(1, len(illumination) - 1)
    if illumination[i] < illumination[i - 1]
    and illumination[i] <= illumination[i + 1]
    and illumination[i] < 0.05
]

# 4. Find Equinoxes & Solstices
events = find_seasonal_events(start_date, end_date)

# 5. Generate 54-day interval markers from 01.02.1986
intervals_54 = [
    start_date + datetime.timedelta(days=54 * i)
    for i in range(num_54_day_cycles + 1)
]

# 6. Plotting
fig, ax = plt.subplots(figsize=(16, 6))

ax.plot(
    dates,
    illumination,
    color="#2b5c8f",
    linewidth=2,
    label="Moon Illumination (1 = Full, 0 = New)",
)
ax.fill_between(dates, illumination, color="#2b5c8f", alpha=0.12)

ax.scatter(
    full_moons,
    [1.0] * len(full_moons),
    color="#f5b041",
    edgecolors="black",
    zorder=5,
    s=50,
    label="Full Moon",
)
ax.scatter(
    new_moons,
    [0.0] * len(new_moons),
    color="#1c2833",
    zorder=5,
    s=50,
    label="No Moon (New Moon)",
)

for idx, dt in enumerate(intervals_54):
    ax.axvline(dt, color="purple", linestyle="--", alpha=0.6, linewidth=1.2)
    ax.text(
        dt,
        1.04,
        f"+{idx*54}d",
        rotation=90,
        verticalalignment="bottom",
        horizontalalignment="center",
        fontsize=8,
        color="purple",
    )

event_colors = {
    "Vernal Equinox": "#27ae60",
    "Autumnal Equinox": "#d35400",
    "Longest Day (Summer Solstice)": "#e74c3c",
    "Longest Night (Winter Solstice)": "#2980b9",
}

plotted_labels = set()
for dt, label in events:
    lbl = label if label not in plotted_labels else None
    plotted_labels.add(label)
    ax.axvline(
        dt, color=event_colors[label], linestyle="-", linewidth=1.8, alpha=0.85, label=lbl
    )
    ax.text(
        dt,
        -0.06,
        label.split(" (")[0],
        rotation=90,
        verticalalignment="top",
        horizontalalignment="center",
        fontsize=8,
        color=event_colors[label],
        fontweight="bold",
    )

ax.set_ylim(-0.22, 1.18)
ax.set_xlim(start_date, end_date)
ax.set_ylabel("Lunar Illumination Fraction")
ax.set_title(
    f"Lunar Cycle, Equinoxes/Solstices & 54-Day Intervals (from {start_date.strftime('%d.%m.%Y')})",
    pad=25,
    fontsize=13,
    fontweight="bold",
)

ax.set_xticks(intervals_54)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m.%Y"))
plt.xticks(rotation=45, ha="right", fontsize=9)
ax.plot([], [], color="purple", linestyle="--", label="54-Day Multiple (Half of 108)")

ax.legend(loc="upper right", bbox_to_anchor=(1.0, 1.0), ncol=2, fontsize=8.5, framealpha=0.9)
ax.grid(axis="y", linestyle=":", alpha=0.5)
plt.tight_layout()

# For Streamlit, use st.pyplot(fig) instead of plt.show()
# st.pyplot(fig)

