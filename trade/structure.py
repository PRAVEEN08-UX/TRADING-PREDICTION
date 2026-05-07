"""
structure.py  –  MMC/SMC Trading System v2
==========================================
Implements:
    1. OrderFlowLeg  – contiguous displacement containing at least one FVG
    2. HTFDirection  – higher-timeframe bias + target PD array
    3. Narrative     – source PD array → target PD array delivery map
    4. StructureAnalyzer – ties all three together

Order-flow leg classification:
    CONTINUATION      – leg respects FVGs (price retraces into FVG, holds)
    LIQUIDITY_SEEKING – leg sweeps a swing point before or instead of FVG
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple
import logging

from pd_arrays import Direction, FairValueGap, SwingPoint, PDArrayDetector

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class LegType(Enum):
    CONTINUATION       = "continuation"       # Price respects FVG
    LIQUIDITY_SEEKING  = "liquidity_seeking"  # Price sweeps swing, may skip FVG


# ---------------------------------------------------------------------------
# Data Classes
# ---------------------------------------------------------------------------

@dataclass
class OrderFlowLeg:
    """
    A discrete directional move (leg) in price action.

    Validity Rule (MMC): A leg MUST contain at least one FVG to be valid.
    If ``fvg_count == 0`` the leg is structurally invalid (noise / chop).

    Attributes
    ----------
    leg_id     : Unique sequential ID.
    start_idx  : Bar index where the leg begins.
    end_idx    : Bar index where the leg ends.
    direction  : 'bullish' | 'bearish'
    leg_type   : CONTINUATION | LIQUIDITY_SEEKING
    fvgs       : List of FairValueGaps inside this leg.
    swing_breaks: Swing points whose liquidity was swept by this leg.
    high / low : Price extremes of the leg.
    """
    leg_id:       int
    start_idx:    int
    end_idx:      int
    direction:    str               # 'bullish' | 'bearish'
    leg_type:     LegType
    fvgs:         List[FairValueGap]   = field(default_factory=list)
    swing_breaks: List[SwingPoint]     = field(default_factory=list)
    high:         float = 0.0
    low:          float = 0.0

    # ------------------------------------------------------------------
    @property
    def fvg_count(self) -> int:
        return len(self.fvgs)

    @property
    def is_valid(self) -> bool:
        """A leg is valid only when it contains at least one FVG."""
        return self.fvg_count > 0

    @property
    def magnitude(self) -> float:
        return abs(self.high - self.low)

    @property
    def candle_count(self) -> int:
        return self.end_idx - self.start_idx + 1

    def __repr__(self) -> str:
        status = "VALID" if self.is_valid else "INVALID"
        return (f"Leg(id={self.leg_id}, {self.direction.upper()[:4]}, "
                f"{self.leg_type.value}, FVGs={self.fvg_count}, {status})")


@dataclass
class HTFDirection:
    """
    Higher-Timeframe Directional Bias.

    Derived from the balance of bullish vs bearish swing structure and
    the nearest active FVG relative to current price.

    Attributes
    ----------
    bias         : 'bullish' | 'bearish' | 'neutral'
    target_fvg   : Primary target FVG (if any).
    target_swing : Fallback target swing point (if no FVG target).
    target_price : Consolidated target price level.
    strength     : 0–5 confidence in the bias.
    confirmed_at : Bar index where bias was last confirmed.
    """
    bias:         str             = "neutral"
    target_fvg:   Optional[FairValueGap]  = None
    target_swing: Optional[SwingPoint]    = None
    target_price: float = 0.0
    strength:     int   = 0       # 0 = none, 5 = very strong
    confirmed_at: int   = 0

    def __repr__(self) -> str:
        tgt = "FVG" if self.target_fvg else ("Swing" if self.target_swing else "None")
        return f"HTFDir({self.bias.upper()}, tgt={tgt}, str={self.strength}/5)"


@dataclass
class Narrative:
    """
    Market Narrative: the path price is delivering from SOURCE → TARGET.

    The source is the PD array price is currently interacting with (or
    most recently departed from).  The target is the opposing PD array
    price is being delivered to.

    Attributes
    ----------
    source_fvg     : The FVG price is trading FROM (entry zone).
    source_swing   : Fallback source swing when no source FVG exists.
    source_price   : Consolidated source level.
    target_fvg     : Destination FVG.
    target_swing   : Fallback destination swing.
    target_price   : Consolidated target level.
    direction      : 'bullish' | 'bearish' (delivery direction).
    strength       : 0–5 narrative conviction score.
    parity_broken  : True when price has already broken the prior swing.
    """
    source_fvg:    Optional[FairValueGap] = None
    source_swing:  Optional[SwingPoint]   = None
    source_price:  float = 0.0

    target_fvg:    Optional[FairValueGap] = None
    target_swing:  Optional[SwingPoint]   = None
    target_price:  float = 0.0

    direction:     str  = "neutral"
    strength:      int  = 0
    parity_broken: bool = False

    @property
    def is_defined(self) -> bool:
        """Narrative is defined when both source AND target are identified."""
        return self.source_price != 0.0 and self.target_price != 0.0

    def __repr__(self) -> str:
        src = "FVG" if self.source_fvg else ("Swing" if self.source_swing else "None")
        tgt = "FVG" if self.target_fvg else ("Swing" if self.target_swing else "None")
        return f"Narrative({src} → {tgt}, dir={self.direction}, str={self.strength})"


# ---------------------------------------------------------------------------
# StructureAnalyzer
# ---------------------------------------------------------------------------

class StructureAnalyzer:
    """
    Analyses price structure to produce:
        - Order flow legs
        - HTF directional bias
        - Source-to-target narrative

    Parameters
    ----------
    df           : OHLCV dataframe (with ATR / session columns).
    detector     : PDArrayDetector instance (already run detect_all()).
    leg_window   : Bars around each FVG used to define a leg boundary.
    htf_lookback : Bars used to evaluate higher-timeframe bias.
    """

    def __init__(
        self,
        df:            pd.DataFrame,
        detector:      PDArrayDetector,
        leg_window:    int = 15,
        htf_lookback:  int = 60,
    ) -> None:
        self.df           = df.reset_index(drop=True)
        self.detector     = detector
        self.leg_window   = leg_window
        self.htf_lookback = htf_lookback

        self.legs:   List[OrderFlowLeg] = []
        self._leg_id = 0

    # ------------------------------------------------------------------
    # Leg extraction
    # ------------------------------------------------------------------

    def extract_legs(self) -> List[OrderFlowLeg]:
        """
        Build order-flow legs by grouping FVGs that share direction
        within a sliding ``leg_window``-bar window.

        Returns
        -------
        List[OrderFlowLeg]
        """
        self.legs = []
        self._leg_id = 0

        if not self.detector.fvgs:
            logger.warning("No FVGs available – cannot extract legs.")
            return self.legs

        all_fvgs = sorted(self.detector.fvgs, key=lambda f: f.index)
        processed: set = set()

        for fvg in all_fvgs:
            if fvg.index in processed:
                continue

            # ── Collect all same-direction FVGs within window ─────────
            win_start = max(0, fvg.index - self.leg_window)
            win_end   = min(len(self.df) - 1, fvg.index + self.leg_window)

            cluster = [
                f for f in all_fvgs
                if win_start <= f.index <= win_end
                and f.direction == fvg.direction
            ]

            if not cluster:
                continue

            # ── Leg price boundaries ──────────────────────────────────
            seg_slice   = self.df.iloc[win_start: win_end + 1]
            leg_high    = seg_slice["high"].max()
            leg_low     = seg_slice["low"].min()

            # ── Classify: LIQUIDITY_SEEKING if a swing was swept ──────
            swept_swings = [
                sp for sp in self.detector.swing_points
                if win_start <= sp.index <= win_end and not sp.is_active
            ]
            leg_type = (
                LegType.LIQUIDITY_SEEKING if swept_swings
                else LegType.CONTINUATION
            )

            leg = OrderFlowLeg(
                leg_id       = self._leg_id,
                start_idx    = win_start,
                end_idx      = win_end,
                direction    = fvg.direction.value,
                leg_type     = leg_type,
                fvgs         = cluster,
                swing_breaks = swept_swings,
                high         = leg_high,
                low          = leg_low,
            )

            if leg.is_valid:
                self.legs.append(leg)
                self._leg_id += 1
                for f in cluster:
                    processed.add(f.index)

        valid_count = sum(1 for l in self.legs if l.is_valid)
        logger.info("Extracted %d legs (%d valid).", len(self.legs), valid_count)
        return self.legs

    # ------------------------------------------------------------------
    # HTF direction
    # ------------------------------------------------------------------

    def identify_htf_direction(self, current_idx: Optional[int] = None) -> HTFDirection:
        """
        Determine the higher-timeframe directional bias.

        Logic:
            1. Count bullish vs bearish consecutive higher-highs /
               lower-lows inside the lookback window.
            2. Use the nearest active FVG above/below price to confirm
               the target.

        Parameters
        ----------
        current_idx : int, optional
            Index of the reference bar (default: last bar).

        Returns
        -------
        HTFDirection
        """
        if current_idx is None:
            current_idx = len(self.df) - 1

        start_idx    = max(0, current_idx - self.htf_lookback)
        seg          = self.df.iloc[start_idx: current_idx + 1]
        current_price = self.df.at[current_idx, "close"]

        # Count HH/LL progression inside lookback
        highs = seg["high"].values
        lows  = seg["low"].values
        bull_score = int(np.sum(np.diff(highs) > 0))   # higher highs
        bear_score = int(np.sum(np.diff(lows)  < 0))   # lower lows

        # Use FVGs above / below as directional magnets
        bull_fvgs = self.detector.active_fvgs(Direction.BULLISH)
        bear_fvgs = self.detector.active_fvgs(Direction.BEARISH)

        # Nearest bullish FVG BELOW current price (support)
        bull_below = [f for f in bull_fvgs if f.midpoint < current_price]
        # Nearest bearish FVG ABOVE current price (resistance)
        bear_above = [f for f in bear_fvgs if f.midpoint > current_price]

        target_bull_fvg = (min(bull_below, key=lambda f: current_price - f.midpoint)
                           if bull_below else None)
        target_bear_fvg = (min(bear_above, key=lambda f: f.midpoint - current_price)
                           if bear_above else None)

        if bull_score > bear_score:
            bias         = "bullish"
            target_fvg   = target_bear_fvg   # Price is heading UP toward bear FVG
            target_swing = self.detector.nearest_swing(current_price, "high")
            target_price = target_fvg.midpoint if target_fvg else (
                           target_swing.price if target_swing else current_price)
            strength     = min(5, 2 + (bull_score - bear_score) // 5)
        elif bear_score > bull_score:
            bias         = "bearish"
            target_fvg   = target_bull_fvg   # Price is heading DOWN toward bull FVG
            target_swing = self.detector.nearest_swing(current_price, "low")
            target_price = target_fvg.midpoint if target_fvg else (
                           target_swing.price if target_swing else current_price)
            strength     = min(5, 2 + (bear_score - bull_score) // 5)
        else:
            bias         = "neutral"
            target_fvg   = None
            target_swing = None
            target_price = current_price
            strength     = 1

        htf = HTFDirection(
            bias         = bias,
            target_fvg   = target_fvg,
            target_swing = target_swing,
            target_price = target_price,
            strength     = strength,
            confirmed_at = current_idx,
        )
        logger.info("HTF direction: %s (strength=%d/5)", bias, strength)
        return htf

    # ------------------------------------------------------------------
    # Narrative building
    # ------------------------------------------------------------------

    def build_narrative(self, current_idx: Optional[int] = None) -> Narrative:
        """
        Map the PD array price is trading FROM (source) to the next
        opposing PD array (target).

        Source selection priority: most recent active FVG → most recent
        active swing point.

        Target selection priority: nearest opposing FVG in delivery
        direction → nearest opposing swing.

        Parameters
        ----------
        current_idx : int, optional
            Reference bar index (default: last bar).

        Returns
        -------
        Narrative
        """
        if current_idx is None:
            current_idx = len(self.df) - 1

        current_price = self.df.at[current_idx, "close"]

        # ── Identify source (most recent FVG price has touched or departed from)
        recent_bull = [f for f in self.detector.fvgs
                       if f.direction == Direction.BULLISH and f.index <= current_idx]
        recent_bear = [f for f in self.detector.fvgs
                       if f.direction == Direction.BEARISH and f.index <= current_idx]

        source_fvg: Optional[FairValueGap]  = None
        target_fvg: Optional[FairValueGap]  = None
        src_swing:  Optional[SwingPoint]    = None
        tgt_swing:  Optional[SwingPoint]    = None

        # Source = most recently formed FVG nearest to current price
        all_recent_fvgs = recent_bull + recent_bear
        if all_recent_fvgs:
            source_fvg = min(all_recent_fvgs,
                             key=lambda f: (current_idx - f.index))

        # Fallback to most recent swing
        recent_swings = [sp for sp in self.detector.swing_points
                         if sp.index <= current_idx]
        if recent_swings and source_fvg is None:
            src_swing = recent_swings[-1]

        source_price = (source_fvg.midpoint if source_fvg else
                        (src_swing.price if src_swing else 0.0))

        # ── Determine delivery direction ───────────────────────────────
        if source_fvg is not None:
            # If source is bullish FVG, delivery goes UP → target bearish FVG
            # If source is bearish FVG, delivery goes DOWN → target bullish FVG
            if source_fvg.direction == Direction.BULLISH:
                delivery_dir = "bullish"
                opp_fvgs = [f for f in self.detector.active_fvgs(Direction.BEARISH)
                            if f.midpoint > current_price]
                if opp_fvgs:
                    target_fvg = min(opp_fvgs, key=lambda f: f.midpoint)
                tgt_swing = self.detector.nearest_swing(current_price, "high")
            else:
                delivery_dir = "bearish"
                opp_fvgs = [f for f in self.detector.active_fvgs(Direction.BULLISH)
                            if f.midpoint < current_price]
                if opp_fvgs:
                    target_fvg = max(opp_fvgs, key=lambda f: f.midpoint)
                tgt_swing = self.detector.nearest_swing(current_price, "low")
        else:
            delivery_dir = "neutral"

        target_price = (target_fvg.midpoint if target_fvg else
                        (tgt_swing.price if tgt_swing else 0.0))

        # ── Parity break check (has price broken a prior swing?) ───────
        parity_broken = False
        if source_fvg and target_fvg:
            parity_broken = (
                delivery_dir == "bullish" and
                self.df.at[current_idx, "high"] > source_fvg.high
            ) or (
                delivery_dir == "bearish" and
                self.df.at[current_idx, "low"] < source_fvg.low
            )

        strength = 0
        if source_fvg:  strength += 2
        if target_fvg:  strength += 2
        if parity_broken: strength += 1
        strength = min(strength, 5)

        narrative = Narrative(
            source_fvg    = source_fvg,
            source_swing  = src_swing,
            source_price  = source_price,
            target_fvg    = target_fvg,
            target_swing  = tgt_swing,
            target_price  = target_price,
            direction     = delivery_dir,
            strength      = strength,
            parity_broken = parity_broken,
        )
        logger.info("Narrative: %s", narrative)
        return narrative

    # ------------------------------------------------------------------
    # Convenience
    # ------------------------------------------------------------------

    def get_valid_legs(self) -> List[OrderFlowLeg]:
        """Return only legs with at least one FVG."""
        return [l for l in self.legs if l.is_valid]

    def get_recent_legs(self, n: int = 5) -> List[OrderFlowLeg]:
        """Return the n most recently formed valid legs."""
        valid = self.get_valid_legs()
        return valid[-n:]
