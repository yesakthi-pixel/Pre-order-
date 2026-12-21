
import pandas as pd
import numpy as np


def calculate_preopen_score(df):
    df = df.copy()

    required = [
        "symbol", "bid_qty", "ask_qty",
        "indicative_volume", "indicative_price",
        "previous_close"
    ]

    for col in required:
        if col not in df.columns:
            df[col] = 0

    numeric_cols = required[1:]

    for col in numeric_cols:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        ).fillna(0)

    # Bid / Ask Ratio
    df["bid_ask_ratio"] = np.where(
        df["ask_qty"] > 0,
        df["bid_qty"] / df["ask_qty"],
        0
    )

    # Buying imbalance
    total = df["bid_qty"] + df["ask_qty"]

    df["bid_imbalance"] = np.where(
        total > 0,
        (df["bid_qty"] - df["ask_qty"])
        / total * 100,
        0
    )

    # Indicative price change
    df["change_rupees"] = (
        df["indicative_price"] - df["previous_close"]
    )

    df["change_percent"] = np.where(
        df["previous_close"] > 0,
        df["change_rupees"]
        / df["previous_close"] * 100,
        0
    )

    def score(series):
        return (
            series.rank(pct=True)
            .fillna(0) * 100
        )

    df["volume_score"] = score(
        df["indicative_volume"]
    )

    df["bid_score"] = score(df["bid_qty"])

    df["ratio_score"] = score(
        df["bid_ask_ratio"]
    )

    df["imbalance_score"] = score(
        df["bid_imbalance"]
    )

    df["price_score"] = score(
        df["change_percent"]
    )

    # Combined AI Ranking
    df["ai_score"] = (
        df["volume_score"] * 0.25
        + df["bid_score"] * 0.25
        + df["ratio_score"] * 0.20
        + df["imbalance_score"] * 0.20
        + df["price_score"] * 0.10
    )

    df = df.sort_values(
        "ai_score",
        ascending=False
    ).reset_index(drop=True)

    df["rank"] = range(1, len(df) + 1)

    return df


def calculate_trend_prediction(df):
    df = df.copy()

    imbalance = df["bid_imbalance"].clip(
        -100, 100
    )

    price_signal = np.tanh(
        df["change_percent"] / 2
    ) * 20

    ratio_signal = np.tanh(
        np.log1p(
            df["bid_ask_ratio"].clip(lower=0)
        ) - np.log(2)
    ) * 10

    # Heuristic directional score
    df["uptrend_chance"] = (
        50
        + imbalance * 0.20
        + price_signal
        + ratio_signal
    ).clip(0, 100)

    df["downtrend_chance"] = (
        100 - df["uptrend_chance"]
    )

    df["trend_signal"] = np.select(
        [
            df["uptrend_chance"] >= 60,
            df["downtrend_chance"] >= 60
        ],
        [
            "BULLISH",
            "BEARISH"
        ],
        default="NEUTRAL"
    )

    return df


def get_top_stocks(df, top_n=20):
    ranked = calculate_preopen_score(df)
    ranked = calculate_trend_prediction(ranked)

    return ranked.head(top_n)
