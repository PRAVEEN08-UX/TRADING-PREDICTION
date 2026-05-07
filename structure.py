"""
Structure Module - Defines core trading structures

Implements:
1. Order Flow Legs - defined by FVG presence
2. Direction vs Narrative - HTF bias and source/target mapping
3. Trade Setups - combining all structural elements
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class LegType(Enum):
    """Classification of order flow legs."""
    CONTINUATION = 'continuation'      # Respects FVG
    LIQUIDITY_SEEKING = 'liquidity_seeking'  # Breaks swing, ignores FVG


class MarketContext(Enum):
    """Market context classification."""
    USUAL = 'usual'          # Between narrative source and first opposing PD array
    UNUSUAL = 'unusual'      # Ignores FVG, seeks liquidity at swings


@dataclass
class OrderFlowLeg:
    """
    Represents an order flow leg.
    
    A leg MUST contain at least one FVG to be valid.
    Classified as continuation (respects FVG) or liquidity-seeking (breaks swing).
    """
    leg_id: int
    start_index: int
    end_index: int
    leg_type: LegType
    direction: str  # 'up' or 'down'
    fvg_count: int
    swing_breaks: int
    fvgs: list = field(default_factory=list)  # FairValueGap objects
    swing_points: list = field(default_factory=list)  # SwingPoint objects
    high: float = 0.0
    low: float = 0.0
    
    @property
    def is_valid(self) -> bool:
        """A leg is valid only if it contains at least one FVG."""
        return self.fvg_count > 0
    
    @property
    def magnitude(self) -> float:
        """Return the leg magnitude (high - low)."""
        return abs(self.high - self.low)
    
    def __repr__(self):
        valid_status = "VALID" if self.is_valid else "INVALID"
        return (f"Leg({self.leg_id}, {self.leg_type.value}, {self.direction.upper()}, "
                f"FVGs={self.fvg_count}, {valid_status})")


@dataclass
class HTFDirection:
    """
    Higher Timeframe Direction/Bias.
    
    Identifies the HTF target PD array (FVG or swing).
    """
    bias: str  # 'bullish', 'bearish', 'neutral'
    target_fvg: Optional[object] = None  # FairValueGap object
    target_swing: Optional[object] = None  # SwingPoint object
    target_price: float = 0.0
    confirmation_index: int = 0  # Bar where direction was confirmed
    strength: int = 0  # 1-5 scale
    
    def __repr__(self):
        target = "FVG" if self.target_fvg else "Swing" if self.target_swing else "None"
        return f"HTFDir({self.bias.upper()}, target={target}, strength={self.strength}/5)"


@dataclass
class Narrative:
    """
    Market Narrative - source to target delivery.
    
    Maps the PD array price is trading FROM (source) to
    the target PD array (destination).
    """
    source_fvg: Optional[object] = None  # Source FVG
    source_swing: Optional[object] = None  # Source swing point
    source_price: float = 0.0
    
    target_fvg: Optional[object] = None  # Target FVG
    target_swing: Optional[object] = None  # Target swing point
    target_price: float = 0.0
    
    narrative_strength: int = 0  # 1-5 scale
    parity_break: bool = False  # Did price break parity?
    
    def __repr__(self):
        source_type = "FVG" if self.source_fvg else "Swing" if self.source_swing else "None"
        target_type = "FVG" if self.target_fvg else "Swing" if self.target_swing else "None"
        return f"Narrative({source_type} → {target_type}, strength={self.narrative_strength})"


@dataclass
class TradeSetup:
    """
    Complete trade setup combining all structural elements.
    
    Attributes:
        setup_id: Unique setup identifier
        bar_index: Bar where setup formed
        direction: 'up' or 'down'
        leg: Order flow leg
        htf_direction: Higher timeframe bias
        narrative: Source to target mapping
        context: Market context (usual/unusual)
        entry_price: Calculated entry level
        stop_loss: Stop loss level
        take_profit: Take profit level
        risk_reward_ratio: RR ratio
        quality_score: 0-100 score for trade quality
    """
    setup_id: int
    bar_index: int
    direction: str
    leg: OrderFlowLeg
    htf_direction: HTFDirection
    narrative: Narrative
    context: MarketContext
    entry_price: float
    stop_loss: float
    take_profit: float
    quality_score: float = 0.0
    entry_type: str = 'unknown'  # 'sharp_turn' or 'ltf_order_flow'
    timestamp: Optional[datetime] = None
    
    @property
    def risk_reward_ratio(self) -> float:
        """Calculate risk/reward ratio."""
        risk = abs(self.entry_price - self.stop_loss)
        reward = abs(self.take_profit - self.entry_price)
        if risk == 0:
            return 0
        return reward / risk
    
    @property
    def risk_pips(self) -> float:
        """Risk in pips."""
        return abs(self.entry_price - self.stop_loss)
    
    @property
    def reward_pips(self) -> float:
        """Reward in pips."""
        return abs(self.take_profit - self.entry_price)
    
    def __repr__(self):
        return (f"Setup({self.setup_id}, {self.direction.upper()}, "
                f"RR={self.risk_reward_ratio:.2f}, score={self.quality_score:.1f})")


class StructureAnalyzer:
    """
    Analyzes market structure and extracts trading setups.
    """
    
    def __init__(self, df: pd.DataFrame, pd_arrays_obj):
        """
        Initialize StructureAnalyzer.
        
        Args:
            df: DataFrame with OHLC data
            pd_arrays_obj: PD_Arrays object with detected arrays
        """
        self.df = df
        self.pd_arrays = pd_arrays_obj
        self.legs: List[OrderFlowLeg] = []
        self.setups: List[TradeSetup] = []
        self.leg_counter = 0
        self.setup_counter = 0
    
    def extract_legs(self, min_candles: int = 3) -> List[OrderFlowLeg]:
        """
        Extract order flow legs from price action.
        
        A leg must contain at least one FVG to be valid.
        
        Args:
            min_candles: Minimum candles to form a leg
            
        Returns:
            List of OrderFlowLeg objects
        """
        self.legs = []
        
        if not self.pd_arrays.fvgs:
            logger.warning("No FVGs detected. Cannot extract legs.")
            return self.legs
        
        # Group FVGs by direction to identify legs
        bullish_fvgs = [f for f in self.pd_arrays.fvgs if f.direction.value == 'bullish']
        bearish_fvgs = [f for f in self.pd_arrays.fvgs if f.direction.value == 'bearish']
        
        processed_indices = set()
        
        for fvg in sorted(self.pd_arrays.fvgs, key=lambda x: x.index):
            if fvg.index in processed_indices:
                continue
            
            # Find leg boundaries around this FVG
            leg_start = max(0, fvg.index - 10)
            leg_end = min(len(self.df) - 1, fvg.index + 10)
            
            segment_fvgs = [f for f in self.pd_arrays.fvgs 
                           if leg_start <= f.index <= leg_end]
            
            if not segment_fvgs:
                continue
            
            leg_high = self.df.iloc[leg_start:leg_end+1]['high'].max()
            leg_low = self.df.iloc[leg_start:leg_end+1]['low'].min()
            
            # Determine leg direction based on FVGs
            direction = fvg.direction.value
            
            # Classify leg type
            swing_breaks = len([sp for sp in self.pd_arrays.swing_points 
                               if leg_start <= sp.index <= leg_end])
            
            if swing_breaks > 0:
                leg_type = LegType.LIQUIDITY_SEEKING
            else:
                leg_type = LegType.CONTINUATION
            
            leg = OrderFlowLeg(
                leg_id=self.leg_counter,
                start_index=leg_start,
                end_index=leg_end,
                leg_type=leg_type,
                direction=direction,
                fvg_count=len(segment_fvgs),
                swing_breaks=swing_breaks,
                fvgs=segment_fvgs,
                high=leg_high,
                low=leg_low
            )
            
            if leg.is_valid:
                self.legs.append(leg)
                self.leg_counter += 1
                processed_indices.update(f.index for f in segment_fvgs)
        
        logger.info(f"Extracted {len(self.legs)} legs ({len([l for l in self.legs if l.is_valid])} valid)")
        return self.legs
    
    def identify_htf_direction(self, lookback: int = 50) -> HTFDirection:
        """
        Identify higher timeframe direction and target.
        
        Args:
            lookback: Lookback period for direction analysis
            
        Returns:
            HTFDirection object
        """
        current_idx = len(self.df) - 1
        segment = self.df.iloc[max(0, current_idx - lookback):current_idx + 1]
        
        segment_high = segment['high'].max()
        segment_low = segment['low'].min()
        current_price = self.df.iloc[current_idx]['close']
        
        # Find nearest FVGs
        bullish_fvgs = [f for f in self.pd_arrays.fvgs 
                       if f.direction.value == 'bullish' and f.is_active]
        bearish_fvgs = [f for f in self.pd_arrays.fvgs 
                       if f.direction.value == 'bearish' and f.is_active]
        
        # Determine bias based on proximity to targets
        bullish_distance = min([abs(f.midpoint - current_price) for f in bullish_fvgs], 
                              default=float('inf'))
        bearish_distance = min([abs(f.midpoint - current_price) for f in bearish_fvgs], 
                              default=float('inf'))
        
        if bullish_distance < bearish_distance and bullish_fvgs:
            bias = 'bullish'
            target = min(bullish_fvgs, key=lambda x: abs(x.midpoint - current_price))
            strength = 4 if current_price > segment_low else 3
        elif bearish_distance < bullish_distance and bearish_fvgs:
            bias = 'bearish'
            target = min(bearish_fvgs, key=lambda x: abs(x.midpoint - current_price))
            strength = 4 if current_price < segment_high else 3
        else:
            bias = 'neutral'
            target = None
            strength = 2
        
        direction = HTFDirection(
            bias=bias,
            target_fvg=target if bias != 'neutral' else None,
            target_price=target.midpoint if target else current_price,
            confirmation_index=current_idx,
            strength=strength
        )
        
        return direction
    
    def build_narrative(self, current_index: int) -> Narrative:
        """
        Build market narrative (source to target).
        
        Args:
            current_index: Current bar index
            
        Returns:
            Narrative object
        """
        # Find most recent FVG as source
        recent_fvgs = [f for f in self.pd_arrays.fvgs 
                      if f.index <= current_index]
        
        if not recent_fvgs:
            return Narrative()
        
        source_fvg = recent_fvgs[-1]
        
        # Find next target FVG
        future_fvgs = [f for f in self.pd_arrays.fvgs 
                      if f.index > current_index and f.direction != source_fvg.direction]
        
        target_fvg = future_fvgs[0] if future_fvgs else None
        
        # Check parity break
        parity_break = False
        if source_fvg and target_fvg:
            if source_fvg.direction.value == 'bullish':
                parity_break = self.df.iloc[current_index]['high'] > source_fvg.high
            else:
                parity_break = self.df.iloc[current_index]['low'] < source_fvg.low
        
        narrative_strength = 4 if target_fvg else 2
        
        narrative = Narrative(
            source_fvg=source_fvg,
            source_price=source_fvg.midpoint if source_fvg else 0,
            target_fvg=target_fvg,
            target_price=target_fvg.midpoint if target_fvg else 0,
            narrative_strength=narrative_strength,
            parity_break=parity_break
        )
        
        return narrative
    
    def identify_context(self, narrative: Narrative, 
                        current_price: float) -> MarketContext:
        """
        Identify market context (usual vs unusual).
        
        Usual: Area between narrative source and first opposing PD array
        Unusual: Price ignores FVG and seeks liquidity at swings
        
        Args:
            narrative: Narrative object
            current_price: Current price level
            
        Returns:
            MarketContext enum
        """
        if not narrative.source_price:
            return MarketContext.USUAL
        
        # Check if price is in usual context
        # (between source and target without major breaks)
        major_breaks = len([f for f in self.pd_arrays.fvgs 
                           if narrative.source_price < f.midpoint < narrative.target_price
                           and f.direction != narrative.source_fvg.direction])
        
        if major_breaks == 0:
            return MarketContext.USUAL
        else:
            return MarketContext.UNUSUAL
