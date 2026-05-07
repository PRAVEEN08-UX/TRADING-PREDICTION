"""
PD Arrays Module - Implements Smart Money Concepts (SMC) PD Array detection

This module identifies:
1. Fair Value Gaps (FVG) - First Line of Defense (FLOD)
2. Fair Value Areas (FVA) - Overlapping Defense (OD)
3. Swing Points - Last Line of Defense (LOD)

PD Array hierarchy: FVG > FVA > Swing Points
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from enum import Enum
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class Direction(Enum):
    """Direction of market movement."""
    BULLISH = 'bullish'
    BEARISH = 'bearish'
    NEUTRAL = 'neutral'


@dataclass
class FairValueGap:
    """
    Represents a Fair Value Gap (FVG) - First Line of Defense.
    
    Attributes:
        index: Candle index where FVG forms
        high: High price of the gap
        low: Low price of the gap
        midpoint: Midpoint of gap (potential target)
        direction: Direction (BULLISH or BEARISH)
        is_active: Whether gap is still unfilled
        size: Gap size (high - low)
        fill_index: Index where gap was filled (if applicable)
    """
    index: int
    high: float
    low: float
    midpoint: float
    direction: Direction
    is_active: bool
    size: float
    fill_index: Optional[int] = None
    
    def __repr__(self):
        status = "ACTIVE" if self.is_active else "FILLED"
        return f"FVG({self.direction.value.upper()}, {status}, size={self.size:.4f}, idx={self.index})"


@dataclass
class FairValueArea:
    """
    Represents a Fair Value Area (FVA) - Overlapping Defense.
    
    Defined as consolidation ranges before displacement,
    identified using ATR-based contraction logic.
    """
    start_index: int
    end_index: int
    high: float
    low: float
    midpoint: float
    atr_factor: float  # Contraction ratio
    is_active: bool
    
    @property
    def width(self) -> float:
        return self.high - self.low
    
    def __repr__(self):
        status = "ACTIVE" if self.is_active else "FILLED"
        return f"FVA({status}, width={self.width:.4f}, idx={self.start_index}-{self.end_index})"


@dataclass
class SwingPoint:
    """
    Represents a Swing Point - Last Line of Defense.
    
    Identified using fractal logic (3-candle pattern).
    """
    index: int
    price: float
    point_type: str  # 'high' or 'low'
    strength: int  # Number of bars confirming fractal
    is_active: bool
    
    def __repr__(self):
        return f"Swing({self.point_type.upper()}, price={self.price:.4f}, strength={self.strength})"


class PD_Arrays:
    """
    Detects and manages PD Arrays (Fair Value Gaps, Fair Value Areas, Swing Points).
    """
    
    def __init__(self, df: pd.DataFrame, atr_column: str = 'atr', 
                 min_gap_atr_ratio: float = 0.5, lookback_fva: int = 20):
        """
        Initialize PD_Arrays detector.
        
        Args:
            df: DataFrame with OHLC data and ATR
            atr_column: Name of ATR column
            min_gap_atr_ratio: Minimum gap size relative to ATR
            lookback_fva: Lookback period for FVA detection
        """
        self.df = df.copy()
        self.atr_column = atr_column
        self.min_gap_atr_ratio = min_gap_atr_ratio
        self.lookback_fva = lookback_fva
        
        self.fvgs: List[FairValueGap] = []
        self.fvas: List[FairValueArea] = []
        self.swing_points: List[SwingPoint] = []
        
    def detect_fvgs(self) -> List[FairValueGap]:
        """
        Detect Fair Value Gaps (FVG).
        
        Bullish FVG: low[n] > high[n-2]
        Bearish FVG: high[n] < low[n-2]
        
        Returns:
            List of FairValueGap objects
        """
        self.fvgs = []
        
        for i in range(2, len(self.df)):
            current_low = self.df.iloc[i]['low']
            current_high = self.df.iloc[i]['high']
            prev2_high = self.df.iloc[i-2]['high']
            prev2_low = self.df.iloc[i-2]['low']
            
            # Get minimum gap size threshold
            atr = self.df.iloc[i].get(self.atr_column, 0)
            min_gap = atr * self.min_gap_atr_ratio if atr > 0 else 0
            
            # Bullish FVG: current low > previous 2 bars high
            if current_low > prev2_high:
                gap_size = current_low - prev2_high
                if gap_size >= min_gap:
                    fvg = FairValueGap(
                        index=i,
                        high=current_low,
                        low=prev2_high,
                        midpoint=(current_low + prev2_high) / 2,
                        direction=Direction.BULLISH,
                        is_active=True,
                        size=gap_size
                    )
                    self.fvgs.append(fvg)
            
            # Bearish FVG: current high < previous 2 bars low
            elif current_high < prev2_low:
                gap_size = prev2_low - current_high
                if gap_size >= min_gap:
                    fvg = FairValueGap(
                        index=i,
                        high=prev2_low,
                        low=current_high,
                        midpoint=(prev2_low + current_high) / 2,
                        direction=Direction.BEARISH,
                        is_active=True,
                        size=gap_size
                    )
                    self.fvgs.append(fvg)
        
        logger.info(f"Detected {len(self.fvgs)} FVGs")
        return self.fvgs
    
    def detect_fvas(self) -> List[FairValueArea]:
        """
        Detect Fair Value Areas (FVA) using ATR-based contraction logic.
        
        FVA = consolidation ranges before displacement
        Identified by low ATR (contraction) followed by expansion.
        
        Returns:
            List of FairValueArea objects
        """
        self.fvas = []
        
        if self.atr_column not in self.df.columns:
            logger.warning("ATR column not found. Skipping FVA detection.")
            return self.fvas
        
        # Calculate rolling ATR average
        rolling_atr_mean = self.df[self.atr_column].rolling(window=self.lookback_fva).mean()
        
        fva_start = None
        
        for i in range(self.lookback_fva, len(self.df)):
            current_atr = self.df.iloc[i][self.atr_column]
            atr_avg = rolling_atr_mean.iloc[i]
            
            # Contraction detected (low ATR)
            if current_atr < atr_avg * 0.8 and fva_start is None:
                fva_start = i
            
            # Expansion detected (high ATR) - mark end of consolidation
            elif current_atr > atr_avg * 1.2 and fva_start is not None:
                fva_end = i
                
                # Calculate FVA boundaries
                segment = self.df.iloc[fva_start:fva_end+1]
                high = segment['high'].max()
                low = segment['low'].min()
                
                if high > low:  # Valid FVA
                    fva = FairValueArea(
                        start_index=fva_start,
                        end_index=fva_end,
                        high=high,
                        low=low,
                        midpoint=(high + low) / 2,
                        atr_factor=current_atr / atr_avg,
                        is_active=True
                    )
                    self.fvas.append(fva)
                
                fva_start = None
        
        logger.info(f"Detected {len(self.fvas)} FVAs")
        return self.fvas
    
    def detect_swing_points(self, fractal_lookback: int = 2) -> List[SwingPoint]:
        """
        Detect Swing Points using fractal logic (3-candle pattern).
        
        Swing High: candle is higher than lookback bars on both sides
        Swing Low: candle is lower than lookback bars on both sides
        
        Args:
            fractal_lookback: Number of bars to check on each side (default: 2)
            
        Returns:
            List of SwingPoint objects
        """
        self.swing_points = []
        
        for i in range(fractal_lookback, len(self.df) - fractal_lookback):
            current_high = self.df.iloc[i]['high']
            current_low = self.df.iloc[i]['low']
            
            # Check swing high (fractal)
            is_swing_high = all(
                self.df.iloc[i-j]['high'] <= current_high 
                for j in range(1, fractal_lookback + 1)
            ) and all(
                self.df.iloc[i+j]['high'] <= current_high 
                for j in range(1, fractal_lookback + 1)
            )
            
            # Check swing low (fractal)
            is_swing_low = all(
                self.df.iloc[i-j]['low'] >= current_low 
                for j in range(1, fractal_lookback + 1)
            ) and all(
                self.df.iloc[i+j]['low'] >= current_low 
                for j in range(1, fractal_lookback + 1)
            )
            
            if is_swing_high:
                strength = fractal_lookback
                swing = SwingPoint(
                    index=i,
                    price=current_high,
                    point_type='high',
                    strength=strength,
                    is_active=True
                )
                self.swing_points.append(swing)
            
            if is_swing_low:
                strength = fractal_lookback
                swing = SwingPoint(
                    index=i,
                    price=current_low,
                    point_type='low',
                    strength=strength,
                    is_active=True
                )
                self.swing_points.append(swing)
        
        logger.info(f"Detected {len(self.swing_points)} Swing Points")
        return self.swing_points
    
    def update_fvg_fills(self) -> None:
        """
        Update FVG active status based on price fills.
        An FVG is no longer active once price fills the entire gap.
        """
        for fvg in self.fvgs:
            if not fvg.is_active:
                continue
            
            # Check if gap has been filled after its formation
            for i in range(fvg.index + 1, len(self.df)):
                candle = self.df.iloc[i]
                
                # Bullish FVG filled if price goes below low
                if fvg.direction == Direction.BULLISH:
                    if candle['low'] < fvg.low:
                        fvg.is_active = False
                        fvg.fill_index = i
                        break
                
                # Bearish FVG filled if price goes above high
                else:
                    if candle['high'] > fvg.high:
                        fvg.is_active = False
                        fvg.fill_index = i
                        break
    
    def get_active_fvgs(self, max_lookback: Optional[int] = None) -> List[FairValueGap]:
        """
        Get active (unfilled) FVGs.
        
        Args:
            max_lookback: Only return FVGs from last N bars (optional)
            
        Returns:
            List of active FairValueGap objects
        """
        active = [fvg for fvg in self.fvgs if fvg.is_active]
        
        if max_lookback:
            current_idx = len(self.df) - 1
            active = [f for f in active if current_idx - f.index <= max_lookback]
        
        return active
    
    def get_nearest_fvg(self, direction: Direction, 
                       current_price: float) -> Optional[FairValueGap]:
        """
        Get nearest FVG in given direction.
        
        Args:
            direction: BULLISH or BEARISH
            current_price: Current price level
            
        Returns:
            Nearest FairValueGap or None
        """
        relevant = [fvg for fvg in self.get_active_fvgs() 
                   if fvg.direction == direction]
        
        if not relevant:
            return None
        
        # Sort by distance to current price
        if direction == Direction.BULLISH:
            relevant.sort(key=lambda x: abs(x.midpoint - current_price))
        else:
            relevant.sort(key=lambda x: abs(x.midpoint - current_price))
        
        return relevant[0]
    
    def get_pd_array_hierarchy(self) -> dict:
        """
        Get summary of all PD Arrays organized by priority.
        
        Priority: FVG > FVA > Swing Points
        
        Returns:
            Dictionary with organized PD arrays
        """
        return {
            'fvg': self.get_active_fvgs(),
            'fva': [fva for fva in self.fvas if fva.is_active],
            'swing_points': [sp for sp in self.swing_points if sp.is_active]
        }
    
    def detect_all(self) -> dict:
        """
        Run all PD Array detection methods.
        
        Returns:
            Dictionary with all detected arrays
        """
        self.detect_fvgs()
        self.detect_fvas()
        self.detect_swing_points()
        self.update_fvg_fills()
        
        logger.info(f"PD Array Detection Complete: {len(self.fvgs)} FVGs, "
                   f"{len(self.fvas)} FVAs, {len(self.swing_points)} Swings")
        
        return self.get_pd_array_hierarchy()
