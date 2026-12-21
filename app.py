
import streamlit as st
import pandas as pd

from datetime import datetime, time
from zoneinfo import ZoneInfo

from nse_preopen_data import fetch_nse_preopen
from preopen_scanner import (
    get_top_stocks,
    get_rejected_stocks
)

st.set_page_config(
    page_title="AI PRE-OPEN SCANNER V1.5",
    page_icon="📈",
    layout="wide"
)

IST = ZoneInfo("Asia/Kolkata")


def market_status():
    now = datetime.now(IST)

    if now.weekday() >= 5:
        return "MARKET CLOSED"

    current = now.time()

    if time(9, 0) <= current < time(9, 10):
        return "PRE-OPEN"

    if time(9, 10) <= current < time(9, 15):
        return "MATCHING / BUFFER"

    if time(9, 15) <= current <= time(15, 30):
        return "NORMAL MARKET"

    return "MARKET CLOSED"


def price_text(value):
    try:
        if pd.isna(value) or float(value) <= 0:
            return "N/A"
        return f"₹{float(value):,.2f}"
    except (TypeError, ValueError):
        return "N/A"


st.title("📈 AI PRE-OPEN SCANNER V1.5")

st.caption(
    "NSE | AI Ranking | Best Bid/Ask | Buy Limit | "
    "Target | Stop Loss | Opening Confirmation"
)

now = datetime.now(IST)

c1, c2, c3 = st.columns(3)
c1.metric("INDIA TIME", now.strftime("%H:%M:%S"))
c2.metric("MARKET STATUS", market_status())
c3.metric("EXCHANGE", "NSE")

st.divider()

top_n = st.selectbox(
    "Top Stocks",
    [10, 20, 30, 50],
    index=1
)

if st.button(
    "🔄 FETCH NSE DATA",
    type="primary",
    width="stretch"
):
    try:
        with st.spinner("Fetching NSE pre-open data..."):
            df, message = fetch_nse_preopen()

            if df is None or df.empty:
                st.error(str(message))

                for key in [
                    "raw_data", "ranked_data",
                    "rejected_data", "fetch_time"
                ]:
                    st.session_state.pop(key, None)

            else:
                ranked = get_top_stocks(df, top_n=len(df))
                rejected = get_rejected_stocks(df)

                st.session_state["raw_data"] = df
                st.session_state["ranked_data"] = ranked
                st.session_state["rejected_data"] = rejected
                st.session_state["fetch_time"] = datetime.now(IST)

                st.success(
                    f"Received {len(df)} NSE records"
                )

    except Exception as e:
        st.error(
            f"Scanner Error: {type(e).__name__}: {e}"
        )


if "raw_data" in st.session_state:

    raw = st.session_state["raw_data"]
    ranked = st.session_state["ranked_data"]
    rejected = st.session_state["rejected_data"]

    st.divider()
    st.subheader("📋 DATA QUALITY REPORT")

    a, b, c = st.columns(3)
    a.metric("Total Records", len(raw))
    b.metric("Valid Stocks", len(ranked))
    c.metric("Rejected Stocks", len(rejected))

    st.caption(
        "Retrieved: "
        + st.session_state["fetch_time"].strftime(
            "%d-%m-%Y %H:%M:%S IST"
        )
    )

    if market_status() != "PRE-OPEN":
        st.warning(
            "Pre-open session is not active. "
            "This snapshot may not represent live pre-open orders."
        )

    st.info(
        "Suggested prices are reference calculations only. "
        "They do not guarantee order execution. "
        "Opening confirmation remains pending until market data is checked."
    )

    st.divider()
    st.subheader("🏆 TOP AI RANKED STOCKS")

    if ranked.empty:
        st.warning(
            "No stocks passed the data-quality filters."
        )

    else:
        top = ranked.head(top_n).copy()

        display_columns = [
            "rank", "symbol", "company",
            "best_bid", "best_ask", "bid_ask_spread",
            "bid_qty", "ask_qty", "bid_ask_ratio",
            "indicative_price", "indicative_volume",
            "change_rupees", "change_percent",
            "suggested_buy_limit", "target_sell_price",
            "stop_loss", "opening_confirmation",
            "auction_readiness", "trend_signal", "ai_score"
        ]

        display_columns = [
            col for col in display_columns
            if col in top.columns
        ]

        st.dataframe(
            top[display_columns].round(2),
            width="stretch",
            hide_index=True
        )

        st.divider()
        st.subheader("🎯 BUY / SELL PRICE DETAILS")

        for _, stock in top.head(10).iterrows():

            symbol = stock.get("symbol", "UNKNOWN")
            rank = int(stock.get("rank", 0))

            with st.expander(
                f"#{rank} {symbol} | {stock.get('trend_signal', 'NEUTRAL')}"
            ):
                a, b, c = st.columns(3)

                a.metric(
                    "BEST BID",
                    price_text(stock.get("best_bid"))
                )
                b.metric(
                    "BEST ASK",
                    price_text(stock.get("best_ask"))
                )
                c.metric(
                    "IEP",
                    price_text(stock.get("indicative_price"))
                )

                x, y, z = st.columns(3)

                x.metric(
                    "SUGGESTED BUY LIMIT",
                    price_text(stock.get("suggested_buy_limit"))
                )
                y.metric(
                    "TARGET SELL",
                    price_text(stock.get("target_sell_price"))
                )
                z.metric(
                    "STOP LOSS",
                    price_text(stock.get("stop_loss"))
                )

                st.write(
                    f"Bid Quantity: {stock.get('bid_qty', 0):,.0f}"
                )
                st.write(
                    f"Ask Quantity: {stock.get('ask_qty', 0):,.0f}"
                )
                st.write(
                    f"Bid / Ask Ratio: "
                    f"{stock.get('bid_ask_ratio', 0):.2f}"
                )
                st.write(
                    f"Bid–Ask Spread: "
                    f"{price_text(stock.get('bid_ask_spread'))}"
                )
                st.write(
                    f"Auction Readiness: "
                    f"{stock.get('auction_readiness', 'N/A')}"
                )
                st.write(
                    f"Opening Confirmation: "
                    f"{stock.get('opening_confirmation', 'PENDING')}"
                )

                st.caption(
                    "Target +2% and Stop Loss -1% are illustrative "
                    "reference levels, not validated trading signals."
                )

        st.divider()
        st.subheader("📊 TREND ANALYSIS")

        for _, stock in top.head(10).iterrows():

            with st.expander(
                f"{stock.get('symbol', 'UNKNOWN')} — Trend Scores"
            ):
                a, b, c = st.columns(3)

                a.metric(
                    "UPTREND SCORE",
                    f"{stock.get('uptrend_score', 0):.1f}%"
                )
                b.metric(
                    "DOWNTREND SCORE",
                    f"{stock.get('downtrend_score', 0):.1f}%"
                )
                c.metric(
                    "AI SCORE",
                    f"{stock.get('ai_score', 0):.1f}/100"
                )

                st.write(
                    f"Gap: {stock.get('gap_signal', 'N/A')}"
                )

    st.divider()
    st.subheader("⚠️ REJECTED DATA")

    if rejected.empty:
        st.success("No rejected records.")

    else:
        st.warning(
            f"{len(rejected)} records excluded from ranking."
        )

        reject_columns = [
            "symbol", "bid_qty", "ask_qty",
            "indicative_volume", "data_quality"
        ]

        reject_columns = [
            col for col in reject_columns
            if col in rejected.columns
        ]

        st.dataframe(
            rejected[reject_columns],
            width="stretch",
            hide_index=True
        )

        st.download_button(
            "DOWNLOAD REJECTED CSV",
            rejected.to_csv(index=False),
            "Rejected_Stocks_V1_5.csv",
            "text/csv",
            width="stretch"
        )

    st.divider()

    st.download_button(
        "📥 DOWNLOAD AI RANKING CSV",
        ranked.head(top_n).to_csv(index=False),
        "AI_Preopen_V1_5.csv",
        "text/csv",
        width="stretch"
    )

    st.caption(
        "Trend scores are heuristic indicators, not validated probabilities. "
        "No automatic trades are executed."
    )

else:
    st.info(
        "Press FETCH NSE DATA to start scanning."
    )

st.divider()

st.caption(
    "AI PRE-OPEN SCANNER V1.5 | NSE Data | "
    "Suggested prices are not guaranteed execution prices."
)
