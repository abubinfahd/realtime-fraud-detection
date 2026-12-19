"""Unit tests for temporal Out-of-Time (OOT) splitting in ml.train."""

import numpy as np
import pandas as pd

from fraud_detection.ml.train import temporal_train_val_test_split


def test_temporal_oot_split_preserves_chronological_order() -> None:
    """Verify temporal split orders rows by timestamp so no future data leaks into train/val."""
    # Intentionally shuffled timestamps: newest first, oldest last
    timestamps = pd.date_range("2026-01-01", periods=20, freq="h", tz="UTC")[::-1]
    df = pd.DataFrame({"timestamp": timestamps, "row_order": np.arange(20)})
    X = pd.DataFrame({"amount": np.arange(20, dtype=float)})
    y = np.array([0, 1] * 10)

    X_train, X_val, X_test, y_train, y_val, y_test, strategy = temporal_train_val_test_split(
        df, X, y, train_ratio=0.70, val_ratio=0.15
    )

    assert strategy == "temporal_oot"
    assert len(X_train) == 14
    assert len(X_val) == 3
    assert len(X_test) == 3

    # Since df was reversed, oldest timestamps had the highest original amounts (19..6)
    # and newest timestamps had the lowest original amounts (2..0)
    assert X_train["amount"].min() > X_val["amount"].max()
    assert X_val["amount"].min() > X_test["amount"].max()
    assert len(y_train) + len(y_val) + len(y_test) == 20


def test_temporal_oot_split_falls_back_when_no_timestamp() -> None:
    """Verify fallback to stratified random split when no timestamp column is present."""
    df = pd.DataFrame({"amount": np.arange(20, dtype=float)})
    X = df.copy()
    y = np.array([0] * 16 + [1] * 4)

    X_train, X_val, X_test, y_train, y_val, y_test, strategy = temporal_train_val_test_split(
        df, X, y
    )

    assert strategy == "stratified_random"
    assert len(X_train) + len(X_val) + len(X_test) == 20
    assert y_train.sum() + y_val.sum() + y_test.sum() == 4
