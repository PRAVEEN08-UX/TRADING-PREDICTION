"""
Data Loader Module - Handles OHLC data loading and preprocessing

This module provides functionality to:
- Load OHLC data from CSV files
- Validate data integrity
- Compute technical indicators (ATR, sessions)
- Prepare data for analysis
"""

import pandas as pd
import numpy as np
from typing import Tuple, Optional, Dict
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataLoader:
    """
    Load and preprocess OHLC data for trading analysis.
    
    Expected CSV columns: timestamp, open, high, low, close, volume
    """
    
    def __init__(self, filepath: str, timezone: str = 'UTC'):
        """
        Initialize DataLoader.
        
        Args:
            filepath: Path to CSV file with OHLC data
            timezone: Timezone for session calculations (default: UTC)
        """
        self.filepath = filepath
        self.timezone = timezone
        self.df = None
        self.logger = logger
        
    def load(self) -> pd.DataFrame:
        """
        Load OHLC data from CSV file.
        
        Returns:
            DataFrame with OHLC data and computed indicators
        """
        try:
            self.df = pd.read_csv(self.filepath)
            
            # Validate required columns
            required_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
            if not all(col in self.df.columns for col in required_cols):
                raise ValueError(f"CSV must contain: {required_cols}")
            
            # Convert timestamp to datetime
            self.df['timestamp'] = pd.to_datetime(self.df['timestamp'])
            self.df = self.df.sort_values('timestamp').reset_index(drop=True)
            
            # Validate OHLC logic
            if not (self.df['high'] >= self.df[['open', 'close']].max(axis=1)).all():
                raise ValueError("High price must be >= Open and Close")
            if not (self.df['low'] <= self.df[['open', 'close']].min(axis=1)).all():
                raise ValueError("Low price must be <= Open and Close")
            
            self.logger.info(f"Loaded {len(self.df)} candles from {self.filepath}")
            
            return self.df
            
        except FileNotFoundError:
            self.logger.error(f"File not found: {self.filepath}")
            raise
        except Exception as e:
            self.logger.error(f"Error loading data: {e}")
            raise
    
    def compute_atr(self, period: int = 14) -> pd.Series:
        """
        Compute Average True Range (ATR) indicator.
        
        Args:
            period: ATR period (default: 14)
            
        Returns:
            Series with ATR values
        """
        if self.df is None:
            raise ValueError("Data not loaded. Call load() first.")
        
        # Calculate True Range
        high_low = self.df['high'] - self.df['low']
        high_close = abs(self.df['high'] - self.df['close'].shift())
        low_close = abs(self.df['low'] - self.df['close'].shift())
        
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        
        # Calculate ATR as rolling average of True Range
        atr = true_range.rolling(window=period).mean()
        
        self.df['atr'] = atr
        return atr
    
    def compute_session(self) -> pd.Series:
        """
        Identify trading session (London, New York, Asia, etc).
        Uses UTC timezone. Adjust hours based on your timezone conversion.
        
        Returns:
            Series with session names
        """
        if self.df is None:
            raise ValueError("Data not loaded. Call load() first.")
        
        def get_session(hour: int) -> str:
            """
            Map hour to trading session (UTC-based).
            Adjust these hours based on actual timezone conversion needed.
            """
            if 8 <= hour < 16:
                return 'London'
            elif 12 <= hour < 20:
                return 'New_York'
            elif 20 <= hour or hour < 8:
                return 'Asia_Pacific'
            else:
                return 'Overlap'
        
        self.df['session'] = self.df['timestamp'].dt.hour.apply(get_session)
        return self.df['session']
    
    def get_processed_data(self, compute_atr: bool = True, 
                          compute_session: bool = True,
                          atr_period: int = 14) -> pd.DataFrame:
        """g
        Get fully processed data with all indicators.
        
        Args:
            compute_atr: Whether to compute ATR
            compute_session: Whether to compute session
            atr_period: ATR period
            
        Returns:
            Processed DataFrame
        """
        if self.df is None:
            self.load()
        
        if compute_atr:
            self.compute_atr(period=atr_period)
        if compute_session:
            self.compute_session()
        
        return self.df.copy()
    
    def get_candle_range(self, start_idx: int, end_idx: int) -> pd.DataFrame:
        """
        Get a range of candles by index.
        
        Args:
            start_idx: Starting index (inclusive)
            end_idx: Ending index (inclusive)
            
        Returns:
            Subset DataFrame
        """
        if self.df is None:
            raise ValueError("Data not loaded. Call load() first.")
        
        return self.df.iloc[start_idx:end_idx+1].copy()
    
    def get_candle_by_timestamp(self, timestamp: datetime) -> Optional[pd.Series]:
        """
        Get single candle by timestamp.
        
        Args:
            timestamp: Datetime to search for
            
        Returns:
            Series with candle data or None
        """
        if self.df is None:
            raise ValueError("Data not loaded. Call load() first.")
        
        candle = self.df[self.df['timestamp'] == timestamp]
        return candle.iloc[0] if len(candle) > 0 else None
    
    def resample_timeframe(self, target_timeframe: str) -> pd.DataFrame:
        """
        Resample data to different timeframe (e.g., 1H, 4H, D).
        
        Args:
            target_timeframe: Target timeframe (e.g., '1H', '4H', 'D')
            
        Returns:
            Resampled DataFrame
        """
        if self.df is None:
            self.load()
        
        # Set index to timestamp for resampling
        df_temp = self.df.set_index('timestamp')
        
        resampled = pd.DataFrame({
            'open': df_temp['open'].resample(target_timeframe).first(),
            'high': df_temp['high'].resample(target_timeframe).max(),
            'low': df_temp['low'].resample(target_timeframe).min(),
            'close': df_temp['close'].resample(target_timeframe).last(),
            'volume': df_temp['volume'].resample(target_timeframe).sum(),
        })
        
        resampled.reset_index(inplace=True)
        self.logger.info(f"Resampled {len(self.df)} candles to {len(resampled)} ({target_timeframe})")
        
        return resampled
    
    def validate_data(self) -> Dict[str, any]:
        """
        Validate data integrity.
        
        Returns:
            Dictionary with validation metrics
        """
        if self.df is None:
            raise ValueError("Data not loaded. Call load() first.")
        
        validation = {
            'total_candles': len(self.df),
            'missing_values': self.df.isnull().sum().to_dict(),
            'date_range': f"{self.df['timestamp'].min()} to {self.df['timestamp'].max()}",
            'ohlc_valid': (self.df['high'] >= self.df[['open', 'close']].max(axis=1)).all(),
            'volume_positive': (self.df['volume'] > 0).all(),
        }
        
        self.logger.info(f"Validation complete: {validation}")
        return validation
