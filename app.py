
import streamlit as st

st.set_page_config(
    page_title="AI Pre-Open Scanner",
    page_icon="📈",
    layout="wide"
)

st.title("📈 AI PRE-OPEN SCANNER")

st.caption(
    "NSE + BSE | Pre-Open Market Intelligence"
)

st.info("Scanner setup started successfully.")

st.subheader("Market Overview")

col1, col2, col3 = st.columns(3)

col1.metric("Market", "NSE + BSE")
col2.metric("Scan Time", "09:07 AM")
col3.metric("AI Ranking", "Top 20")

st.subheader("Pre-Open Stock Signals")

st.write(
    "Live market data connection will be added in the next step."
)
