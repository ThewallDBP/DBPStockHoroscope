import streamlit as st
import pandas as pd
import yfinance as yf
from datetime import datetime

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

# 2. સ્ટોક ડેટા ફેચ કરવાનું ફંક્શન
def get_nifty_top_10():
    tickers = ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", 
               "BHARTIARTL.NS", "ITC.NS", "SBIN.NS", "LICI.NS", "LT.NS"]
    data = yf.download(tickers, period="1d", interval="1m")['Close'].iloc[-1]
    return data

# Streamlit UI
st.set_page_config(page_title="Nifty Astro-Finance", layout="wide")
st.title("🌟 Nifty Live Price & Astro Insights")

# આજની તારીખ
today = datetime.now().strftime("%Y-%m-%d")
curr_time = datetime.now().strftime("%H:%M:%S")

col1, col2 = st.columns(2)

with col1:
    st.header("📅 Today's Astro Info")
    st.write(f"**Date:** {today}")
    st.write(f"**Current Time:** {curr_time}")
    
    moolank = get_moolank(today)
    bhagyank = get_bhagyank(today)
    
    st.success(f"🔢 આજનો મુલાંક: {moolank}")
    st.success(f"💎 આજનો ભાગ્યાંક: {bhagyank}")
    st.info("🕒 **ચોઘડિયા:** અત્યારે 'અમૃત' અથવા 'શુભ' હોવાની શક્યતા (તમારા લોકેશન મુજબ ગણતરી કરવી)")

with col2:
    st.header("📈 Nifty Top 10 Live")
    prices = get_nifty_top_10()
    st.dataframe(prices)

# 3. સ્ટોક અનુકૂળતા (Logic based on Numerology)
st.header("🎯 આજ માટે અનુકૂળ સ્ટોક્સ (Based on Numerology)")
anukul_stocks = []

# ઉદાહરણ લોજિક: જો મુલાંક 1 હોય તો સૂર્ય (Reliance), 5 હોય તો બુધ (IT Stocks)
logic_map = {
    1: ["RELIANCE.NS", "SBIN.NS"],
    2: ["HDFCBANK.NS", "ICICIBANK.NS"],
    3: ["LT.NS", "ITC.NS"],
    5: ["INFY.NS", "TCS.NS"],
    8: ["TATASTEEL.NS", "BHARTIARTL.NS"]
}

suggested = logic_map.get(moolank, ["NIFTY 50 INDEX"])

st.subheader(f"મુલાંક {moolank} મુજબ આજના લકી સ્ટોક્સ:")
for stock in suggested:
    st.write(f"✅ **{stock}** - આ સ્ટોક માટે આજનો સમય અને તારીખ અનુકૂળ જણાય છે.")

st.button("Refresh Data")
