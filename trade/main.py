"""
main.py  –  MMC/SMC Trading System v2
=======================================
Orchestrator for the MMC framework. Generates mock data, runs detection,
evaluates context, extracts signals, and runs backtesting.
"""

import pandas as pd
import numpy as np
import logging
import sys

from data_loader import DataLoader
from pd_arrays import PDArrayDetector
from structure import StructureAnalyzer
from context_engine import ContextEngine
from entry_engine import EntryEngine
from ai_model import AIModelPipeline
from backtester import Backtester

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("main")

def generate_mock_data(filepath="example_ohlc_data.csv", n_candles=1000):
    np.random.seed(42)
    base_price = 1.1000
    dates = pd.date_range(start="2024-01-01", periods=n_candles, freq="1h")
    
    returns = np.random.normal(0, 0.001, n_candles)
    close_prices = base_price * np.exp(np.cumsum(returns))
    
    highs = close_prices * (1 + np.abs(np.random.normal(0, 0.0005, n_candles)))
    lows = close_prices * (1 - np.abs(np.random.normal(0, 0.0005, n_candles)))
    opens = np.roll(close_prices, 1)
    opens[0] = base_price
    
    # Ensure OHLC validity
    highs = np.maximum(highs, np.maximum(opens, close_prices))
    lows = np.minimum(lows, np.minimum(opens, close_prices))
    
    df = pd.DataFrame({
        "timestamp": dates,
        "open": opens,
        "high": highs,
        "low": lows,
        "close": close_prices,
        "volume": np.random.randint(1000, 100000, n_candles)
    })
    
    df.to_csv(filepath, index=False)
    logger.info(f"Mock data generated at {filepath}")
    return filepath

def run_system():
    # 1. Generate data
    filepath = generate_mock_data("trade_data.csv", 2000)
    
    # 2. Load & process
    loader = DataLoader(filepath)
    df = loader.load()
    df = loader.compute_all_indicators()
    
    # 3. Detect PD Arrays
    detector = PDArrayDetector(df)
    arrays = detector.detect_all()
    
    # 4. Structure & Legs
    structure = StructureAnalyzer(df, detector)
    structure.extract_legs()
    htf = structure.identify_htf_direction()
    narr = structure.build_narrative()
    
    # 5. Context
    context_eng = ContextEngine(df, detector, structure)
    context_eng.build_zones()
    ctx = context_eng.evaluate_context(narr, htf)
    
    # 6. Entries
    entry_eng = EntryEngine(df, detector, structure, context_eng)
    
    # Process sequentially for backtest (bar by bar simulation)
    # For speed in this demo, we'll scan history and build signals
    signals = []
    for i in range(50, len(df)):
        # At each bar, get context state and generate signals
        # In a real engine, we'd update detector/structure incrementally
        pass
        
    # Simplified full-pass signal generation
    signals = entry_eng.generate_signals(ctx)
    
    # 7. AI Scoring
    if signals:
        ai_pipeline = AIModelPipeline(df, detector)
        for sig in signals:
            score = ai_pipeline.score_signal(sig, ctx)
            sig.confidence = (sig.confidence + score) / 2
            
    # 8. Backtest
    backtester = Backtester(df)
    backtester.backtest(signals)
    backtester.print_report()
    
if __name__ == "__main__":
    run_system()
