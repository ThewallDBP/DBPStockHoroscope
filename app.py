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

    # Python weekday(): Monday=0 ... Sunday=6
    day_sequences = {
        6: ["Udveg", "Chal", "Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg"],  # રવિ
        0: ["Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Chal", "Labh", "Amrit"],  # સોમ
        1: ["Rog", "Udveg", "Chal", "Labh", "Amrit", "Kaal", "Shubh", "Rog"],  # મંગળ
        2: ["Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Chal", "Labh"],  # બુધ
        3: ["Shubh", "Rog", "Udveg", "Chal", "Labh", "Amrit", "Kaal", "Shubh"],  # ગુરુ
        4: ["Chal", "Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Chal"],  # શુક્ર
        5: ["Kaal", "Shubh", "Rog", "Udveg", "Chal", "Labh", "Amrit", "Kaal"],  # શનિ
    }

    night_sequences = {
        6: ["Shubh", "Amrit", "Chal", "Rog", "Kaal", "Labh", "Udveg", "Shubh"],  # રવિ
        0: ["Chal", "Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Chal"],  # સોમ
        1: ["Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Chal", "Rog", "Kaal"],  # મંગળ
        2: ["Udveg", "Shubh", "Amrit", "Chal", "Rog", "Kaal", "Labh", "Udveg"],  # બુધ
        3: ["Amrit", "Chal", "Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit"],  # ગુરુ
        4: ["Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Chal", "Rog"],  # શુક્ર
        5: ["Labh", "Udveg", "Shubh", "Amrit", "Chal", "Rog", "Kaal", "Labh"],  # શનિ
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
    nearest_step = round(root * 4) / 4  # 45° (0.25) અને 90° (0.50) સ્ટેપ્સ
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
    hist_data = yf.download(
