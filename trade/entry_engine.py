"""
entry_engine.py  –  MMC/SMC Trading System v2
=============================================
Implements two distinct entry types:

    1. Sharp Turn       – Price enters an FVG and immediately rejects.
    2. LTF Order Flow   – A lower-timeframe leg forms with an FVG;
                          enter on retracement.

Filters applied: Session (London/NY only), Volatility (current ATR > avg).
"""

import pandas as pd
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional
import logging

from pd_arrays import Direction, FairValueGap
from structure import OrderFlowLeg
from context_engine import TradingContext

logger = logging.getLogger(__name__)


class EntryType(Enum):
    SHARP_TURN     = "sharp_turn"
    LTF_ORDER_FLOW = "ltf_order_flow"


@dataclass
class TradeSignal:
    signal_id:    int
    bar_index:    int
    timestamp:    pd.Timestamp
    entry_type:   EntryType
    direction:    str
    entry_price:  float
    stop_loss:    float
    take_profit:  float
    risk_reward:  float
    confidence:   float
    
    passes_time:  bool = False
    passes_vol:   bool = False
    is_valid:     bool = False
    details:      dict = field(default_factory=dict)

    def __repr__(self) -> str:
        v = "VALID" if self.is_valid else "INVALID"
        return (f"Signal({self.signal_id}, {self.direction.upper()}, {self.entry_type.value}, "
                f"RR={self.risk_reward:.2f}, conf={self.confidence:.0f}, {v})")


class EntryEngine:
    def __init__(self, df: pd.DataFrame, detector, structure, context_engine):
        self.df = df
        self.detector = detector
        self.structure = structure
        self.context_engine = context_engine
        
        self.min_rr = 1.5
        self.min_confidence = 60.0
        self.signal_counter = 0

    def generate_signals(self, ctx: TradingContext, current_idx: Optional[int] = None) -> List[TradeSignal]:
        if current_idx is None:
            current_idx = len(self.df) - 1
            
        signals = []
        if not ctx.is_tradeable:
            return signals

        # Try Sharp Turn
        for fvg in self.detector.active_fvgs():
            sig = self._detect_sharp_turn(current_idx, fvg, ctx)
            if sig: signals.append(sig)

        # Try LTF Order Flow
        valid_legs = self.structure.get_recent_legs(3)
        for leg in valid_legs:
            sig = self._detect_ltf_order_flow(current_idx, leg, ctx)
            if sig: signals.append(sig)

        # Apply filters
        for sig in signals:
            sig.passes_time = self._check_session(sig.bar_index)
            sig.passes_vol  = self._check_volatility(sig.bar_index)
            sig.is_valid    = (sig.passes_time and sig.passes_vol and 
                               sig.confidence >= self.min_confidence and 
                               sig.risk_reward >= self.min_rr)

        logger.info("Generated %d signals (%d valid).", len(signals), sum(1 for s in signals if s.is_valid))
        return signals

    def _detect_sharp_turn(self, idx: int, fvg: FairValueGap, ctx: TradingContext) -> Optional[TradeSignal]:
        if idx < 2: return None
        prev_candle = self.df.iloc[idx - 1]
        curr_candle = self.df.iloc[idx]
        
        # Determine target
        target = ctx.target_zone.midpoint if ctx.target_zone else (curr_candle["close"] * 1.01 if fvg.direction == Direction.BULLISH else curr_candle["close"] * 0.99)
        
        if fvg.direction == Direction.BULLISH:
            if prev_candle["low"] <= fvg.low and curr_candle["close"] > fvg.midpoint:
                entry = fvg.low + (fvg.size * 0.5)
                sl = fvg.low - (fvg.size * 0.2)
                rr = abs(target - entry) / abs(entry - sl) if abs(entry - sl) > 0 else 0
                return self._build_signal(idx, curr_candle["timestamp"], EntryType.SHARP_TURN, "bullish", entry, sl, target, rr, 75.0)
                
        elif fvg.direction == Direction.BEARISH:
            if prev_candle["high"] >= fvg.high and curr_candle["close"] < fvg.midpoint:
                entry = fvg.high - (fvg.size * 0.5)
                sl = fvg.high + (fvg.size * 0.2)
                rr = abs(target - entry) / abs(entry - sl) if abs(entry - sl) > 0 else 0
                return self._build_signal(idx, curr_candle["timestamp"], EntryType.SHARP_TURN, "bearish", entry, sl, target, rr, 75.0)
                
        return None

    def _detect_ltf_order_flow(self, idx: int, leg: OrderFlowLeg, ctx: TradingContext) -> Optional[TradeSignal]:
        if not leg.fvgs: return None
        fvg = leg.fvgs[-1] # most recent FVG in leg
        curr_candle = self.df.iloc[idx]
        
        target = ctx.target_zone.midpoint if ctx.target_zone else (curr_candle["close"] * 1.01 if leg.direction == "bullish" else curr_candle["close"] * 0.99)
        
        if leg.direction == "bullish":
            if curr_candle["low"] <= fvg.high and curr_candle["close"] > fvg.midpoint:
                entry = fvg.midpoint
                sl = fvg.low - (fvg.size * 0.2)
                rr = abs(target - entry) / abs(entry - sl) if abs(entry - sl) > 0 else 0
                return self._build_signal(idx, curr_candle["timestamp"], EntryType.LTF_ORDER_FLOW, "bullish", entry, sl, target, rr, 65.0)
        else:
            if curr_candle["high"] >= fvg.low and curr_candle["close"] < fvg.midpoint:
                entry = fvg.midpoint
                sl = fvg.high + (fvg.size * 0.2)
                rr = abs(target - entry) / abs(entry - sl) if abs(entry - sl) > 0 else 0
                return self._build_signal(idx, curr_candle["timestamp"], EntryType.LTF_ORDER_FLOW, "bearish", entry, sl, target, rr, 65.0)
        return None

    def _build_signal(self, idx, ts, etype, d, entry, sl, tp, rr, conf) -> TradeSignal:
        s = TradeSignal(self.signal_counter, idx, ts, etype, d, entry, sl, tp, rr, conf)
        self.signal_counter += 1
        return s

    def _check_session(self, idx: int) -> bool:
        if "session" not in self.df.columns: return True
        sess = self.df.at[idx, "session"]
        return sess in ["London", "New_York", "Overlap"]

    def _check_volatility(self, idx: int) -> bool:
        if "atr" not in self.df.columns or "atr_avg" not in self.df.columns: return True
        atr = self.df.at[idx, "atr"]
        avg = self.df.at[idx, "atr_avg"]
        if pd.isna(atr) or pd.isna(avg) or avg == 0: return True
        return atr >= avg
