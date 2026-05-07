"""
data_loader.py  –  MMC/SMC Trading System v2
============================================
Handles OHLC data ingestion, validation, indicator computation,
session labeling and multi-timeframe resampling.

CSV format expected:
    timestamp,open,high,low,close,volume
    2024-01-02 08:00:00,1.09500,1.09620,1.09480,1.09590,142500
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Session UTC hour windows (inclusive start, exclusive end)
# ---------------------------------------------------------------------------
SESSION_WINDOWS: Dict[str, Tuple[int, int]] = {
    "Asia":     (0,  8),   # 00:00 – 07:59 UTC
    "London":   (7, 16),   # 07:00 – 15:59 UTC  (overlaps with NY 12-16)
    "New_York": (12, 21),  # 12:00 – 20:59 UTC
}


def _label_session(hour: int) -> str:
    """Return session name for a given UTC hour.

    Priority: London–NY overlap is tagged 'Overlap' so filters can
    handle it separately.
    """
    in_london = SESSION_WINDOWS["London"][0] <= hour < SESSION_WINDOWS["London"][1]
    in_ny     = SESSION_WINDOWS["New_York"][0] <= hour < SESSION_WINDOWS["New_York"][1]

    if in_london and in_ny:
        return "Overlap"      # London / NY overlap (12:00–16:00 UTC)
    if in_london:
        return "London"
    if in_ny:
        return "New_York"
    return "Asia"


class DataLoader:
    """
    Load and pre-process OHLC data for SMC/MMC analysis.

    Parameters
    ----------
    filepath : str | Path
        Path to the source CSV file.
    timezone : str
        Timezone of the timestamps (default 'UTC').  Resampling and session
        detection are always performed in UTC.
    """

    REQUIRED_COLUMNS = ["timestamp", "open", "high", "low", "close", "volume"]

    def __init__(self, filepath: str, timezone: str = "UTC") -> None:
        self.filepath = Path(filepath)
        self.timezone = timezone
        self.df: Optional[pd.DataFrame] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load(self) -> pd.DataFrame:
        """Load raw CSV, validate and sort chronologically.

        Returns
        -------
        pd.DataFrame
            Clean OHLCV dataframe ready for indicator computation.
        """
        logger.info("Loading OHLC data from '%s'", self.filepath)

        if not self.filepath.exists():
            raise FileNotFoundError(f"Data file not found: {self.filepath}")

        df = pd.read_csv(self.filepath)

        # ── column validation ──────────────────────────────────────────
        missing = [c for c in self.REQUIRED_COLUMNS if c not in df.columns]
        if missing:
            raise ValueError(
                f"CSV missing required columns: {missing}. "
                f"Found: {list(df.columns)}"
            )

        # ── timestamp parsing ──────────────────────────────────────────
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=False)
        df = df.sort_values("timestamp").reset_index(drop=True)

        # ── numeric coercion ───────────────────────────────────────────
        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        # ── OHLC integrity check ───────────────────────────────────────
        invalid_high = df["high"] < df[["open", "close"]].max(axis=1)
        invalid_low  = df["low"]  > df[["open", "close"]].min(axis=1)

        if invalid_high.any() or invalid_low.any():
            n_bad = (invalid_high | invalid_low).sum()
            logger.warning(
                "%d candles fail OHLC integrity (H<O or H<C or L>O or L>C). "
                "Clipping to restore validity.", n_bad
            )
            df["high"] = df[["high", "open", "close"]].max(axis=1)
            df["low"]  = df[["low",  "open", "close"]].min(axis=1)

        # ── drop NaN rows ──────────────────────────────────────────────
        before = len(df)
        df = df.dropna(subset=["open", "high", "low", "close"]).reset_index(drop=True)
        if len(df) < before:
            logger.warning("Dropped %d rows with NaN OHLC values.", before - len(df))

        self.df = df
        logger.info("Loaded %d candles (%s → %s)",
                    len(df), df["timestamp"].iloc[0], df["timestamp"].iloc[-1])
        return self.df

    # ------------------------------------------------------------------
    def compute_atr(self, period: int = 14, column_name: str = "atr") -> pd.Series:
        """Compute Wilder's Average True Range.

        Parameters
        ----------
        period : int
            Smoothing window (Wilder: EWM with alpha=1/period).
        column_name : str
            Column name written to ``self.df``.

        Returns
        -------
        pd.Series
            ATR series indexed same as ``self.df``.
        """
        self._assert_loaded()
        df = self.df

        high_low   = df["high"] - df["low"]
        high_close = (df["high"] - df["close"].shift(1)).abs()
        low_close  = (df["low"]  - df["close"].shift(1)).abs()

        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)

        # Wilder smoothing: EWM with span = 2*period - 1 approximates α=1/period
        atr = true_range.ewm(span=2 * period - 1, min_periods=period, adjust=False).mean()

        df[column_name] = atr
        logger.debug("ATR(%d) computed.", period)
        return atr

    # ------------------------------------------------------------------
    def compute_rolling_atr_mean(self, atr_col: str = "atr",
                                  window: int = 20,
                                  out_col: str = "atr_avg") -> pd.Series:
        """Add a rolling mean of ATR for volatility-threshold comparisons."""
        self._assert_loaded()
        self.df[out_col] = self.df[atr_col].rolling(window=window).mean()
        return self.df[out_col]

    # ------------------------------------------------------------------
    def compute_session(self, col_name: str = "session") -> pd.Series:
        """Label each candle with its trading session.

        Sessions (UTC):
            - Asia      : 00:00–06:59
            - London    : 07:00–11:59
            - Overlap   : 12:00–15:59  (London + New York)
            - New_York  : 16:00–20:59
        """
        self._assert_loaded()
        hours = self.df["timestamp"].dt.hour
        self.df[col_name] = hours.apply(_label_session)
        logger.debug("Session labels computed.")
        return self.df[col_name]

    # ------------------------------------------------------------------
    def compute_body_ratio(self, col_name: str = "body_ratio") -> pd.Series:
        """Candle body-to-range ratio: useful for FVG quality filtering."""
        self._assert_loaded()
        candle_range = (self.df["high"] - self.df["low"]).replace(0, np.nan)
        body = (self.df["close"] - self.df["open"]).abs()
        self.df[col_name] = (body / candle_range).fillna(0)
        return self.df[col_name]

    # ------------------------------------------------------------------
    def compute_all_indicators(self, atr_period: int = 14,
                                atr_avg_window: int = 20) -> pd.DataFrame:
        """Run all indicator computations in correct dependency order."""
        self._assert_loaded()
        self.compute_atr(period=atr_period)
        self.compute_rolling_atr_mean(window=atr_avg_window)
        self.compute_session()
        self.compute_body_ratio()
        return self.df.copy()

    # ------------------------------------------------------------------
    def resample(self, rule: str = "4h") -> pd.DataFrame:
        """Resample to a higher timeframe.

        Parameters
        ----------
        rule : str
            Pandas offset alias, e.g. ``'1h'``, ``'4h'``, ``'1D'``.

        Returns
        -------
        pd.DataFrame
            Resampled OHLCV dataframe (index reset, timestamp column intact).
        """
        self._assert_loaded()
        df_tmp = self.df.set_index("timestamp")
        agg = {
            "open":   "first",
            "high":   "max",
            "low":    "min",
            "close":  "last",
            "volume": "sum",
        }
        resampled = df_tmp.resample(rule).agg(agg).dropna(how="all")
        resampled = resampled.reset_index()
        logger.info("Resampled %d → %d candles (%s).",
                    len(self.df), len(resampled), rule)
        return resampled

    # ------------------------------------------------------------------
    def validate(self) -> Dict:
        """Return a validation summary dict."""
        self._assert_loaded()
        df = self.df
        return {
            "total_candles":  len(df),
            "date_start":     str(df["timestamp"].iloc[0]),
            "date_end":       str(df["timestamp"].iloc[-1]),
            "missing_values": df.isnull().sum().to_dict(),
            "negative_volume": int((df["volume"] < 0).sum()),
            "ohlc_valid":     bool(
                (df["high"] >= df[["open", "close"]].max(axis=1)).all() and
                (df["low"]  <= df[["open", "close"]].min(axis=1)).all()
            ),
        }

    # ------------------------------------------------------------------
    def get_data(self) -> pd.DataFrame:
        """Return the processed dataframe."""
        self._assert_loaded()
        return self.df.copy()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _assert_loaded(self) -> None:
        if self.df is None:
            raise RuntimeError("Data not loaded. Call load() first.")
