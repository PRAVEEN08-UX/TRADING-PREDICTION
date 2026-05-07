"""
Context Engine Module - Defines trading context and zones

Implements:
1. Usual Context - area between narrative source and first opposing PD array
2. Unusual Context - price ignores FVG and seeks liquidity at swings
3. Context-aware zone filtering and validation
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import List, Optional, Tuple
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ContextType(Enum):
    """Market context classification."""
    USUAL = 'usual'              # Clean path, FVGs respected
    UNUSUAL = 'unusual'          # Liquidity seeking, FVGs ignored
    NEUTRAL = 'neutral'          # Unclear context
    INVALID = 'invalid'          # No valid trading context


@dataclass
class PriceZone:
    """
    Represents a tradeable price zone.
    
    Attributes:
        zone_id: Unique identifier
        high: Zone high level
        low: Zone low level
        zone_type: 'entry', 'support', 'resistance', 'target'
        source: 'fvg', 'fva', 'swing'
        is_active: Whether zone is still relevant
        strength: Zone strength (1-5 scale)
    """
    zone_id: int
    high: float
    low: float
    zone_type: str
    source: str
    is_active: bool = True
    strength: int = 3
    
    @property
    def midpoint(self) -> float:
        return (self.high + self.low) / 2
    
    @property
    def width(self) -> float:
        return self.high - self.low
    
    def contains(self, price: float) -> bool:
        """Check if price is within zone."""
        return self.low <= price <= self.high
    
    def __repr__(self):
        return (f"Zone({self.zone_id}, {self.zone_type}, "
                f"{self.low:.4f}-{self.high:.4f}, strength={self.strength})")


@dataclass
class TradingContext:
    """
    Complete trading context for current market state.
    
    Attributes:
        context_type: USUAL, UNUSUAL, NEUTRAL, or INVALID
        entry_zones: List of potential entry zones
        support_zones: Support levels
        resistance_zones: Resistance levels
        target_zone: Primary target zone
        path_quality: 0-100 score for context quality
        opposing_fvgs: Count of opposing FVGs in path
        clean_path: Boolean indicating if path is clean
    """
    context_type: ContextType
    entry_zones: List[PriceZone]
    support_zones: List[PriceZone]
    resistance_zones: List[PriceZone]
    target_zone: Optional[PriceZone]
    path_quality: float  # 0-100
    opposing_fvgs: int
    clean_path: bool
    narrative_alignment: float  # 0-100
    
    def is_valid(self) -> bool:
        """Context is valid for trading if sufficient quality."""
        return (self.context_type != ContextType.INVALID and 
                self.path_quality >= 50 and 
                len(self.entry_zones) > 0)
    
    def __repr__(self):
        valid = "VALID" if self.is_valid() else "INVALID"
        return (f"Context({self.context_type.value}, quality={self.path_quality:.0f}, "
                f"zones={len(self.entry_zones)}, {valid})")


class ContextEngine:
    """
    Analyzes and defines trading context zones.
    """
    
    def __init__(self, df: pd.DataFrame, pd_arrays_obj, structure_obj):
        """
        Initialize ContextEngine.
        
        Args:
            df: DataFrame with OHLC data
            pd_arrays_obj: PD_Arrays object
            structure_obj: StructureAnalyzer object
        """
        self.df = df
        self.pd_arrays = pd_arrays_obj
        self.structure = structure_obj
        self.zones: List[PriceZone] = []
        self.zone_counter = 0
    
    def build_zones(self) -> List[PriceZone]:
        """
        Build all tradeable price zones from PD arrays.
        
        Returns:
            List of PriceZone objects
        """
        self.zones = []
        
        # Create zones from FVGs (highest priority)
        for fvg in self.pd_arrays.fvgs:
            if not fvg.is_active:
                continue
            
            zone = PriceZone(
                zone_id=self.zone_counter,
                high=fvg.high,
                low=fvg.low,
                zone_type='entry',
                source='fvg',
                is_active=True,
                strength=5  # FVG highest priority
            )
            self.zones.append(zone)
            self.zone_counter += 1
        
        # Create zones from FVAs (medium priority)
        for fva in self.pd_arrays.fvas:
            if not fva.is_active:
                continue
            
            zone = PriceZone(
                zone_id=self.zone_counter,
                high=fva.high,
                low=fva.low,
                zone_type='entry',
                source='fva',
                is_active=True,
                strength=3  # FVA medium priority
            )
            self.zones.append(zone)
            self.zone_counter += 1
        
        # Create zones from swing points (lowest priority)
        for swing in self.pd_arrays.swing_points:
            if not swing.is_active:
                continue
            
            # Swing zones are narrower (use fractional range)
            zone_range = abs(swing.price) * 0.0001  # 0.01% range
            
            zone = PriceZone(
                zone_id=self.zone_counter,
                high=swing.price + zone_range,
                low=swing.price - zone_range,
                zone_type='support' if swing.point_type == 'low' else 'resistance',
                source='swing',
                is_active=True,
                strength=2  # Swing lowest priority
            )
            self.zones.append(zone)
            self.zone_counter += 1
        
        logger.info(f"Built {len(self.zones)} zones")
        return self.zones
    
    def analyze_path_quality(self, start_price: float, end_price: float,
                            start_index: int, end_index: int) -> Tuple[float, int]:
        """
        Analyze quality of price path between two levels.
        
        Checks for opposing FVGs and clean progression.
        
        Args:
            start_price: Starting price level
            end_price: Ending price level
            start_index: Starting bar index
            end_index: Ending bar index
            
        Returns:
            Tuple of (quality_score 0-100, opposing_fvg_count)
        """
        min_price = min(start_price, end_price)
        max_price = max(start_price, end_price)
        
        # Count opposing FVGs in price path
        opposing_count = 0
        for fvg in self.pd_arrays.fvgs:
            if fvg.index < start_index or fvg.index > end_index:
                continue
            
            # Check if FVG opposes the movement
            if start_price < end_price:  # Bullish movement
                if fvg.direction.value == 'bearish':
                    if min_price < fvg.midpoint < max_price:
                        opposing_count += 1
            else:  # Bearish movement
                if fvg.direction.value == 'bullish':
                    if min_price < fvg.midpoint < max_price:
                        opposing_count += 1
        
        # Calculate path quality
        # Perfect path = 100 (no opposing FVGs)
        # Each opposing FVG reduces score by 20
        quality = max(0, 100 - (opposing_count * 20))
        
        return quality, opposing_count
    
    def define_usual_context(self, narrative) -> TradingContext:
        """
        Define usual context: area between narrative source and 
        first opposing PD array with clean path.
        
        Args:
            narrative: Narrative object from structure analyzer
            
        Returns:
            TradingContext object
        """
        if not narrative.source_price or not narrative.target_price:
            return TradingContext(
                context_type=ContextType.NEUTRAL,
                entry_zones=[],
                support_zones=[],
                resistance_zones=[],
                target_zone=None,
                path_quality=0,
                opposing_fvgs=0,
                clean_path=False,
                narrative_alignment=0
            )
        
        # Analyze path between source and target
        path_quality, opposing_fvgs = self.analyze_path_quality(
            narrative.source_price,
            narrative.target_price,
            0,  # Use full history for this analysis
            len(self.df) - 1
        )
        
        clean_path = opposing_fvgs == 0
        
        # Extract entry zones within context
        source_min = min(narrative.source_price, narrative.target_price)
        source_max = max(narrative.source_price, narrative.target_price)
        
        entry_zones = [z for z in self.zones 
                      if z.source == 'fvg' and source_min <= z.midpoint <= source_max]
        
        # Identify support/resistance
        support_zones = [z for z in self.zones if z.zone_type == 'support']
        resistance_zones = [z for z in self.zones if z.zone_type == 'resistance']
        
        # Create target zone
        target_zone = None
        if narrative.target_fvg:
            target_zone = PriceZone(
                zone_id=self.zone_counter,
                high=narrative.target_fvg.high,
                low=narrative.target_fvg.low,
                zone_type='target',
                source='fvg',
                strength=5
            )
            self.zone_counter += 1
        
        # Determine context type
        context_type = ContextType.USUAL if clean_path else ContextType.NEUTRAL
        
        context = TradingContext(
            context_type=context_type,
            entry_zones=entry_zones,
            support_zones=support_zones,
            resistance_zones=resistance_zones,
            target_zone=target_zone,
            path_quality=path_quality,
            opposing_fvgs=opposing_fvgs,
            clean_path=clean_path,
            narrative_alignment=narrative.narrative_strength * 20  # 0-100
        )
        
        logger.info(f"Usual context: quality={context.path_quality:.0f}, "
                   f"zones={len(context.entry_zones)}")
        
        return context
    
    def define_unusual_context(self) -> TradingContext:
        """
        Define unusual context: price ignores FVGs and 
        seeks liquidity at swing points.
        
        Returns:
            TradingContext object
        """
        current_price = self.df.iloc[-1]['close']
        
        # Find swing points price is targeting
        swing_zones = [z for z in self.zones if z.source == 'swing']
        
        if not swing_zones:
            return TradingContext(
                context_type=ContextType.INVALID,
                entry_zones=[],
                support_zones=[],
                resistance_zones=[],
                target_zone=None,
                path_quality=0,
                opposing_fvgs=0,
                clean_path=False,
                narrative_alignment=0
            )
        
        # Sort swings by distance
        nearest_swings = sorted(swing_zones, 
                               key=lambda z: abs(z.midpoint - current_price))[:3]
        
        # Extract entry zones (FVGs if price hasn't filled them)
        entry_zones = [z for z in self.zones if z.source == 'fvg' and z.is_active]
        
        context = TradingContext(
            context_type=ContextType.UNUSUAL,
            entry_zones=entry_zones,
            support_zones=[z for z in self.zones if z.zone_type == 'support'],
            resistance_zones=[z for z in self.zones if z.zone_type == 'resistance'],
            target_zone=nearest_swings[0] if nearest_swings else None,
            path_quality=60,  # Unusual context typically lower quality
            opposing_fvgs=0,
            clean_path=False,
            narrative_alignment=30
        )
        
        logger.info(f"Unusual context: target swings={len(nearest_swings)}")
        
        return context
    
    def get_trading_context(self, narrative, 
                           prefer_usual: bool = True) -> TradingContext:
        """
        Get current trading context.
        
        Args:
            narrative: Narrative object
            prefer_usual: Prefer usual context if available
            
        Returns:
            TradingContext object
        """
        # First check for usual context
        usual_context = self.define_usual_context(narrative)
        
        if usual_context.is_valid() and prefer_usual:
            return usual_context
        
        # Fall back to unusual context
        unusual_context = self.define_unusual_context()
        
        if unusual_context.is_valid():
            return unusual_context
        
        # No valid context
        return TradingContext(
            context_type=ContextType.INVALID,
            entry_zones=[],
            support_zones=[],
            resistance_zones=[],
            target_zone=None,
            path_quality=0,
            opposing_fvgs=0,
            clean_path=False,
            narrative_alignment=0
        )
    
    def is_zone_tradeable(self, zone: PriceZone, 
                         min_strength: int = 3) -> bool:
        """
        Check if zone is tradeable based on strength and activity.
        
        Args:
            zone: PriceZone to evaluate
            min_strength: Minimum strength required (1-5)
            
        Returns:
            True if zone is tradeable
        """
        return zone.is_active and zone.strength >= min_strength
    
    def get_nearest_zone(self, current_price: float, 
                        zone_type: str = 'entry') -> Optional[PriceZone]:
        """
        Get nearest zone of specified type.
        
        Args:
            current_price: Current price level
            zone_type: 'entry', 'support', 'resistance', 'target'
            
        Returns:
            Nearest PriceZone or None
        """
        relevant = [z for z in self.zones 
                   if z.zone_type == zone_type and z.is_active]
        
        if not relevant:
            return None
        
        return min(relevant, key=lambda z: abs(z.midpoint - current_price))
