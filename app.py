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

# 2. સ્ટોક ડેટા અને Change % ફેચ કરવાનું ફંક્શન (Top 10 by Weightage)
def get_nifty_top_10():
    stocks_info = [
        {"Ticker": "HDFCBANK.NS", "Company": "HDFC Bank Ltd.", "Weightage": "11.09%"},
        {"Ticker": "ICICIBANK.NS", "Company": "ICICI Bank Ltd.", "Weightage": "9.99%"},
        {"Ticker": "RELIANCE.NS", "Company": "Reliance Industries Ltd.", "Weightage": "7.65%"},
        {"Ticker": "BHARTIARTL.NS", "Company": "Bharti Airtel Ltd.", "Weightage": "5.40%"},
        {"Ticker": "LT.NS", "Company": "Larsen & Toubro Ltd.", "Weightage": "4.07%"},
        {"Ticker": "SBIN.NS", "Company": "State Bank of India", "Weightage": "3.98%"},
        {"Ticker": "INFY.NS", "Company": "Infosys Ltd.", "Weightage": "3.46%"},
        {"Ticker": "AXISBANK.NS", "Company": "Axis Bank Ltd.", "Weightage": "3.31%"},
        {"Ticker": "KOTAKBANK.NS", "Company": "Kotak Mahindra Bank Ltd.", "Weightage": "3.12%"},
        {"Ticker": "M&M.NS", "Company": "Mahindra & Mahindra Ltd.", "Weightage": "2.59%"},
    ]
    
    tickers = [s["Ticker"] for s in stocks_info]
    # પાછલા દિવસનો બંધ ભાવ (Previous Close) મેળવવા માટે 5d ડેટા લઈએ છીએ
    hist_data = yf.download(tickers, period="5d", interval="1d", progress=False)['Close']
    
    rows = []
    for stock in stocks_info:
        t = stock["Ticker"]
        series = hist_data[t].dropna()
        
        if len(series) >= 2:
            prev_close = series.iloc[-2]
            curr_price = series.iloc[-1]
            pct_change = ((curr_price - prev_close) / prev_close) * 100
            
            rows.append({
                "Company": stock["Company"],
                "Ticker": t,
                "Weightage": stock["Weightage"],
                "Live Price (₹)": round(float(curr_price), 2),
                "Change %": f"{pct_change:+.2f}%"
            })
            
    return pd.DataFrame(rows)

# Streamlit UI
st.set_page_config(page_title="Nifty Astro-Finance", layout="wide")
st.title("🌟 Nifty Live Price & Astro Insights")

# આજની તારીખ
today = datetime.now().strftime("%Y-%m-%d")
curr_time = datetime.now().strftime("%H:%M:%S")

col1, col2 = st.columns([1, 2])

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
    st.header("📈 Nifty Top 10 Live (By Weightage)")
    df_prices = get_nifty_top_10()
    st.dataframe(df_prices, use_container_width=True, hide_index=True)

# 3. સ્ટોક અનુકૂળતા (Logic based on Numerology - નવા લિસ્ટ મુજબ અપડેટેડ)
st.header("🎯 આજ માટે અનુકૂળ સ્ટોક્સ (Based on Numerology)")

logic_map = {
    1: ["RELIANCE.NS", "SBIN.NS"],
    2: ["HDFCBANK.NS", "ICICIBANK.NS", "KOTAKBANK.NS"],
    3: ["LT.NS", "AXISBANK.NS"],
    5: ["INFY.NS", "BHARTIARTL.NS"],
    8: ["M&M.NS", "SBIN.NS"]
}

suggested = logic_map.get(moolank, ["NIFTY 50 INDEX"])

st.subheader(f"મુલાંક {moolank} મુજબ આજના લકી સ્ટોક્સ:")
for stock in suggested:
    st.write(f"✅ **{stock}** - આ સ્ટોક માટે આજનો સમય અને તારીખ અનુકૂળ જણાય છે.")

if st.button("Refresh Data"):
    st.rerun()
