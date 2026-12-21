
import pandas as pd
import numpy as np

REQUIRED = [
    "symbol", "bid_qty", "ask_qty",
    "indicative_volume", "indicative_price",
    "previous_close"
]

OUTPUT_COLUMNS = [
    "rank", "symbol", "company",
    "bid_qty", "ask_qty", "bid_ask_ratio",
    "best_bid", "best_ask", "bid_ask_spread",
    "indicative_price", "indicative_volume",
    "previous_close", "change_rupees", "change_percent",
    "bid_imbalance", "ai_score",
    "uptrend_score", "downtrend_score",
    "trend_signal", "gap_signal", "data_quality",
    "suggested_buy_limit", "target_sell_price",
    "stop_loss", "opening_confirmation",
    "auction_readiness"
]


def prepare_data(df):
    df = df.copy()

    defaults = {
        "symbol": "",
        "company": "",
        "best_bid": 0,
        "best_ask": 0
    }

    for col, default in defaults.items():
        if col not in df.columns:
            df[col] = default

    for col in REQUIRED:
        if col not in df.columns:
            df[col] = "" if col == "symbol" else 0

    numeric_cols = [
        "bid_qty", "ask_qty", "indicative_volume",
        "indicative_price", "previous_close",
        "best_bid", "best_ask"
    ]

    for col in numeric_cols:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        ).fillna(0)

    df["symbol"] = df["symbol"].fillna("").astype(str)
    df["company"] = df["company"].fillna("").astype(str)

    df["bid_ask_ratio"] = np.where(
        df["ask_qty"] > 0,
        df["bid_qty"] / df["ask_qty"],
        np.nan
    )

    total = df["bid_qty"] + df["ask_qty"]

    df["bid_imbalance"] = np.where(
        total > 0,
        (df["bid_qty"] - df["ask_qty"]) / total * 100,
        0
    )

    df["bid_ask_spread"] = np.where(
        (df["best_bid"] > 0) & (df["best_ask"] > 0),
        df["best_ask"] - df["best_bid"],
        np.nan
    )

    df["change_rupees"] = (
        df["indicative_price"] - df["previous_close"]
    )

    df["change_percent"] = np.where(
        df["previous_close"] > 0,
        df["change_rupees"] / df["previous_close"] * 100,
        0
    )

    conditions = [
        df["symbol"].eq(""),
        df["bid_qty"].le(0),
        df["ask_qty"].le(0),
        df["indicative_volume"].le(0),
        df["indicative_price"].le(0),
        df["previous_close"].le(0)
    ]

    labels = [
        "INVALID SYMBOL",
        "INVALID BID",
        "INVALID ASK",
        "NO VOLUME",
        "INVALID IEP",
        "INVALID CLOSE"
    ]

    df["data_quality"] = np.select(
        conditions, labels, default="VALID"
    )

    df["eligible"] = df["data_quality"].eq("VALID")

    df["gap_signal"] = np.select(
        [
            df["change_percent"] > 0.05,
            df["change_percent"] < -0.05
        ],
        ["GAP UP", "GAP DOWN"],
        default="FLAT"
    )

    return df


def empty_result():
    return pd.DataFrame(columns=OUTPUT_COLUMNS)


def calculate_preopen_score(df):
    prepared = prepare_data(df)

    valid = prepared[prepared["eligible"]].copy()

    if valid.empty:
        return empty_result()

    def percentile(series):
        return series.rank(pct=True).fillna(0) * 100

    valid["volume_score"] = percentile(
        valid["indicative_volume"]
    )
    valid["bid_score"] = percentile(valid["bid_qty"])
    valid["ratio_score"] = percentile(
        valid["bid_ask_ratio"]
    )
    valid["imbalance_score"] = percentile(
        valid["bid_imbalance"]
    )
    valid["price_score"] = percentile(
        valid["change_percent"]
    )

    valid["ai_score"] = (
        valid["volume_score"] * 0.25
        + valid["bid_score"] * 0.25
        + valid["ratio_score"] * 0.20
        + valid["imbalance_score"] * 0.20
        + valid["price_score"] * 0.10
    )

    valid = valid.sort_values(
        "ai_score", ascending=False
    ).reset_index(drop=True)

    valid["rank"] = range(1, len(valid) + 1)

    return valid


def calculate_trend_prediction(df):
    df = df.copy()

    if df.empty:
        df["uptrend_score"] = pd.Series(dtype=float)
        df["downtrend_score"] = pd.Series(dtype=float)
        df["trend_signal"] = pd.Series(dtype=str)
        return df

    imbalance = df["bid_imbalance"].clip(-100, 100)

    price_signal = np.tanh(
        df["change_percent"].clip(-10, 10) / 2
    ) * 20

    ratio_signal = np.tanh(
        np.log1p(
            df["bid_ask_ratio"].fillna(0).clip(lower=0)
        ) - np.log(2)
    ) * 10

    score = (
        50 + imbalance * 0.20
        + price_signal + ratio_signal
    ).clip(0, 100)

    df["uptrend_score"] = score
    df["downtrend_score"] = 100 - score

    df["trend_signal"] = np.select(
        [score >= 60, score <= 40],
        ["BULLISH BIAS", "BEARISH BIAS"],
        default="NEUTRAL"
    )

    return df


def add_buy_sell_plan(df):
    df = df.copy()

    if df.empty:
        for col in [
            "suggested_buy_limit", "target_sell_price",
            "stop_loss", "opening_confirmation",
            "auction_readiness"
        ]:
            df[col] = pd.Series(dtype=object)
        return df

    # IEP is a reference price, not a guaranteed execution price.
    df["suggested_buy_limit"] = np.where(
        df["indicative_price"] > 0,
        df["indicative_price"],
        np.nan
    )

    # Illustrative risk plan: target +2%, stop loss -1%.
    df["target_sell_price"] = (
        df["suggested_buy_limit"] * 1.02
    ).round(2)

    df["stop_loss"] = (
        df["suggested_buy_limit"] * 0.99
    ).round(2)

    df["opening_confirmation"] = "PENDING 9:15"

    spread_ok = (
        df["bid_ask_spread"].notna()
        & (df["bid_ask_spread"] >= 0)
        & (df["best_bid"] > 0)
        & (df["best_ask"] > 0)
    )

    df["auction_readiness"] = np.select(
        [
            spread_ok
            & (df["bid_ask_ratio"] >= 1.5)
            & (df["indicative_volume"] > 0),

            spread_ok
            & (df["bid_ask_ratio"] >= 1.0)
        ],
        ["HIGH", "MEDIUM"],
        default="LOW / VERIFY"
    )

    return df


def get_top_stocks(df, top_n=20):
    ranked = calculate_preopen_score(df)
    ranked = calculate_trend_prediction(ranked)
    ranked = add_buy_sell_plan(ranked)

    if ranked.empty:
        return empty_result()

    ranked = ranked.sort_values(
        "ai_score", ascending=False
    ).reset_index(drop=True)

    ranked["rank"] = range(1, len(ranked) + 1)

    return ranked.head(top_n).copy()


def get_rejected_stocks(df):
    prepared = prepare_data(df)

    return prepared[
        ~prepared["eligible"]
    ].copy()
