
import requests
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo


NSE_URL = (
    "https://www.nseindia.com/api/"
    "market-data-pre-open?key=ALL"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/131.0.0.0 "
        "Safari/537.36"
    ),
    "Accept": "application/json",
    "Referer": "https://www.nseindia.com/"
}


def number(value):

    try:
        if value is None:
            return 0.0

        if isinstance(value, str):
            value = value.replace(",", "").strip()

        return float(value)

    except (ValueError, TypeError):
        return 0.0


def fetch_nse_preopen():

    empty = pd.DataFrame()

    try:

        session = requests.Session()
        session.headers.update(HEADERS)

        session.get(
            "https://www.nseindia.com/",
            timeout=15
        )

        response = session.get(
            NSE_URL,
            timeout=25
        )

        response.raise_for_status()

        payload = response.json()

        rows = payload.get("data", [])

        if not isinstance(rows, list):
            return empty, "Invalid NSE response"

        records = []

        for item in rows:

            if not isinstance(item, dict):
                continue

            meta = item.get("metadata") or {}
            detail = item.get("detail") or {}
            market = detail.get("preOpenMarket") or {}

            if not isinstance(meta, dict):
                continue

            if not isinstance(market, dict):
                continue

            symbol = meta.get("symbol", "")

            if not symbol:
                continue

            ladder = market.get("preopen") or []

            if not isinstance(ladder, list):
                ladder = []

            bid_qty = number(
                market.get("totalBuyQuantity")
            )

            ask_qty = number(
                market.get("totalSellQuantity")
            )

            if bid_qty == 0:
                bid_qty = sum(
                    number(x.get("buyQty"))
                    for x in ladder
                    if isinstance(x, dict)
                )

            if ask_qty == 0:
                ask_qty = sum(
                    number(x.get("sellQty"))
                    for x in ladder
                    if isinstance(x, dict)
                )

            bids = [
                x for x in ladder
                if isinstance(x, dict)
                and number(x.get("buyQty")) > 0
            ]

            asks = [
                x for x in ladder
                if isinstance(x, dict)
                and number(x.get("sellQty")) > 0
            ]

            best_bid = max(
                [
                    number(x.get("price"))
                    for x in bids
                ],
                default=0
            )

            best_ask = min(
                [
                    number(x.get("price"))
                    for x in asks
                ],
                default=0
            )

            records.append({
                "symbol": symbol,
                "company": meta.get("companyName", ""),
                "bid_qty": bid_qty,
                "ask_qty": ask_qty,
                "best_bid": best_bid,
                "best_ask": best_ask,
                "indicative_price": number(
                    market.get("IEP")
                ),
                "indicative_volume": number(
                    market.get("totalTradedVolume")
                ),
                "previous_close": number(
                    meta.get("previousClose")
                )
            })

        if not records:
            return empty, "No valid NSE records"

        df = pd.DataFrame(records)

        df = df.drop_duplicates(
            subset=["symbol"]
        ).reset_index(drop=True)

        # Local retrieval timestamp, not exchange timestamp
        df["retrieved_at_ist"] = datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).strftime("%Y-%m-%d %H:%M:%S")

        return df, "SUCCESS"

    except requests.exceptions.HTTPError as e:
        return empty, f"NSE HTTP Error: {e}"

    except requests.exceptions.RequestException as e:
        return empty, f"NSE Network Error: {e}"

    except Exception as e:
        return empty, f"NSE Data Error: {e}"
