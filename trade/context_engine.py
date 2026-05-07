"""
context_engine.py  –  MMC/SMC Trading System v2
================================================
Defines and evaluates the trading context:

    USUAL    – clean path between narrative source and first opposing PD array
    UNUSUAL  – price ignores FVGs and seeks liquidity at swing points

Also builds PriceZones from PD arrays and scores path quality for
downstream entry filtering.
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple
import logging

from pd_arrays import Direction, FairValueGap, FairValueArea, SwingPoint, PDArrayDetector
from structure  import Narrative, HTFDirection

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ContextType(Enum):
    USUAL   = "usual"    # Source→target path is clean; FVGs respected
    UNUSUAL = "unusual"  # Price seeks swing liquidity, FVGs ignored
    NEUTRAL = "neutral"  # Insufficient data to classify
    INVALID = "invalid"  # No tradeable context found


# ---------------------------------------------------------------------------
# PriceZone
# ---------------------------------------------------------------------------

@dataclass
class PriceZone:
    """
    A rectangular price zone derived from a PD array.

    source_type : 'fvg' | 'fva' | 'swing'
    zone_role   : 'entry' | 'support' | 'resistance' | 'target'
    strength    : 1–5 (FVG=5, FVA=3, Swing=2)
    direction   : 'bullish' | 'bearish' | 'neutral'
    """
    zone_id:     int
    high:        float
    low:         float
    source_type: str
    zone_role:   str
    direction:   str   = "neutral"
    strength:    int   = 3
    is_active:   bool  = True

    @property
    def midpoint(self) -> float:
        return (self.high + self.low) / 2

    @property
    def width(self) -> float:
        return self.high - self.low

    def contains(self, price: float, buffer: float = 0.0) -> bool:
        """True when price is within the zone (with optional buffer)."""
        return (self.low - buffer) <= price <= (self.high + buffer)

    def __repr__(self) -> str:
        return (f"Zone({self.zone_id}, {self.source_type}/{self.zone_role}, "
                f"{self.low:.5f}–{self.high:.5f}, str={self.strength})")


# ---------------------------------------------------------------------------
# TradingContext
# ---------------------------------------------------------------------------

@dataclass
class TradingContext:
    """
    Full trading context for the current market state.

    Attributes
    ----------
    context_type       : USUAL | UNUSUAL | NEUTRAL | INVALID
    entry_zones        : Candidate entry price zones (priority-ordered).
    target_zone        : Primary delivery target.
    support_zones      : Swing-low / bullish-FVG zones.
    resistance_zones   : Swing-high / bearish-FVG zones.
    path_quality       : 0–100 score (100 = completely clean path).
    opposing_fvg_count : Number of opposing FVGs in the path.
    narrative_score    : 0–100 narrative conviction (from Narrative.strength).
    htf_aligned        : True if context direction matches HTF bias.
    """
    context_type:       ContextType
    entry_zones:        List[PriceZone]
    target_zone:        Optional[PriceZone]
    support_zones:      List[PriceZone]
    resistance_zones:   List[PriceZone]
    path_quality:       float           # 0–100
    opposing_fvg_count: int
    narrative_score:    float           # 0–100
    htf_aligned:        bool

    @property
    def is_tradeable(self) -> bool:
        """Returns True when context is strong enough to allow entries."""
        return (
            self.context_type not in (ContextType.INVALID, ContextType.NEUTRAL)
            and self.path_quality >= 40
            and len(self.entry_zones) > 0
        )

    @property
    def composite_score(self) -> float:
        """Weighted composite quality score (0–100)."""
        return (
            self.path_quality       * 0.50 +
            self.narrative_score    * 0.30 +
            (20 if self.htf_aligned else 0)
        )

    def __repr__(self) -> str:
        ok = "TRADEABLE" if self.is_tradeable else "NOT-TRADEABLE"
        return (f"Context({self.context_type.value}, {ok}, "
                f"path={self.path_quality:.0f}%, "
                f"score={self.composite_score:.0f})")


# ---------------------------------------------------------------------------
# ContextEngine
# ---------------------------------------------------------------------------

class ContextEngine:
    """
    Builds and evaluates the trading context.

    Parameters
    ----------
    df        : OHLCV dataframe.
    detector  : PDArrayDetector (detect_all already called).
    structure : StructureAnalyzer (extract_legs already called).
    atr_col   : Name of the ATR column in df.
    """

    def __init__(
        self,
        df:       pd.DataFrame,
        detector, structure,
        atr_col:  str = "atr",
    ) -> None:
        self.df        = df.reset_index(drop=True)
        self.detector  = detector
        self.structure = structure
        self.atr_col   = atr_col

        self._zones:    List[PriceZone] = []
        self._zone_ctr: int = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def build_zones(self) -> List[PriceZone]:
        """
        Build PriceZones from all active PD arrays (priority ordered).

        FVG zones  → strength 5  (FLOD)
        FVA zones  → strength 3  (OD)
        Swing zones→ strength 2  (LOD)
        """
        self._zones    = []
        self._zone_ctr = 0
        current_price  = self.df["close"].iloc[-1]
        atr            = self._current_atr()

        # ── Priority 1: FVG zones ─────────────────────────────────────
        for fvg in self.detector.active_fvgs():
            role = "support" if fvg.direction == Direction.BULLISH else "resistance"
            self._add_zone(fvg.high, fvg.low,
                           source_type="fvg", zone_role=role,
                           direction=fvg.direction.value, strength=5)

        # ── Priority 2: FVA zones ─────────────────────────────────────
        for fva in self.detector.fvas:
            if not fva.is_active:
                continue
            # Direction of FVA determined by the expansion candle's close
            exp_close = self.df.at[fva.end_index, "close"]
            exp_open  = self.df.at[fva.start_index, "open"]
            dir_str = "bullish" if exp_close > exp_open else "bearish"
            self._add_zone(fva.high, fva.low,
                           source_type="fva", zone_role="entry",
                           direction=dir_str, strength=3)

        # ── Priority 3: Swing zones ───────────────────────────────────
        # Swing zones use ATR as a padding buffer so price can 'touch' them
        swing_buf = atr * 0.25 if atr > 0 else 0.0001

        for sp in self.detector.active_swings():
            role = "support" if sp.point_type == "low" else "resistance"
            hi   = sp.price + swing_buf
            lo   = sp.price - swing_buf
            dir_str = "bullish" if sp.point_type == "low" else "bearish"
            self._add_zone(hi, lo,
                           source_type="swing", zone_role=role,
                           direction=dir_str, strength=2)

        logger.info("Built %d price zones (FVG/FVA/Swing).", len(self._zones))
        return list(self._zones)

    # ------------------------------------------------------------------
    def evaluate_context(
        self,
        narrative:   Narrative,
        htf:         HTFDirection,
        current_idx: Optional[int] = None,
    ) -> TradingContext:
        """
        Evaluate the current trading context and return a TradingContext.

        Decision tree:
            1. Attempt USUAL context (clean FVG → FVG delivery path).
            2. If path is blocked/dirty, check UNUSUAL (swing liquidity hunt).
            3. Return NEUTRAL / INVALID as fallback.

        Parameters
        ----------
        narrative   : Narrative object (source → target).
        htf         : HTFDirection object.
        current_idx : Reference bar (default last).

        Returns
        -------
        TradingContext
        """
        if current_idx is None:
            current_idx = len(self.df) - 1

        if not narrative.is_defined:
            return self._invalid_context()

        # ── Try USUAL context ─────────────────────────────────────────
        usual = self._define_usual_context(narrative, htf, current_idx)
        if usual.is_tradeable:
            return usual

        # ── Try UNUSUAL context ───────────────────────────────────────
        unusual = self._define_unusual_context(narrative, htf, current_idx)
        if unusual.is_tradeable:
            return unusual

        return self._invalid_context()

    # ------------------------------------------------------------------
    def get_zone_at_price(
        self, price: float,
        source_type: Optional[str] = None,
        min_strength: int = 1,
    ) -> Optional[PriceZone]:
        """Return the highest-strength zone containing ``price``."""
        candidates = [
            z for z in self._zones
            if z.contains(price)
            and z.is_active
            and z.strength >= min_strength
            and (source_type is None or z.source_type == source_type)
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda z: z.strength)

    def nearest_entry_zone(self, price: float) -> Optional[PriceZone]:
        """Return the nearest active entry zone."""
        pool = [z for z in self._zones if z.zone_role == "entry" and z.is_active]
        if not pool:
            return None
        return min(pool, key=lambda z: abs(z.midpoint - price))

    # ------------------------------------------------------------------
    # Private: context builders
    # ------------------------------------------------------------------

    def _define_usual_context(
        self,
        narrative:   Narrative,
        htf:         HTFDirection,
        current_idx: int,
    ) -> TradingContext:
        """
        USUAL context: area between narrative source and first opposing
        PD array with NO major opposing zones blocking the path.
        """
        src  = narrative.source_price
        tgt  = narrative.target_price
        lo   = min(src, tgt)
        hi   = max(src, tgt)

        path_quality, opp_count = self._score_path(src, tgt, current_idx)

        # Entry zones = active FVG zones within delivery corridor
        entry_zones = [
            z for z in self._zones
            if z.source_type == "fvg"
            and z.is_active
            and lo <= z.midpoint <= hi
            and z.direction == narrative.direction
        ]

        # Classify as USUAL only when path is sufficiently clean
        ctx_type = ContextType.USUAL if opp_count <= 1 else ContextType.NEUTRAL

        # Target zone from narrative target FVG
        target_zone = None
        if narrative.target_fvg:
            target_zone = PriceZone(
                zone_id     = self._zone_ctr,
                high        = narrative.target_fvg.high,
                low         = narrative.target_fvg.low,
                source_type = "fvg",
                zone_role   = "target",
                direction   = narrative.target_fvg.direction.value,
                strength    = 5,
            )
            self._zone_ctr += 1

        htf_aligned = (htf.bias == narrative.direction)

        ctx = TradingContext(
            context_type       = ctx_type,
            entry_zones        = sorted(entry_zones, key=lambda z: -z.strength),
            target_zone        = target_zone,
            support_zones      = [z for z in self._zones if z.zone_role == "support"],
            resistance_zones   = [z for z in self._zones if z.zone_role == "resistance"],
            path_quality       = path_quality,
            opposing_fvg_count = opp_count,
            narrative_score    = narrative.strength * 20.0,   # 0–100
            htf_aligned        = htf_aligned,
        )
        logger.info("Usual context: %s", ctx)
        return ctx

    # ------------------------------------------------------------------
    def _define_unusual_context(
        self,
        narrative:   Narrative,
        htf:         HTFDirection,
        current_idx: int,
    ) -> TradingContext:
        """
        UNUSUAL context: price ignores FVGs and hunts swing liquidity.

        Entry zones are still the FVG zones (price may yet react from
        them), but the primary target becomes the nearest opposing swing.
        """
        current_price = self.df.at[current_idx, "close"]

        # Target: nearest opposing swing liquidity
        if narrative.direction == "bullish":
            swing_tgt = self.detector.nearest_swing(current_price, "high")
        else:
            swing_tgt = self.detector.nearest_swing(current_price, "low")

        if swing_tgt is None:
            return self._invalid_context()

        atr = self._current_atr()
        buf = atr * 0.25 if atr > 0 else 0.0001
        target_zone = PriceZone(
            zone_id     = self._zone_ctr,
            high        = swing_tgt.price + buf,
            low         = swing_tgt.price - buf,
            source_type = "swing",
            zone_role   = "target",
            direction   = narrative.direction,
            strength    = 2,
        )
        self._zone_ctr += 1

        entry_zones = [z for z in self._zones
                       if z.source_type == "fvg" and z.is_active]

        htf_aligned = htf.bias == narrative.direction

        ctx = TradingContext(
            context_type       = ContextType.UNUSUAL,
            entry_zones        = sorted(entry_zones, key=lambda z: -z.strength),
            target_zone        = target_zone,
            support_zones      = [z for z in self._zones if z.zone_role == "support"],
            resistance_zones   = [z for z in self._zones if z.zone_role == "resistance"],
            path_quality       = 55.0,          # Unusual context = lower quality
            opposing_fvg_count = 0,
            narrative_score    = narrative.strength * 12.0,
            htf_aligned        = htf_aligned,
        )
        logger.info("Unusual context: %s", ctx)
        return ctx

    # ------------------------------------------------------------------
    # Private: path scoring
    # ------------------------------------------------------------------

    def _score_path(
        self,
        src_price:   float,
        tgt_price:   float,
        current_idx: int,
    ) -> Tuple[float, int]:
        """
        Count opposing active FVGs in the delivery corridor and derive
        a quality score.

        Returns
        -------
        (quality_score: float 0–100, opposing_count: int)
        """
        lo = min(src_price, tgt_price)
        hi = max(src_price, tgt_price)

        delivery_dir = "bullish" if tgt_price > src_price else "bearish"

        opp_count = 0
        for fvg in self.detector.active_fvgs():
            if lo <= fvg.midpoint <= hi:
                # An opposing FVG is one that faces against delivery direction
                if delivery_dir == "bullish" and fvg.direction == Direction.BEARISH:
                    opp_count += 1
                elif delivery_dir == "bearish" and fvg.direction == Direction.BULLISH:
                    opp_count += 1

        quality = max(0.0, 100.0 - opp_count * 20.0)
        return quality, opp_count

    # ------------------------------------------------------------------
    # Private: helpers
    # ------------------------------------------------------------------

    def _add_zone(
        self,
        high: float, low: float,
        source_type: str, zone_role: str,
        direction: str = "neutral", strength: int = 3,
    ) -> PriceZone:
        z = PriceZone(
            zone_id     = self._zone_ctr,
            high        = high,
            low         = low,
            source_type = source_type,
            zone_role   = zone_role,
            direction   = direction,
            strength    = strength,
        )
        self._zones.append(z)
        self._zone_ctr += 1
        return z

    def _current_atr(self) -> float:
        if self.atr_col in self.df.columns:
            val = self.df[self.atr_col].iloc[-1]
            return float(val) if not np.isnan(val) else 0.0
        return 0.0

    def _invalid_context(self) -> TradingContext:
        return TradingContext(
            context_type       = ContextType.INVALID,
            entry_zones        = [],
            target_zone        = None,
            support_zones      = [],
            resistance_zones   = [],
            path_quality       = 0.0,
            opposing_fvg_count = 0,
            narrative_score    = 0.0,
            htf_aligned        = False,
        )
