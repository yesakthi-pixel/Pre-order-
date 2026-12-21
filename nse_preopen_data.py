
import requests
import pandas as pd
import streamlit as st

NSE_URL = (
    "https://www.nseindia.com/api/market-data-pre-open"
    "?key=ALL"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0.0.0 "
        "Safari/537.36"
    ),
    "Accept": "application/json",
    "Referer": "https://www.nseindia.com/"
}


def fetch_nse_preopen():

    session = requests.Session()
    session.headers.update(HEADERS)

    try:
        # NSE website session initialization
        session.get(
            "https://www.nseindia.com/",
            timeout=15
        )

        response = session.get(
            NSE_URL,
            timeout=20
        )

        response.raise_for_status()
        payload = response.json()

        rows = payload.get("data", [])

        if not rows:
            return pd.DataFrame()

        records = []

        for item in rows:

            meta = item.get("metadata", {})
            detail = item.get("detail", {})
            preopen = detail.get("preOpenMarket", {})

            records.append({
                "symbol": meta.get("symbol"),
                "company": meta.get("companyName"),
                "bid_qty": preopen.get(
                    "totalBuyQuantity", 0
                ),
                "ask_qty": preopen.get(
                    "totalSellQuantity", 0
                ),
                "indicative_price": preopen.get(
                    "IEP", 0
                ),
                "indicative_volume": preopen.get(
                    "totalTradedVolume", 0
                ),
                "previous_close": meta.get(
                    "previousClose", 0
                )
            })

        return pd.DataFrame(records)

    except Exception as e:
        st.error(f"NSE Data Error: {e}")
        return pd.DataFrame()
