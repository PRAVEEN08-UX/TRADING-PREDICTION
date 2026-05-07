"""
Main Module - Orchestrates the complete algorithmic trading system

This is the entry point that:
1. Loads OHLC data
2. Detects PD Arrays (FVGs, FVAs, Swing Points)
3. Analyzes market structure
4. Identifies trading context
5. Generates entry signals
6. Evaluates signals with AI model
7. Backtests trades
8. Produces performance reports
"""

import logging
import pandas as pd
from datetime import datetime
from pathlib import Path

# Import all modules
from data_loader import DataLoader
from pd_arrays import PD_Arrays, Direction
from structure import StructureAnalyzer, HTFDirection, Narrative, TradeSetup
from context_engine import ContextEngine, ContextType
from entry_engine import EntryEngine, EntryType
from ai_model import AIModelPipeline, FeatureExtractor
from backtester import Backtester, TradeStatus

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TradingSystem:
    """
    Main trading system orchestrator.
    
    Coordinates all modules to execute the complete trading workflow:
    analysis → signal generation → backtesting → reporting
    """
    
    def __init__(self, data_filepath: str, atr_period: int = 14,
                 min_rr_ratio: float = 1.5):
        """
        Initialize trading system.
        
        Args:
            data_filepath: Path to OHLC CSV file
            atr_period: ATR calculation period
            min_rr_ratio: Minimum risk/reward ratio for trades
        """
        self.data_filepath = data_filepath
        self.atr_period = atr_period
        self.min_rr_ratio = min_rr_ratio
        
        # System components
        self.data_loader = None
        self.df = None
        self.pd_arrays = None
        self.structure = None
        self.context_engine = None
        self.entry_engine = None
        self.ai_pipeline = None
        self.backtester = None
        
        logger.info("Trading System initialized")
    
    def load_data(self) -> pd.DataFrame:
        """
        Load and preprocess OHLC data.
        
        Returns:
            Processed DataFrame with OHLC and indicators
        """
        logger.info(f"Loading data from {self.data_filepath}")
        
        self.data_loader = DataLoader(self.data_filepath)
        self.df = self.data_loader.load()
        
        # Compute indicators
        self.data_loader.compute_atr(period=self.atr_period)
        self.data_loader.compute_session()
        
        self.df = self.data_loader.get_processed_data()
        
        logger.info(f"Loaded {len(self.df)} candles with indicators")
        return self.df
    
    def detect_pd_arrays(self) -> dict:
        """
        Detect PD Arrays (FVGs, FVAs, Swing Points).
        
        Returns:
            Dictionary with detected arrays
        """
        logger.info("Detecting PD Arrays...")
        
        self.pd_arrays = PD_Arrays(
            df=self.df,
            atr_column='atr',
            min_gap_atr_ratio=0.5,
            lookback_fva=20
        )
        
        arrays = self.pd_arrays.detect_all()
        
        logger.info(f"PD Arrays detected: {len(arrays['fvg'])} FVGs, "
                   f"{len(arrays['fva'])} FVAs, {len(arrays['swing_points'])} Swings")
        
        return arrays
    
    def analyze_structure(self) -> None:
        """Analyze market structure (legs, narrative, direction)."""
        logger.info("Analyzing market structure...")
        
        self.structure = StructureAnalyzer(self.df, self.pd_arrays)
        
        # Extract legs
        self.structure.extract_legs()
        
        logger.info(f"Structure analysis complete: {len(self.structure.legs)} legs")
    
    def define_trading_context(self) -> object:
        """
        Define trading context and entry zones.
        
        Returns:
            TradingContext object
        """
        logger.info("Defining trading context...")
        
        self.context_engine = ContextEngine(self.df, self.pd_arrays, self.structure)
        self.context_engine.build_zones()
        
        # Identify HTF direction and narrative
        htf_direction = self.structure.identify_htf_direction()
        narrative = self.structure.build_narrative(len(self.df) - 1)
        
        # Get trading context
        trading_context = self.context_engine.get_trading_context(narrative)
        
        logger.info(f"Trading context: {trading_context.context_type.value}, "
                   f"quality={trading_context.path_quality:.0f}, "
                   f"zones={len(trading_context.entry_zones)}")
        
        return trading_context, htf_direction, narrative
    
    def generate_signals(self, trading_context) -> list:
        """
        Generate trade entry signals.
        
        Args:
            trading_context: TradingContext object
            
        Returns:
            List of TradeSignal objects
        """
        logger.info("Generating entry signals...")
        
        self.entry_engine = EntryEngine(
            df=self.df,
            pd_arrays_obj=self.pd_arrays,
            context_obj=self.context_engine,
            atr_column='atr'
        )
        self.entry_engine.structure = self.structure
        self.entry_engine.min_rr_ratio = self.min_rr_ratio
        
        signals = self.entry_engine.generate_signals(trading_context, apply_filters=True)
        valid_signals = [s for s in signals if s.is_valid]
        
        logger.info(f"Generated {len(valid_signals)} valid signals")
        
        return valid_signals
    
    def score_signals_with_ai(self, signals: list, 
                             trading_context) -> list:
        """
        Score signals using AI model.
        
        Args:
            signals: List of TradeSignal objects
            trading_context: TradingContext object
            
        Returns:
            List of scored signals
        """
        logger.info("Scoring signals with AI model...")
        
        self.ai_pipeline = AIModelPipeline(self.df, self.pd_arrays)
        
        for signal in signals:
            ai_score = self.ai_pipeline.score_signal(signal, trading_context)
            signal.confidence = ai_score
        
        # Sort by confidence
        signals_sorted = sorted(signals, key=lambda s: s.confidence, reverse=True)
        
        logger.info(f"AI scoring complete. Top signal confidence: "
                   f"{signals_sorted[0].confidence:.0f}%" if signals_sorted else "No signals")
        
        return signals_sorted
    
    def backtest_signals(self, signals: list) -> object:
        """
        Backtest trade signals.
        
        Args:
            signals: List of TradeSignal objects
            
        Returns:
            BacktestReport object
        """
        logger.info("Running backtest...")
        
        self.backtester = Backtester(self.df, slippage_pips=2.0, commission_pips=1.0)
        self.backtester.backtest_signals(signals, concurrent_trades=3)
        
        logger.info(f"Backtest complete: {self.backtester.report.total_trades} trades, "
                   f"Win rate: {self.backtester.report.win_rate:.1f}%")
        
        return self.backtester.report
    
    def run_full_analysis(self) -> dict:
        """
        Execute complete trading system analysis.
        
        Returns:
            Dictionary with all results
        """
        logger.info("Starting full trading system analysis...")
        
        try:
            # 1. Load data
            self.load_data()
            
            # 2. Detect PD Arrays
            pd_arrays = self.detect_pd_arrays()
            
            # 3. Analyze structure
            self.analyze_structure()
            
            # 4. Define context
            trading_context, htf_direction, narrative = self.define_trading_context()
            
            # 5. Generate signals
            signals = self.generate_signals(trading_context)
            
            # 6. Score with AI (optional - only if signals generated)
            if signals:
                signals = self.score_signals_with_ai(signals, trading_context)
            
            # 7. Backtest
            report = self.backtest_signals(signals)
            
            # Compile results
            results = {
                'status': 'success',
                'data_points': len(self.df),
                'pd_arrays': pd_arrays,
                'structure': {
                    'legs': len(self.structure.legs),
                    'valid_legs': len([l for l in self.structure.legs if l.is_valid]),
                    'htf_direction': htf_direction,
                    'narrative': narrative
                },
                'trading_context': trading_context,
                'signals': signals,
                'backtest_report': report,
            }
            
            logger.info("Full analysis complete")
            return results
            
        except Exception as e:
            logger.error(f"Error in analysis: {e}", exc_info=True)
            return {'status': 'error', 'error': str(e)}
    
    def print_summary(self, results: dict) -> None:
        """
        Print analysis summary to console.
        
        Args:
            results: Results dictionary from run_full_analysis()
        """
        print("\n" + "="*70)
        print("ALGORITHMIC TRADING SYSTEM - ANALYSIS SUMMARY")
        print("="*70)
        
        if results['status'] != 'success':
            print(f"ERROR: {results.get('error', 'Unknown error')}")
            return
        
        print(f"\nData: {results['data_points']} candles loaded")
        
        # PD Arrays
        print(f"\nPD Arrays Detected:")
        print(f"  Fair Value Gaps (FVGs):    {len(results['pd_arrays']['fvg'])}")
        print(f"  Fair Value Areas (FVAs):   {len(results['pd_arrays']['fva'])}")
        print(f"  Swing Points:              {len(results['pd_arrays']['swing_points'])}")
        
        # Structure
        structure = results['structure']
        print(f"\nMarket Structure:")
        print(f"  Order Flow Legs:           {structure['legs']}")
        print(f"  Valid Legs:                {structure['valid_legs']}")
        print(f"  HTF Bias:                  {structure['htf_direction'].bias.upper()}")
        print(f"  Direction Strength:        {structure['htf_direction'].strength}/5")
        print(f"  Narrative Strength:        {structure['narrative'].narrative_strength}/5")
        
        # Context
        context = results['trading_context']
        print(f"\nTrading Context:")
        print(f"  Type:                      {context.context_type.value.upper()}")
        print(f"  Valid:                     {context.is_valid()}")
        print(f"  Path Quality:              {context.path_quality:.0f}%")
        print(f"  Entry Zones:               {len(context.entry_zones)}")
        print(f"  Opposing FVGs:             {context.opposing_fvgs}")
        
        # Signals
        print(f"\nEntry Signals Generated:   {len(results['signals'])}")
        if results['signals']:
            best_signal = max(results['signals'], key=lambda s: s.confidence)
            print(f"  Best Signal Confidence:    {best_signal.confidence:.0f}%")
            print(f"  Entry Type:                {best_signal.entry_type.value}")
            print(f"  Risk/Reward:               {best_signal.risk_reward:.2f}")
        
        # Backtest
        report = results['backtest_report']
        print(f"\nBacktest Results:")
        print(f"  Total Trades:              {report.total_trades}")
        print(f"  Winning Trades:            {report.winning_trades}")
        print(f"  Win Rate:                  {report.win_rate:.1f}%")
        print(f"  Total PnL:                 {report.total_pnl:.2f} pips")
        print(f"  Max Drawdown:              {report.max_drawdown:.2f}%")
        print(f"  Profit Factor:             {report.profit_factor:.2f}")
        print(f"  Avg RR Ratio Achieved:     {report.avg_rr_ratio:.2f}")
        print(f"  Sharpe Ratio:              {report.sharpe_ratio:.2f}")
        
        print("="*70 + "\n")


def main():
    """
    Example usage of the trading system.
    
    This demonstrates:
    1. Loading OHLC data
    2. Detecting PD Arrays
    3. Analyzing market structure
    4. Generating trade signals
    5. Running backtest
    6. Generating performance reports
    """
    
    # Path to example CSV file
    csv_filepath = "example_ohlc_data.csv"
    
    # Check if data file exists
    if not Path(csv_filepath).exists():
        logger.error(f"Data file not found: {csv_filepath}")
        logger.info("Please create 'example_ohlc_data.csv' with OHLC data")
        print("\nExpected CSV format:")
        print("timestamp,open,high,low,close,volume")
        print("2024-01-01 00:00:00,1.0500,1.0510,1.0495,1.0505,1000000")
        return
    
    # Initialize and run trading system
    system = TradingSystem(
        data_filepath=csv_filepath,
        atr_period=14,
        min_rr_ratio=1.5
    )
    
    # Execute full analysis
    results = system.run_full_analysis()
    
    # Print summary
    system.print_summary(results)
    
    # Print detailed backtest report
    if results['status'] == 'success':
        system.backtester.print_report()
        
        # Export trades to CSV
        system.backtester.export_trades_to_csv("backtest_trades.csv")
        logger.info("Trades exported to backtest_trades.csv")


if __name__ == "__main__":
    main()
