import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime
import yfinance as yf
import ccxt
import plotly.graph_objects as go

st.set_page_config(page_title="MTF Strategy Dashboard", layout="wide")
st.title("Multi-Timeframe Strategy Confidence Dashboard")

# ==================== USER INPUTS ====================
st.sidebar.header("Settings")

symbols_input = st.sidebar.text_area(
    "Symbols (one per line)",
    "BTC-USD\nETH-USD\nSPY\nQQQ\nAAPL\nTSLA\nNVDA\nAMZN",
    height=200
)

timeframes = {
    "1W": "1wk",
    "1D": "1d", 
    "8H": "480m",   # yfinance supports some intraday
    "6H": "360m",
    "4H": "240m",
    "2H": "120m"
}

# Manual weights (you can change these based on your backtests)
weights = {
    "1W": 0.35,
    "1D": 0.30,
    "8H": 0.15,
    "6H": 0.10,
    "4H": 0.07,
    "2H": 0.03
}

symbols = [s.strip() for s in symbols_input.split("\n") if s.strip()]

# ==================== STRATEGY LOGIC ====================
def calculate_strategy_signals(df):
    """Simple version of your SuperTrend + EMA + Momentum logic"""
    if len(df) < 50:
        return {"status": "FLAT", "confidence": 0}
    
    close = df['Close']
    ema36 = close.ewm(span=36, adjust=False).mean()
    
    # SuperTrend (simplified)
    atr = pd.DataFrame()
    atr['tr'] = np.max([df['High']-df['Low'], 
                       abs(df['High']-close.shift()), 
                       abs(df['Low']-close.shift())], axis=0)
    atr = atr['tr'].rolling(15).mean()
    
    # Basic momentum
    mom = close - close.shift(14)
    
    in_uptrend = close > ema36
    mom_positive = mom > 0
    
    is_long = in_uptrend.iloc[-1] and mom_positive.iloc[-1]
    
    return {
        "status": "LONG" if is_long else "FLAT",
        "momentum": mom.iloc[-1],
        "price": close.iloc[-1]
    }

# ==================== MAIN DASHBOARD ====================
data = []

progress_bar = st.progress(0)

for i, symbol in enumerate(symbols):
    progress_bar.progress((i+1)/len(symbols))
    
    row = {"Symbol": symbol}
    total_score = 0
    total_weight = 0
    
    for tf_name, tf in timeframes.items():
        try:
            if symbol.endswith(('-USD', 'USDT', 'USD')) or '-' in symbol:
                # Crypto via yfinance for simplicity
                df = yf.download(symbol, period="60d", interval=tf, progress=False)
            else:
                df = yf.download(symbol, period="60d", interval=tf, progress=False)
            
            if len(df) < 20:
                row[tf_name] = "No Data"
                continue
                
            result = calculate_strategy_signals(df)
            row[tf_name] = result["status"]
            
            if result["status"] == "LONG":
                weight = weights.get(tf_name, 0.1)
                total_score += weight
                total_weight += weight
                
        except:
            row[tf_name] = "Error"
    
    row["Confidence"] = f"{int(total_score * 100)}%" if total_weight > 0 else "0%"
    row["Overall"] = "STRONG LONG" if total_score >= 0.7 else "LONG" if total_score >= 0.4 else "WEAK/FLAT"
    
    data.append(row)

progress_bar.empty()

# Display Results
df_display = pd.DataFrame(data)
st.dataframe(df_display, use_container_width=True, height=800)

st.caption("Higher Confidence = More timeframes aligned with strong backtested TFs")