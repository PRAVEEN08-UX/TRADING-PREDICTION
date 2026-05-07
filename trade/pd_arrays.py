"""
pd_arrays.py  –  MMC/SMC Trading System v2
==========================================
Implements the full PD Array hierarchy:

    Priority 1 – Fair Value Gaps (FVG)       ← First Line of Defense (FLOD)
    Priority 2 – Fair Value Areas (FVA)      ← Overlapping Defense (OD)
    Priority 3 – Swing Points                ← Last Line of Defense (LOD)

Bullish FVG: low[n] > high[n-2]
Bearish FVG: high[n] < low[n-2]
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class Direction(Enum):
    """Market movement direction."""
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


# ---------------------------------------------------------------------------
# Data Classes
# ---------------------------------------------------------------------------

@dataclass
class FairValueGap:
    """
    Fair Value Gap (FVG) – First Line of Defense.

    A 3-candle imbalance where:
        Bullish : low[n] > high[n-2]  → price left an unfilled gap below
        Bearish : high[n] < low[n-2] → price left an unfilled gap above

    Attributes
    ----------
    index       : int   – bar index of the impulse candle (candle n)
    high        : float – upper boundary of the gap
    low         : float – lower boundary of the gap
    midpoint    : float – (high + low) / 2  – typical target / entry
    direction   : Direction
    size        : float – gap width  (high − low)
    is_active   : bool  – False once price fully fills / invalidates the gap
    fill_index  : int   – bar index where gap was filled (if known)
    body_ratio  : float – candle-body ratio of the impulse candle (quality)
    atr_ratio   : float – gap size / ATR at formation (relative significance)
    """
    index:      int
    high:       float
    low:        float
    midpoint:   float
    direction:  Direction
    size:       float
    is_active:  bool  = True
    fill_index: Optional[int] = None
    body_ratio: float = 0.0
    atr_ratio:  float = 0.0

    def __repr__(self) -> str:
        status = "ACTIVE" if self.is_active else "FILLED"
        return (f"FVG({self.direction.value.upper()[:4]}, {status}, "
                f"size={self.size:.5f}, idx={self.index})")


@dataclass
class FairValueArea:
    """
    Fair Value Area (FVA) – Overlapping Defense.

    Defined as a price range where ATR contracts (consolidation)
    before a displacement (expansion) move.  The full range of the
    consolidation zone is the FVA.

    Attributes
    ----------
    start_index : int   – bar where contraction began
    end_index   : int   – bar where expansion confirmed the FVA
    high        : float – range ceiling
    low         : float – range floor
    midpoint    : float
    atr_ratio   : float – expansion ATR / average ATR (≥ 1.2 to confirm)
    is_active   : bool
    """
    start_index: int
    end_index:   int
    high:        float
    low:         float
    midpoint:    float
    atr_ratio:   float
    is_active:   bool = True

    @property
    def width(self) -> float:
        return self.high - self.low

    def __repr__(self) -> str:
        status = "ACTIVE" if self.is_active else "EXPIRED"
        return (f"FVA({status}, width={self.width:.5f}, "
                f"idx={self.start_index}-{self.end_index})")


@dataclass
class SwingPoint:
    """
    Swing Point – Last Line of Defense.

    Identified by a fractal pattern: the pivot bar must be the
    highest high (swing high) or lowest low (swing low) among
    ``strength`` bars on each side.

    Attributes
    ----------
    index      : int   – bar index of the pivot
    price      : float – pivot price (high or low)
    point_type : str   – 'high' | 'low'
    strength   : int   – fractal period used (bars on each side)
    is_active  : bool  – False once liquidity is swept past this level
    swept_index: int   – bar where swing was swept (if applicable)
    """
    index:       int
    price:       float
    point_type:  str    # 'high' | 'low'
    strength:    int
    is_active:   bool   = True
    swept_index: Optional[int] = None

    def __repr__(self) -> str:
        return (f"Swing({self.point_type.upper()}, "
                f"price={self.price:.5f}, str={self.strength})")


# ---------------------------------------------------------------------------
# Main detector class
# ---------------------------------------------------------------------------

class PDArrayDetector:
    """
    Detect and manage all PD Arrays across a price series.

    Usage
    -----
    detector = PDArrayDetector(df, atr_col='atr')
    results  = detector.detect_all()
    # results is a dict: { 'fvg': [...], 'fva': [...], 'swing': [...] }
    """

    def __init__(
        self,
        df: pd.DataFrame,
        atr_col:           str   = "atr",
        min_fvg_atr_ratio: float = 0.3,   # FVG must be ≥ 30% of ATR
        fva_lookback:      int   = 20,     # Rolling window for ATR mean in FVA
        fva_contract_mult: float = 0.80,   # ATR < mult × avg  → contraction
        fva_expand_mult:   float = 1.20,   # ATR > mult × avg  → expansion
        swing_strength:    int   = 2,      # Bars each side for swing fractal
    ) -> None:
        self.df                = df.copy().reset_index(drop=True)
        self.atr_col           = atr_col
        self.min_fvg_atr_ratio = min_fvg_atr_ratio
        self.fva_lookback      = fva_lookback
        self.fva_contract_mult = fva_contract_mult
        self.fva_expand_mult   = fva_expand_mult
        self.swing_strength    = swing_strength

        # Storage
        self.fvgs:         List[FairValueGap]  = []
        self.fvas:         List[FairValueArea] = []
        self.swing_points: List[SwingPoint]    = []

    # ------------------------------------------------------------------
    # FVG detection
    # ------------------------------------------------------------------

    def detect_fvgs(self) -> List[FairValueGap]:
        """
        Scan the price series for Fair Value Gaps.

        For each bar n (starting at index 2):
            Bullish : df.low[n]  > df.high[n-2]   → gap below current bar
            Bearish : df.high[n] < df.low[n-2]    → gap above current bar

        Returns
        -------
        List[FairValueGap]
        """
        self.fvgs = []
        df = self.df
        n  = len(df)

        for i in range(2, n):
            atr = df.at[i, self.atr_col] if self.atr_col in df.columns else 0.0
            if np.isnan(atr):
                atr = 0.0
            min_gap = atr * self.min_fvg_atr_ratio if atr > 0 else 0.0

            low_n     = df.at[i,   "low"]
            high_n    = df.at[i,   "high"]
            high_nm2  = df.at[i-2, "high"]
            low_nm2   = df.at[i-2, "low"]

            # ── Bullish FVG ───────────────────────────────────────────
            if low_n > high_nm2:
                gap_size = low_n - high_nm2
                if gap_size >= min_gap:
                    body_r = self._body_ratio(i)
                    self.fvgs.append(FairValueGap(
                        index     = i,
                        high      = low_n,       # top of gap
                        low       = high_nm2,    # bottom of gap
                        midpoint  = (low_n + high_nm2) / 2,
                        direction = Direction.BULLISH,
                        size      = gap_size,
                        body_ratio= body_r,
                        atr_ratio = (gap_size / atr) if atr > 0 else 0.0,
                    ))

            # ── Bearish FVG ───────────────────────────────────────────
            elif high_n < low_nm2:
                gap_size = low_nm2 - high_n
                if gap_size >= min_gap:
                    body_r = self._body_ratio(i)
                    self.fvgs.append(FairValueGap(
                        index     = i,
                        high      = low_nm2,     # top of gap
                        low       = high_n,      # bottom of gap
                        midpoint  = (low_nm2 + high_n) / 2,
                        direction = Direction.BEARISH,
                        size      = gap_size,
                        body_ratio= body_r,
                        atr_ratio = (gap_size / atr) if atr > 0 else 0.0,
                    ))

        logger.info("Detected %d FVGs (%d bullish, %d bearish).",
                    len(self.fvgs),
                    sum(1 for f in self.fvgs if f.direction == Direction.BULLISH),
                    sum(1 for f in self.fvgs if f.direction == Direction.BEARISH))
        return self.fvgs

    # ------------------------------------------------------------------
    # FVA detection
    # ------------------------------------------------------------------

    def detect_fvas(self) -> List[FairValueArea]:
        """
        Detect Fair Value Areas using ATR contraction → expansion logic.

        A consolidation zone begins when ATR falls below
        ``fva_contract_mult × rolling_mean(ATR, fva_lookback)`` and ends
        (FVA is confirmed) when ATR exceeds ``fva_expand_mult × mean``.

        Returns
        -------
        List[FairValueArea]
        """
        self.fvas = []

        if self.atr_col not in self.df.columns:
            logger.warning("ATR column '%s' not found. Skipping FVA detection.",
                           self.atr_col)
            return self.fvas

        df       = self.df
        atr_roll = df[self.atr_col].rolling(self.fva_lookback).mean()
        n        = len(df)

        contraction_start: Optional[int] = None

        for i in range(self.fva_lookback, n):
            cur_atr = df.at[i, self.atr_col]
            avg_atr = atr_roll.iloc[i]

            if np.isnan(cur_atr) or np.isnan(avg_atr) or avg_atr == 0:
                continue

            ratio = cur_atr / avg_atr

            # ── Begin contraction phase ───────────────────────────────
            if ratio < self.fva_contract_mult and contraction_start is None:
                contraction_start = i

            # ── Expansion confirms the FVA ────────────────────────────
            elif ratio > self.fva_expand_mult and contraction_start is not None:
                seg = df.iloc[contraction_start: i + 1]
                hi  = seg["high"].max()
                lo  = seg["low"].min()

                if hi > lo:
                    self.fvas.append(FairValueArea(
                        start_index = contraction_start,
                        end_index   = i,
                        high        = hi,
                        low         = lo,
                        midpoint    = (hi + lo) / 2,
                        atr_ratio   = ratio,
                    ))
                contraction_start = None          # Reset

        logger.info("Detected %d FVAs.", len(self.fvas))
        return self.fvas

    # ------------------------------------------------------------------
    # Swing point detection
    # ------------------------------------------------------------------

    def detect_swing_points(self) -> List[SwingPoint]:
        """
        Detect Swing Highs and Swing Lows using a fractal pattern.

        A Swing High at bar i: high[i] is strictly greater than all
        ``swing_strength`` bars on each side.
        A Swing Low  at bar i: low[i]  is strictly less than all
        ``swing_strength`` bars on each side.

        Returns
        -------
        List[SwingPoint]
        """
        self.swing_points = []
        df  = self.df
        s   = self.swing_strength
        n   = len(df)

        for i in range(s, n - s):
            hi  = df.at[i, "high"]
            lo  = df.at[i, "low"]

            left_highs  = df["high"].iloc[i - s: i]
            right_highs = df["high"].iloc[i + 1: i + s + 1]
            left_lows   = df["low"].iloc[i - s: i]
            right_lows  = df["low"].iloc[i + 1: i + s + 1]

            # Strict fractal (use >= on sides so equals don't qualify as pivots)
            if (left_highs <= hi).all() and (right_highs <= hi).all():
                self.swing_points.append(SwingPoint(
                    index      = i,
                    price      = hi,
                    point_type = "high",
                    strength   = s,
                ))

            if (left_lows >= lo).all() and (right_lows >= lo).all():
                self.swing_points.append(SwingPoint(
                    index      = i,
                    price      = lo,
                    point_type = "low",
                    strength   = s,
                ))

        # Sort chronologically
        self.swing_points.sort(key=lambda sp: sp.index)

        logger.info("Detected %d Swing Points (%d highs, %d lows).",
                    len(self.swing_points),
                    sum(1 for sp in self.swing_points if sp.point_type == "high"),
                    sum(1 for sp in self.swing_points if sp.point_type == "low"))
        return self.swing_points

    # ------------------------------------------------------------------
    # Fill / invalidation tracking
    # ------------------------------------------------------------------

    def mark_filled_fvgs(self) -> None:
        """
        Mark FVGs as inactive (filled) once price fully closes through the gap.

        A bullish FVG is filled when price closes BELOW its low.
        A bearish FVG is filled when price closes ABOVE its high.
        """
        for fvg in self.fvgs:
            if not fvg.is_active:
                continue
            for i in range(fvg.index + 1, len(self.df)):
                close = self.df.at[i, "close"]
                if fvg.direction == Direction.BULLISH and close < fvg.low:
                    fvg.is_active  = False
                    fvg.fill_index = i
                    break
                if fvg.direction == Direction.BEARISH and close > fvg.high:
                    fvg.is_active  = False
                    fvg.fill_index = i
                    break

    def mark_swept_swings(self) -> None:
        """
        Mark swing points as inactive once liquidity is swept beyond them.

        Swing High: price closes above → swept.
        Swing Low : price closes below → swept.
        """
        for sp in self.swing_points:
            if not sp.is_active:
                continue
            for i in range(sp.index + 1, len(self.df)):
                close = self.df.at[i, "close"]
                if sp.point_type == "high" and close > sp.price:
                    sp.is_active   = False
                    sp.swept_index = i
                    break
                if sp.point_type == "low" and close < sp.price:
                    sp.is_active   = False
                    sp.swept_index = i
                    break

    # ------------------------------------------------------------------
    # Convenience accessors
    # ------------------------------------------------------------------

    def active_fvgs(self, direction: Optional[Direction] = None,
                    max_lookback: Optional[int] = None,
                    min_atr_ratio: float = 0.0) -> List[FairValueGap]:
        """Return active FVGs, optionally filtered."""
        result = [f for f in self.fvgs if f.is_active]
        if direction is not None:
            result = [f for f in result if f.direction == direction]
        if min_atr_ratio > 0:
            result = [f for f in result if f.atr_ratio >= min_atr_ratio]
        if max_lookback:
            last = len(self.df) - 1
            result = [f for f in result if (last - f.index) <= max_lookback]
        return result

    def nearest_fvg(self, price: float,
                    direction: Optional[Direction] = None) -> Optional[FairValueGap]:
        """Return the active FVG whose midpoint is closest to ``price``."""
        pool = self.active_fvgs(direction=direction)
        if not pool:
            return None
        return min(pool, key=lambda f: abs(f.midpoint - price))

    def active_swings(self, point_type: Optional[str] = None) -> List[SwingPoint]:
        """Return active swing points, optionally filtered by type."""
        result = [sp for sp in self.swing_points if sp.is_active]
        if point_type:
            result = [sp for sp in result if sp.point_type == point_type]
        return result

    def nearest_swing(self, price: float,
                      point_type: Optional[str] = None) -> Optional[SwingPoint]:
        """Return the active swing closest to ``price``."""
        pool = self.active_swings(point_type=point_type)
        if not pool:
            return None
        return min(pool, key=lambda sp: abs(sp.price - price))

    # ------------------------------------------------------------------
    # Master entry point
    # ------------------------------------------------------------------

    def detect_all(self) -> dict:
        """
        Run all detection routines and return a priority-ordered dict.

        Returns
        -------
        dict
            {
                'fvg'   : List[FairValueGap],     # Priority 1
                'fva'   : List[FairValueArea],    # Priority 2
                'swing' : List[SwingPoint],       # Priority 3
            }
        """
        self.detect_fvgs()
        self.detect_fvas()
        self.detect_swing_points()
        self.mark_filled_fvgs()
        self.mark_swept_swings()

        active_fvg   = self.active_fvgs()
        active_fva   = [f for f in self.fvas         if f.is_active]
        active_swing = [s for s in self.swing_points if s.is_active]

        logger.info(
            "PD Array summary → FVG: %d active / %d total | "
            "FVA: %d active / %d total | Swing: %d active / %d total",
            len(active_fvg),   len(self.fvgs),
            len(active_fva),   len(self.fvas),
            len(active_swing), len(self.swing_points),
        )
        return {
            "fvg":   self.fvgs,
            "fva":   self.fvas,
            "swing": self.swing_points,
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _body_ratio(self, i: int) -> float:
        """Return body-to-range ratio for bar i."""
        rng = self.df.at[i, "high"] - self.df.at[i, "low"]
        if rng == 0:
            return 0.0
        return abs(self.df.at[i, "close"] - self.df.at[i, "open"]) / rng
