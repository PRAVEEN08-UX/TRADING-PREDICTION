"""
backtester.py  –  MMC/SMC Trading System v2
=============================================
Simulates historical trades from generated signals.
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import List
import logging

logger = logging.getLogger(__name__)

@dataclass
class ExecutedTrade:
    trade_id: int
    entry_idx: int
    exit_idx: int
    direction: str
    entry_price: float
    exit_price: float
    sl: float
    tp: float
    status: str
    pnl: float

class Backtester:
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.trades: List[ExecutedTrade] = []
        
    def backtest(self, signals: List) -> List[ExecutedTrade]:
        self.trades = []
        trade_id = 0
        
        # Sort signals by time
        signals = sorted([s for s in signals if s.is_valid], key=lambda x: x.bar_index)
        
        for sig in signals:
            idx = sig.bar_index
            if idx >= len(self.df) - 1:
                continue
                
            entry = sig.entry_price
            sl = sig.stop_loss
            tp = sig.take_profit
            direction = sig.direction
            
            # Simulate forward
            status = "OPEN"
            exit_price = 0.0
            exit_idx = idx
            
            for i in range(idx + 1, len(self.df)):
                candle = self.df.iloc[i]
                high = candle["high"]
                low = candle["low"]
                
                if direction == "bullish":
                    if low <= sl:
                        status = "LOST"
                        exit_price = sl
                        exit_idx = i
                        break
                    elif high >= tp:
                        status = "WON"
                        exit_price = tp
                        exit_idx = i
                        break
                else: # bearish
                    if high >= sl:
                        status = "LOST"
                        exit_price = sl
                        exit_idx = i
                        break
                    elif low <= tp:
                        status = "WON"
                        exit_price = tp
                        exit_idx = i
                        break
                        
            if status != "OPEN":
                pnl = (exit_price - entry) if direction == "bullish" else (entry - exit_price)
                self.trades.append(ExecutedTrade(trade_id, idx, exit_idx, direction, entry, exit_price, sl, tp, status, pnl))
                trade_id += 1
                
        return self.trades

    def print_report(self):
        print("\n" + "="*50)
        print("BACKTEST REPORT")
        print("="*50)
        
        total = len(self.trades)
        wins = sum(1 for t in self.trades if t.status == "WON")
        losses = sum(1 for t in self.trades if t.status == "LOST")
        
        win_rate = (wins / total * 100) if total > 0 else 0
        pnl = sum(t.pnl for t in self.trades)
        
        print(f"Total Trades: {total}")
        print(f"Wins:         {wins}")
        print(f"Losses:       {losses}")
        print(f"Win Rate:     {win_rate:.1f}%")
        print(f"Total PnL:    {pnl:.5f}")
        print("="*50 + "\n")
