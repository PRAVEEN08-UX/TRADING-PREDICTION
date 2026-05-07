"""
Backtester Module - Simulates historical trades and performance metrics

Implements:
1. Trade simulation (entry/exit)
2. Stop loss and take profit management
3. Performance metrics (win rate, RR, drawdown, etc.)
4. Trade-by-trade analysis
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class TradeStatus(Enum):
    """Trade execution status."""
    OPEN = 'open'
    WON = 'won'
    LOST = 'lost'
    CANCELLED = 'cancelled'


@dataclass
class ExecutedTrade:
    """
    Represents an executed trade from backtest.
    
    Attributes:
        trade_id: Unique trade identifier
        entry_index: Bar index of entry
        exit_index: Bar index of exit (or None if still open)
        entry_price: Execution price at entry
        exit_price: Execution price at exit
        stop_loss: Stop loss level
        take_profit: Target level
        direction: 'long' or 'short'
        status: Trade status (open, won, lost, cancelled)
        risk: Risk amount in pips
        reward: Reward amount in pips
        pnl_pips: Profit/loss in pips
        pnl_percent: Profit/loss as percentage
        rr_ratio: Achieved risk/reward ratio
        holding_bars: Number of bars held
        entry_signal_id: ID of entry signal
    """
    trade_id: int
    entry_index: int
    entry_price: float
    stop_loss: float
    take_profit: float
    direction: str
    status: TradeStatus
    risk: float
    reward: float
    exit_index: Optional[int] = None
    exit_price: float = 0.0
    pnl_pips: float = 0.0
    pnl_percent: float = 0.0
    rr_ratio: float = 0.0
    holding_bars: int = 0
    entry_signal_id: int = 0
    
    def __repr__(self):
        result = "WIN" if self.status == TradeStatus.WON else "LOSS" if self.status == TradeStatus.LOST else "OPEN"
        return (f"Trade({self.trade_id}, {self.direction.upper()}, {result}, "
                f"PnL={self.pnl_pips:.1f}pips, RR={self.rr_ratio:.2f})")


@dataclass
class BacktestReport:
    """
    Summary of backtest results.
    
    Metrics:
        total_trades: Total trades executed
        winning_trades: Number of winning trades
        losing_trades: Number of losing trades
        win_rate: Percentage of winning trades
        avg_win: Average profit in pips for winning trades
        avg_loss: Average loss in pips for losing trades
        expectancy: Expected value per trade (pips)
        total_pnl: Total profit/loss (pips)
        total_pnl_percent: Total return (%)
        largest_win: Largest single win (pips)
        largest_loss: Largest single loss (pips)
        max_drawdown: Maximum drawdown (%)
        profit_factor: (Total wins) / (Total losses)
        avg_rr_ratio: Average risk/reward ratio achieved
        avg_holding_bars: Average bars held per trade
        sharpe_ratio: Risk-adjusted return
    """
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    expectancy: float = 0.0
    total_pnl: float = 0.0
    total_pnl_percent: float = 0.0
    largest_win: float = 0.0
    largest_loss: float = 0.0
    max_drawdown: float = 0.0
    profit_factor: float = 0.0
    avg_rr_ratio: float = 0.0
    avg_holding_bars: float = 0.0
    sharpe_ratio: float = 0.0
    trades: List[ExecutedTrade] = field(default_factory=list)
    
    def __repr__(self):
        return (f"BacktestReport(trades={self.total_trades}, "
                f"win_rate={self.win_rate:.1f}%, PnL={self.total_pnl:.0f}pips, "
                f"maxDD={self.max_drawdown:.1f}%)")


class Backtester:
    """
    Backtests trading signals on historical data.
    
    Simulates trades with:
    - Entry at signal price
    - Stop loss beyond FVG/swing
    - Target at next PD array
    - Tracks all performance metrics
    """
    
    def __init__(self, df: pd.DataFrame, slippage_pips: float = 2.0,
                 commission_pips: float = 1.0):
        """
        Initialize Backtester.
        
        Args:
            df: DataFrame with OHLC data
            slippage_pips: Slippage in pips per trade
            commission_pips: Commission in pips per trade
        """
        self.df = df
        self.slippage_pips = slippage_pips
        self.commission_pips = commission_pips
        
        self.trades: List[ExecutedTrade] = []
        self.trade_counter = 0
        self.report = BacktestReport()
    
    def execute_signal(self, signal, start_index: int) -> ExecutedTrade:
        """
        Execute a trade signal and simulate until exit.
        
        Args:
            signal: TradeSignal object
            start_index: Starting bar index for execution
            
        Returns:
            ExecutedTrade object
        """
        # Adjust entry price for slippage
        if signal.direction == 'long':
            entry_price = signal.entry_price + self.slippage_pips
        else:
            entry_price = signal.entry_price - self.slippage_pips
        
        stop_loss = signal.stop_loss
        take_profit = signal.take_profit
        
        # Calculate risk and reward
        risk = abs(entry_price - stop_loss)
        reward = abs(take_profit - entry_price)
        
        trade = ExecutedTrade(
            trade_id=self.trade_counter,
            entry_index=start_index,
            entry_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            direction=signal.direction,
            status=TradeStatus.OPEN,
            risk=risk,
            reward=reward,
            entry_signal_id=signal.signal_id
        )
        
        # Simulate trade execution from entry to exit
        self._simulate_trade(trade, start_index)
        
        self.trades.append(trade)
        self.trade_counter += 1
        
        return trade
    
    def _simulate_trade(self, trade: ExecutedTrade, start_index: int,
                       max_bars: int = 500) -> None:
        """
        Simulate trade from entry until stop loss, take profit, or max bars.
        
        Args:
            trade: ExecutedTrade object to simulate
            start_index: Starting bar index
            max_bars: Maximum bars to hold trade
        """
        for i in range(start_index + 1, min(start_index + max_bars, len(self.df))):
            candle = self.df.iloc[i]
            high = candle['high']
            low = candle['low']
            close = candle['close']
            
            # Check long trade
            if trade.direction == 'long':
                # Hit take profit
                if high >= trade.take_profit:
                    trade.exit_index = i
                    trade.exit_price = trade.take_profit
                    trade.status = TradeStatus.WON
                    break
                
                # Hit stop loss
                elif low <= trade.stop_loss:
                    trade.exit_index = i
                    trade.exit_price = trade.stop_loss
                    trade.status = TradeStatus.LOST
                    break
            
            # Check short trade
            elif trade.direction == 'short':
                # Hit take profit
                if low <= trade.take_profit:
                    trade.exit_index = i
                    trade.exit_price = trade.take_profit
                    trade.status = TradeStatus.WON
                    break
                
                # Hit stop loss
                elif high >= trade.stop_loss:
                    trade.exit_index = i
                    trade.exit_price = trade.stop_loss
                    trade.status = TradeStatus.LOST
                    break
        
        # Trade still open at end
        if trade.status == TradeStatus.OPEN:
            trade.exit_index = len(self.df) - 1
            trade.exit_price = self.df.iloc[-1]['close']
        
        # Calculate PnL
        trade.holding_bars = (trade.exit_index - trade.entry_index) if trade.exit_index else 0
        
        if trade.direction == 'long':
            pnl_pips = (trade.exit_price - trade.entry_price) - self.commission_pips
        else:
            pnl_pips = (trade.entry_price - trade.exit_price) - self.commission_pips
        
        trade.pnl_pips = pnl_pips
        trade.pnl_percent = (pnl_pips / trade.risk) * 100 if trade.risk > 0 else 0
        
        if trade.risk > 0:
            trade.rr_ratio = trade.reward / trade.risk
    
    def backtest_signals(self, signals: List,
                        concurrent_trades: int = 1) -> List[ExecutedTrade]:
        """
        Backtest list of signals.
        
        Args:
            signals: List of TradeSignal objects
            concurrent_trades: Max concurrent open trades
            
        Returns:
            List of ExecutedTrade objects
        """
        self.trades = []
        self.trade_counter = 0
        open_trade_count = 0
        
        # Sort signals by entry index
        signals_sorted = sorted(signals, 
                               key=lambda s: getattr(s, 'signal_id', 0))
        
        for signal in signals_sorted:
            # Only execute if within data range
            if hasattr(signal, 'timestamp'):
                # Find index by timestamp
                matching = self.df[self.df['timestamp'] == signal.timestamp]
                if len(matching) == 0:
                    continue
                start_idx = matching.index[0]
            else:
                start_idx = len(self.df) - 1
            
            # Check concurrent trade limit
            open_trades = len([t for t in self.trades if t.status == TradeStatus.OPEN])
            if open_trades >= concurrent_trades:
                continue
            
            trade = self.execute_signal(signal, start_idx)
        
        self._calculate_report()
        
        return self.trades
    
    def _calculate_report(self) -> BacktestReport:
        """Calculate backtest performance report."""
        if not self.trades:
            self.report = BacktestReport()
            return self.report
        
        won_trades = [t for t in self.trades if t.status == TradeStatus.WON]
        lost_trades = [t for t in self.trades if t.status == TradeStatus.LOST]
        
        total_trades = len(self.trades)
        winning_trades = len(won_trades)
        losing_trades = len(lost_trades)
        
        # Win rate
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        
        # Average win/loss
        avg_win = np.mean([t.pnl_pips for t in won_trades]) if won_trades else 0
        avg_loss = np.mean([t.pnl_pips for t in lost_trades]) if lost_trades else 0
        
        # Expectancy
        expectancy = (win_rate / 100 * avg_win) + ((1 - win_rate / 100) * avg_loss)
        
        # Total PnL
        total_pnl = sum(t.pnl_pips for t in self.trades)
        total_pnl_percent = np.mean([t.pnl_percent for t in self.trades]) if self.trades else 0
        
        # Largest win/loss
        largest_win = max([t.pnl_pips for t in won_trades]) if won_trades else 0
        largest_loss = min([t.pnl_pips for t in lost_trades]) if lost_trades else 0
        
        # Max drawdown
        cumulative_pnl = np.cumsum([t.pnl_pips for t in self.trades])
        running_max = np.maximum.accumulate(cumulative_pnl)
        drawdown = (cumulative_pnl - running_max) / np.maximum(running_max, 1)
        max_drawdown = np.min(drawdown) * 100 if len(drawdown) > 0 else 0
        
        # Profit factor
        total_wins = sum(max(t.pnl_pips, 0) for t in self.trades)
        total_losses = abs(sum(min(t.pnl_pips, 0) for t in self.trades))
        profit_factor = total_wins / total_losses if total_losses > 0 else 0
        
        # Average RR achieved
        avg_rr = np.mean([t.rr_ratio for t in self.trades]) if self.trades else 0
        
        # Average holding bars
        avg_holding = np.mean([t.holding_bars for t in self.trades]) if self.trades else 0
        
        # Sharpe ratio (simple approximation)
        if len(cumulative_pnl) > 1:
            returns = np.diff(cumulative_pnl)
            if np.std(returns) > 0:
                sharpe = np.mean(returns) / np.std(returns)
            else:
                sharpe = 0
        else:
            sharpe = 0
        
        self.report = BacktestReport(
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=win_rate,
            avg_win=avg_win,
            avg_loss=avg_loss,
            expectancy=expectancy,
            total_pnl=total_pnl,
            total_pnl_percent=total_pnl_percent,
            largest_win=largest_win,
            largest_loss=largest_loss,
            max_drawdown=max_drawdown,
            profit_factor=profit_factor,
            avg_rr_ratio=avg_rr,
            avg_holding_bars=avg_holding,
            sharpe_ratio=sharpe,
            trades=self.trades
        )
        
        return self.report
    
    def print_report(self) -> None:
        """Print backtest report to console."""
        r = self.report
        
        print("\n" + "="*60)
        print("BACKTEST REPORT")
        print("="*60)
        print(f"\nTrade Statistics:")
        print(f"  Total Trades:        {r.total_trades}")
        print(f"  Winning Trades:      {r.winning_trades}")
        print(f"  Losing Trades:       {r.losing_trades}")
        print(f"  Win Rate:            {r.win_rate:.1f}%")
        print(f"\nPnL Statistics:")
        print(f"  Total PnL:           {r.total_pnl:.2f} pips")
        print(f"  Total Return:        {r.total_pnl_percent:.2f}%")
        print(f"  Avg Win:             {r.avg_win:.2f} pips")
        print(f"  Avg Loss:            {r.avg_loss:.2f} pips")
        print(f"  Expectancy:          {r.expectancy:.2f} pips/trade")
        print(f"  Largest Win:         {r.largest_win:.2f} pips")
        print(f"  Largest Loss:        {r.largest_loss:.2f} pips")
        print(f"\nRisk Management:")
        print(f"  Max Drawdown:        {r.max_drawdown:.2f}%")
        print(f"  Profit Factor:       {r.profit_factor:.2f}")
        print(f"  Avg RR Ratio:        {r.avg_rr_ratio:.2f}")
        print(f"  Avg Holding Bars:    {r.avg_holding_bars:.0f}")
        print(f"  Sharpe Ratio:        {r.sharpe_ratio:.2f}")
        print("="*60 + "\n")
    
    def export_trades_to_csv(self, filepath: str) -> None:
        """
        Export trades to CSV for analysis.
        
        Args:
            filepath: Output CSV file path
        """
        trade_data = []
        for trade in self.trades:
            trade_data.append({
                'trade_id': trade.trade_id,
                'entry_index': trade.entry_index,
                'exit_index': trade.exit_index,
                'entry_price': trade.entry_price,
                'exit_price': trade.exit_price,
                'direction': trade.direction,
                'status': trade.status.value,
                'risk_pips': trade.risk,
                'reward_pips': trade.reward,
                'pnl_pips': trade.pnl_pips,
                'pnl_percent': trade.pnl_percent,
                'rr_ratio': trade.rr_ratio,
                'holding_bars': trade.holding_bars
            })
        
        df_trades = pd.DataFrame(trade_data)
        df_trades.to_csv(filepath, index=False)
        logger.info(f"Exported {len(self.trades)} trades to {filepath}")
