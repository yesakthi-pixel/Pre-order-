
import pandas as pd
import numpy as np


def calculate_preopen_score(df):
    df = df.copy()

    numeric_cols = [
        "bid_qty", "ask_qty", "indicative_volume",
        "indicative_price", "previous_close"
    ]

    for col in numeric_cols:
        if col not in df.columns:
            df[col] = 0

        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        ).fillna(0)

    # Ratios
    df["bid_ask_ratio"] = np.where(
        df["ask_qty"] > 0,
        df["bid_qty"] / df["ask_qty"],
        np.where(df["bid_qty"] > 0, 10, 0)
    )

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

    # Percentile ranking
    def percentile(series):
        return series.rank(pct=True).fillna(0) * 100

    df["volume_score"] = percentile(
        df["indicative_volume"]
    )

    df["bid_score"] = percentile(df["bid_qty"])
    df["ratio_score"] = percentile(df["bid_ask_ratio"])
    df["imbalance_score"] = percentile(df["bid_imbalance"])

    df["price_score"] = percentile(
        df["change_percent"]
    )

    # AI combined score
    df["ai_score"] = (
        df["volume_score"] * 0.25
        + df["bid_score"] * 0.25
        + df["ratio_score"] * 0.20
        + df["imbalance_score"] * 0.20
        + df["price_score"] * 0.10
    )

    df = df.sort_values(
        "ai_score", ascending=False
    ).reset_index(drop=True)

    df["rank"] = range(1, len(df) + 1)

    return df


def calculate_trend_prediction(df):
    df = df.copy()

    # Heuristic directional score, not calibrated probability
    imbalance = df["bid_imbalance"].clip(-100, 100)

    price_signal = np.tanh(
        df["change_percent"].clip(-10, 10) / 2
    ) * 20

    ratio_signal = np.tanh(
        np.log1p(
            df["bid_ask_ratio"].clip(lower=0)
        ) - np.log(2)
    ) * 10

    score = (
        50
        + imbalance * 0.20
        + price_signal
        + ratio_signal
    )

    # Avoid presenting uninformative data as a strong signal
    invalid = (
        (df["previous_close"] <= 0)
        | (
            (df["bid_qty"] == 0)
            & (df["ask_qty"] == 0)
            & (df["indicative_volume"] == 0)
        )
    )

    score = score.clip(0, 100)
    score.loc[invalid] = 50

    df["uptrend_chance"] = score
    df["downtrend_chance"] = 100 - score

    df["trend_signal"] = np.select(
        [
            score >= 60,
            score <= 40
        ],
        ["BULLISH BIAS", "BEARISH BIAS"],
        default="NEUTRAL"
    )

    df["gap_signal"] = np.select(
        [
            df["change_percent"] > 0.05,
            df["change_percent"] < -0.05
        ],
        ["GAP UP", "GAP DOWN"],
        default="FLAT"
    )

    return df


def get_top_stocks(df, top_n=20):

    ranked = calculate_preopen_score(df)

    ranked = calculate_trend_prediction(ranked)

    ranked = ranked.sort_values(
        "ai_score", ascending=False
    ).reset_index(drop=True)

    ranked["rank"] = range(1, len(ranked) + 1)

    return ranked.head(top_n)
