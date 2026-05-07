# QUICK START GUIDE - Algorithmic Trading System

## Installation & Setup (2 minutes)

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Prepare Your Data
Create a CSV file with OHLC data:
```csv
timestamp,open,high,low,close,volume
2024-01-01 00:00:00,1.0500,1.0520,1.0490,1.0510,1000000
2024-01-01 01:00:00,1.0510,1.0535,1.0505,1.0530,950000
```

### 3. Run the System
```bash
python main.py
```

---

## Core Concepts (Understanding SMC Framework)

### PD Array Hierarchy
```
Priority Order:
1. FVG (Fair Value Gap)       ← Highest Priority - Best Targets
   └─ Bullish FVG: low[n] > high[n-2]
   └─ Bearish FVG: high[n] < low[n-2]

2. FVA (Fair Value Area)      ← Medium Priority - Consolidation Zones
   └─ ATR-based contraction detection

3. Swing Points               ← Lower Priority - Structure Reference
   └─ 3-candle fractal pattern
```

### Market Context Types
```
USUAL Context:
├─ Clean price path
├─ Between narrative source → target
└─ Respects FVG structure
    ↓
UNUSUAL Context:
├─ Ignores FVGs
├─ Seeks liquidity at swings
└─ Lower quality but valid
    ↓
INVALID Context:
└─ No tradeable zones
```

### Order Flow Legs
```
Valid Leg Requirements:
✓ MUST contain ≥1 FVG
✓ Classification:
  - Continuation (respects FVG)
  - Liquidity Seeking (breaks swing)
```

---

## Entry Logic (STRICT - Most Important)

### Rule #1: Context Trading (MANDATORY)
```
❌ NEVER enter outside context areas
✓ ALWAYS enter inside defined zones
```

### Rule #2: Two Entry Types

**Sharp Turn Entry:**
```
1. Price enters FVG
2. Immediately rejects (reversal)
3. Enter on rejection signal
```

**LTF Order Flow Entry:**
```
1. Lower timeframe leg forms
2. Contains FVG
3. Enter on retracement into FVG
```

### Rule #3: Filters Applied

**Time Filter:**
- London Session (08:00-16:00 UTC)
- New York Session (12:00-20:00 UTC)

**Volatility Filter:**
- ATR > Rolling Average ATR
- Prevents trading low volatility periods

---

## Module Guide (What Each Does)

### 1. Data Loader (`data_loader.py`)
```python
from data_loader import DataLoader

loader = DataLoader("data.csv")
df = loader.load()
loader.compute_atr(period=14)
loader.compute_session()
df = loader.get_processed_data()
```
**Output:** DataFrame with OHLC + ATR + Session

---

### 2. PD Arrays Detection (`pd_arrays.py`)
```python
from pd_arrays import PD_Arrays

pd_arrays = PD_Arrays(df, atr_column='atr')
fvgs = pd_arrays.detect_fvgs()
fvas = pd_arrays.detect_fvas()
swings = pd_arrays.detect_swing_points()
```
**Output:** Lists of FVGs, FVAs, Swing Points

---

### 3. Structure Analysis (`structure.py`)
```python
from structure import StructureAnalyzer

analyzer = StructureAnalyzer(df, pd_arrays)
legs = analyzer.extract_legs()
htf_dir = analyzer.identify_htf_direction()
narrative = analyzer.build_narrative(current_idx)
```
**Output:** Identified legs and narratives

---

### 4. Context Engine (`context_engine.py`)
```python
from context_engine import ContextEngine

context_eng = ContextEngine(df, pd_arrays, analyzer)
context_eng.build_zones()
trading_context = context_eng.get_trading_context(narrative)
```
**Output:** Valid trading zones and context

---

### 5. Entry Engine (`entry_engine.py`)
```python
from entry_engine import EntryEngine

entry_eng = EntryEngine(df, pd_arrays, context_eng)
signals = entry_eng.generate_signals(trading_context)
```
**Output:** Trade entry signals

---

### 6. AI Model (`ai_model.py`)
```python
from ai_model import AIModelPipeline

ai = AIModelPipeline(df, pd_arrays)
score = ai.score_signal(signal, context)
```
**Output:** ML-based confidence scores

---

### 7. Backtester (`backtester.py`)
```python
from backtester import Backtester

backtester = Backtester(df, slippage_pips=2)
backtester.backtest_signals(signals)
backtester.print_report()
```
**Output:** Performance metrics and trade analysis

---

### 8. Main Orchestrator (`main.py`)
```python
from main import TradingSystem

system = TradingSystem("data.csv")
results = system.run_full_analysis()
system.print_summary(results)
```
**Output:** Complete analysis summary

---

## Workflow Diagram

```
START
  ↓
[Data Loader] ─ Load OHLC ─→ Compute ATR & Session
  ↓
[PD Arrays]  ─ Detect FVGs, FVAs, Swings
  ↓
[Structure]  ─ Extract Legs, HTF Direction, Narrative
  ↓
[Context]    ─ Define Entry Zones, Path Quality
  ↓
[Entry]      ─ Generate Signals (Sharp Turn / LTF Order Flow)
  ↓
[AI Model]   ─ Score Signals with ML (Optional)
  ↓
[Backtest]   ─ Simulate Trades, Calculate Metrics
  ↓
[Report]     ─ Win Rate, PnL, Drawdown, etc.
  ↓
END
```

---

## Performance Metrics Explained

### Key Metrics

| Metric | Good Value | What It Means |
|--------|-----------|---------------|
| Win Rate | > 55% | % of trades that profit |
| Profit Factor | > 1.5 | Total wins / Total losses |
| Expectancy | > 1 pip | Avg profit per trade |
| Max Drawdown | < -15% | Worst losing period |
| Risk/Reward | > 1.5 | Avg reward vs avg risk |
| Sharpe Ratio | > 1.0 | Risk-adjusted returns |

### Example Report
```
Total Trades:        50
Winning Trades:      30
Losing Trades:       20
Win Rate:            60.0%
Avg Win:             25.5 pips
Avg Loss:           -15.2 pips
Expectancy:          8.7 pips/trade
Max Drawdown:       -8.5%
Profit Factor:       2.3
Avg RR Ratio:        1.8
```

---

## Customization

### Adjust Detection Sensitivity
```python
# More FVGs detected
pd_arrays = PD_Arrays(df, min_gap_atr_ratio=0.3)

# Fewer FVGs detected (only major)
pd_arrays = PD_Arrays(df, min_gap_atr_ratio=0.8)
```

### Adjust Entry Filters
```python
# Stricter entry requirements
entry_engine.min_rr_ratio = 2.0  # Higher RR
entry_engine.min_confidence = 75  # Higher confidence

# More relaxed entry requirements
entry_engine.min_rr_ratio = 1.2
entry_engine.min_confidence = 50
```

### Add Custom Sessions
```python
# In data_loader.py, modify get_session():
def get_session(hour):
    if 2 <= hour < 10:
        return 'Asia'
    elif 8 <= hour < 16:
        return 'London'
    # ... etc
```

---

## Feature Extraction (For ML Training)

The system automatically extracts 10 features per signal:

```
1. fvg_size_atr_ratio     - Gap size vs volatility
2. distance_to_target     - Pips to take profit
3. current_atr            - Current volatility
4. session_encoded        - Trading session (0-2)
5. leg_type_encoded       - Continuation vs Liquidity (0-1)
6. context_type_encoded   - Usual vs Unusual (0-1)
7. risk_reward_ratio      - RR ratio
8. narrative_strength     - Structure quality (0-5)
9. path_quality           - Clean path score (0-100)
10. confidence_base       - Base entry confidence (0-100)
```

### Using ML Model
```python
# Train on historical outcomes
ai.add_training_data(signal, outcome=True, context)
ai.add_training_data(signal, outcome=False, context)
ai.train_model()

# Predict win probability
probability = ai.model.predict_probability(features)
print(f"Win probability: {probability:.1%}")
```

---

## Troubleshooting

### No Signals Generated?
```
Check in this order:
1. ✓ Data loaded?             → Check CSV format
2. ✓ PD arrays detected?      → Lower min_gap_atr_ratio
3. ✓ Trading context valid?   → Check path quality
4. ✓ Entry filters passing?   → Check session, ATR
```

### Too Many Invalid Signals?
```
Solution:
- Increase min_rr_ratio (1.5 → 2.0)
- Increase min_confidence (60 → 75)
- Stricter volatility filter
```

### Unrealistic Backtest Results?
```
Add realistic costs:
- slippage_pips=2.0          (typical 2 pips)
- commission_pips=1.0       (typical 1 pip)
```

---

## Output Files

After running, you get:

1. **Console Output**
   - System analysis summary
   - Backtest metrics
   - Signal details

2. **backtest_trades.csv**
   - Trade-by-trade breakdown
   - Entry/exit prices
   - PnL per trade

---

## Next Steps

### Beginner
1. Run with example data
2. Understand the output
3. Try different parameters
4. Read each module documentation

### Intermediate
1. Feed real market data
2. Analyze signals generated
3. Backtest different settings
4. Compare performance metrics

### Advanced
1. Collect trade outcomes
2. Train ML model
3. Deploy live signals
4. Add broker API integration

---

## Performance Optimization Tips

### Speed Up Analysis
```python
# Process only recent data
df = df.tail(500)  # Last 500 candles

# Reduce detection lookback
pd_arrays = PD_Arrays(df, lookback_fva=10)
```

### Improve Signal Quality
```python
# Stricter filters
entry_engine.min_rr_ratio = 2.5
entry_engine.min_confidence = 80
entry_engine.atr_lookback = 20
```

### Better Context
```python
# Prefer usual context only
context = context_engine.get_trading_context(
    narrative,
    prefer_usual=True  # Ignore unusual context
)
```

---

## Key Files Reference

| File | Purpose | Key Class |
|------|---------|-----------|
| data_loader.py | Load & prep data | `DataLoader` |
| pd_arrays.py | Detect arrays | `PD_Arrays` |
| structure.py | Analyze structure | `StructureAnalyzer` |
| context_engine.py | Define context | `ContextEngine` |
| entry_engine.py | Generate signals | `EntryEngine` |
| ai_model.py | ML integration | `AIModelPipeline` |
| backtester.py | Backtest trades | `Backtester` |
| main.py | Orchestrate system | `TradingSystem` |

---

## Common Use Cases

### Use Case 1: Backtest a Strategy
```python
system = TradingSystem("data.csv")
results = system.run_full_analysis()
print(results['backtest_report'].win_rate)
```

### Use Case 2: Generate Live Signals
```python
# With real-time data
system = TradingSystem("live_data.csv")
results = system.run_full_analysis()
best_signal = entry_engine.get_best_signal(signals)
print(f"Entry: {best_signal.entry_price}")
```

### Use Case 3: Train ML Model
```python
# Collect outcomes from backtesting
for trade in backtester.trades:
    outcome = trade.status == TradeStatus.WON
    ai.add_training_data(signal, outcome, context)
ai.train_model()
```

### Use Case 4: Optimize Parameters
```python
best_wr = 0
best_params = {}
for ratio in [1.0, 1.5, 2.0, 2.5]:
    entry_engine.min_rr_ratio = ratio
    results = system.run_full_analysis()
    wr = results['backtest_report'].win_rate
    if wr > best_wr:
        best_wr = wr
        best_params = {'min_rr_ratio': ratio}
```

---

## Support & Resources

### Reading Documentation
```bash
# Full module documentation
cat README.md

# Code docstrings
python -c "import data_loader; help(data_loader.DataLoader)"
```

### Testing Code
```bash
# Test import all modules
python -c "import *; print('OK')"

# Run with debug logging
PYTHONUNBUFFERED=1 python main.py
```

---

## Version Info
- **Version:** 1.0 Production-Ready
- **Python:** 3.8+
- **Last Update:** January 2024
- **Status:** Fully Functional

---

**Ready to trade? Start with:** `python main.py`

**Questions? Check:** README.md for full documentation
