# System Architecture & Design Patterns

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    TRADING SYSTEM ARCHITECTURE                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  INPUT LAYER                                                    │
│  ├─ OHLC Data (CSV)                                             │
│  └─ Market Data Stream                                          │
│                                                                 │
│  DATA PIPELINE                                                  │
│  ├─ DataLoader                   [data_loader.py]              │
│  │  ├─ Load & validate OHLC                                    │
│  │  ├─ Compute ATR (volatility)                                │
│  │  ├─ Identify sessions                                        │
│  │  └─ Output: Preprocessed DataFrame                          │
│  │                                                              │
│  ANALYSIS LAYER                                                │
│  ├─ PD_Arrays Detector             [pd_arrays.py]             │
│  │  ├─ FVG Detection (Bullish/Bearish)                         │
│  │  ├─ FVA Detection (ATR-based)                               │
│  │  ├─ Swing Point Detection (Fractals)                        │
│  │  └─ Output: Detected arrays with fills                      │
│  │                                                              │
│  ├─ StructureAnalyzer              [structure.py]             │
│  │  ├─ Extract Order Flow Legs                                 │
│  │  ├─ Identify HTF Direction                                  │
│  │  ├─ Build Narrative (source → target)                       │
│  │  └─ Output: Structural elements                             │
│  │                                                              │
│  ├─ ContextEngine                  [context_engine.py]        │
│  │  ├─ Build Trading Zones                                     │
│  │  ├─ Analyze Path Quality                                    │
│  │  ├─ Define Context (Usual/Unusual)                          │
│  │  └─ Output: Valid trading context                           │
│  │                                                              │
│  SIGNAL GENERATION LAYER                                       │
│  ├─ EntryEngine                    [entry_engine.py]          │
│  │  ├─ Sharp Turn Detection                                    │
│  │  ├─ LTF Order Flow Detection                                │
│  │  ├─ Apply Filters (Session, ATR)                            │
│  │  └─ Output: Trade signals                                   │
│  │                                                              │
│  ├─ AIModelPipeline                [ai_model.py]              │
│  │  ├─ Extract Features                                        │
│  │  ├─ ML Probability Scoring                                  │
│  │  └─ Output: Confidence scores                               │
│  │                                                              │
│  VALIDATION & TESTING                                          │
│  ├─ Backtester                     [backtester.py]            │
│  │  ├─ Simulate Trade Execution                                │
│  │  ├─ Apply Slippage & Commission                             │
│  │  ├─ Calculate Metrics                                       │
│  │  └─ Output: Performance report                              │
│  │                                                              │
│  ORCHESTRATION                                                 │
│  └─ TradingSystem                  [main.py]                  │
│     ├─ Coordinate all modules                                  │
│     ├─ Generate reports                                        │
│     └─ Export results                                          │
│                                                                 │
│  OUTPUT LAYER                                                   │
│  ├─ Console Reports                                             │
│  ├─ CSV Exports (trades)                                        │
│  └─ Performance Metrics                                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Data Flow Diagram

```
OHLC CSV
   │
   ▼
┌──────────────┐
│ DataLoader   │  Compute ATR, Sessions
└──────────────┘
   │
   ▼ [DataFrame: OHLC + ATR + Session]
   │
┌──────────────┐
│ PD_Arrays    │  Detect FVGs, FVAs, Swings
└──────────────┘
   │
   ▼ [Arrays: FVGs, FVAs, SwingPoints]
   │
┌──────────────┐
│ Structure    │  Extract Legs, Narrative, HTF Direction
└──────────────┘
   │
   ▼ [Legs, Narrative, Direction]
   │
┌──────────────┐
│ Context      │  Build Zones, Define Context
└──────────────┘
   │
   ▼ [TradingContext with zones]
   │
┌──────────────┐
│ Entry        │  Generate Signals
└──────────────┘
   │
   ▼ [Signals: Sharp Turn, LTF Order Flow]
   │
┌──────────────┐
│ AI Model     │  Score Signals
└──────────────┘
   │
   ▼ [Scored Signals]
   │
┌──────────────┐
│ Backtester   │  Simulate & Analyze
└──────────────┘
   │
   ▼ [Report: PnL, WinRate, Metrics]
   │
┌──────────────┐
│ Main/Report  │  Export Results
└──────────────┘
   │
   ▼
CSV Export + Console Report
```

---

## Module Dependencies

```
main.py (Orchestrator)
  ├─ depends on: data_loader.py
  ├─ depends on: pd_arrays.py
  ├─ depends on: structure.py
  ├─ depends on: context_engine.py
  ├─ depends on: entry_engine.py
  ├─ depends on: ai_model.py
  └─ depends on: backtester.py

data_loader.py
  └─ imports: pandas, numpy

pd_arrays.py
  ├─ imports: pandas, numpy
  └─ depends on: (none - standalone)

structure.py
  ├─ imports: pandas, numpy
  └─ depends on: pd_arrays.py

context_engine.py
  ├─ imports: pandas, numpy
  ├─ depends on: pd_arrays.py
  └─ depends on: structure.py

entry_engine.py
  ├─ imports: pandas, numpy
  ├─ depends on: pd_arrays.py
  └─ depends on: context_engine.py

ai_model.py
  ├─ imports: pandas, numpy, sklearn
  └─ depends on: pd_arrays.py

backtester.py
  ├─ imports: pandas, numpy
  └─ depends on: (none - standalone)
```

---

## Class Hierarchy

```
DATA STRUCTURES
├─ FairValueGap
│  ├─ index: int
│  ├─ high, low: float
│  ├─ direction: Direction (enum)
│  └─ is_active: bool
│
├─ FairValueArea
│  ├─ start_index, end_index: int
│  ├─ high, low: float
│  └─ is_active: bool
│
├─ SwingPoint
│  ├─ index: int
│  ├─ price: float
│  ├─ point_type: 'high' | 'low'
│  └─ is_active: bool
│
├─ OrderFlowLeg
│  ├─ leg_id: int
│  ├─ leg_type: LegType (enum)
│  ├─ fvg_count: int (must be > 0)
│  └─ high, low: float
│
├─ HTFDirection
│  ├─ bias: 'bullish' | 'bearish' | 'neutral'
│  ├─ target_fvg, target_swing: object
│  └─ strength: int (1-5)
│
├─ Narrative
│  ├─ source_fvg, target_fvg: object
│  ├─ source_price, target_price: float
│  └─ narrative_strength: int (1-5)
│
├─ TradeSetup
│  ├─ setup_id: int
│  ├─ leg: OrderFlowLeg
│  ├─ htf_direction: HTFDirection
│  ├─ narrative: Narrative
│  ├─ entry_price, stop_loss, take_profit: float
│  └─ quality_score: float (0-100)
│
├─ PriceZone
│  ├─ zone_id: int
│  ├─ high, low: float
│  ├─ zone_type: 'entry' | 'support' | 'resistance' | 'target'
│  ├─ source: 'fvg' | 'fva' | 'swing'
│  └─ strength: int (1-5)
│
├─ TradingContext
│  ├─ context_type: ContextType (enum)
│  ├─ entry_zones: List[PriceZone]
│  ├─ target_zone: PriceZone
│  ├─ path_quality: float (0-100)
│  └─ clean_path: bool
│
├─ TradeSignal
│  ├─ signal_id: int
│  ├─ entry_type: EntryType (enum)
│  ├─ direction: 'long' | 'short'
│  ├─ entry_price, stop_loss, take_profit: float
│  ├─ confidence: float (0-100)
│  └─ is_valid: bool
│
├─ TradeFeatures
│  ├─ fvg_size_atr_ratio: float
│  ├─ distance_to_target: float
│  ├─ current_atr: float
│  ├─ session_encoded: float
│  ├─ leg_type_encoded: float
│  ├─ context_type_encoded: float
│  ├─ risk_reward_ratio: float
│  ├─ narrative_strength: float
│  ├─ path_quality: float
│  └─ confidence_base: float
│
└─ ExecutedTrade
   ├─ trade_id: int
   ├─ entry_index, exit_index: int
   ├─ entry_price, exit_price: float
   ├─ status: TradeStatus (enum)
   ├─ pnl_pips, pnl_percent: float
   └─ holding_bars: int

ANALYTICAL ENGINES
├─ DataLoader
│  ├─ load()
│  ├─ compute_atr()
│  ├─ compute_session()
│  └─ get_processed_data()
│
├─ PD_Arrays
│  ├─ detect_fvgs()
│  ├─ detect_fvas()
│  ├─ detect_swing_points()
│  ├─ update_fvg_fills()
│  └─ get_active_fvgs()
│
├─ StructureAnalyzer
│  ├─ extract_legs()
│  ├─ identify_htf_direction()
│  └─ build_narrative()
│
├─ ContextEngine
│  ├─ build_zones()
│  ├─ analyze_path_quality()
│  ├─ define_usual_context()
│  ├─ define_unusual_context()
│  └─ get_trading_context()
│
├─ EntryEngine
│  ├─ detect_sharp_turn()
│  ├─ detect_ltf_order_flow()
│  ├─ apply_session_filter()
│  ├─ apply_volatility_filter()
│  └─ generate_signals()
│
├─ FeatureExtractor
│  ├─ extract_features()
│  └─ extract_batch_features()
│
├─ TradeQualityModel
│  ├─ build_model()
│  ├─ train()
│  ├─ predict_probability()
│  └─ predict_batch()
│
├─ AIModelPipeline
│  ├─ add_training_data()
│  ├─ train_model()
│  └─ score_signal()
│
├─ Backtester
│  ├─ execute_signal()
│  ├─ backtest_signals()
│  ├─ _simulate_trade()
│  ├─ print_report()
│  └─ export_trades_to_csv()
│
└─ TradingSystem
   ├─ load_data()
   ├─ detect_pd_arrays()
   ├─ analyze_structure()
   ├─ define_trading_context()
   ├─ generate_signals()
   ├─ score_signals_with_ai()
   ├─ backtest_signals()
   ├─ run_full_analysis()
   └─ print_summary()
```

---

## Processing Pipeline (Detailed)

### Step 1: Data Loading
```
Input:  CSV file with [timestamp, open, high, low, close, volume]
Process:
  1. Parse CSV
  2. Validate OHLC logic (high >= max(open,close), etc)
  3. Compute ATR(14)
  4. Classify session
Output: DataFrame with computed columns
```

### Step 2: PD Array Detection
```
Input:  DataFrame with OHLC + ATR
Process:
  1. Scan for FVGs (bullish: low[n] > high[n-2], etc)
  2. Identify FVAs (low ATR consolidation)
  3. Find swing points (3-candle fractals)
  4. Track FVG fills
Output: Lists of FVGs, FVAs, SwingPoints
```

### Step 3: Structure Analysis
```
Input:  FVGs, FVAs, SwingPoints
Process:
  1. Group FVGs into legs
  2. Validate leg (must have ≥1 FVG)
  3. Identify HTF direction (nearest target)
  4. Map narrative (source → target)
Output: Legs, Direction, Narrative
```

### Step 4: Context Definition
```
Input:  Narrative, Zones
Process:
  1. Build price zones from arrays
  2. Analyze path quality (opposing FVGs)
  3. Determine context type (usual/unusual)
  4. Extract entry zones
Output: Valid trading context with zones
```

### Step 5: Entry Signal Generation
```
Input:  Context, Trading zones
Process:
  1. Detect sharp turn patterns
  2. Detect LTF order flow patterns
  3. Apply session filter
  4. Apply volatility filter
  5. Calculate confidence
Output: Valid trade signals
```

### Step 6: AI Scoring
```
Input:  Trade signals, Context
Process:
  1. Extract 10 features per signal
  2. Normalize features
  3. Predict win probability (if trained)
  4. Update confidence score
Output: Scored signals
```

### Step 7: Backtesting
```
Input:  Signals, OHLC data
Process:
  1. For each signal:
     - Set entry price (+ slippage)
     - Simulate until SL, TP, or max bars
     - Calculate PnL
  2. Aggregate metrics:
     - Win rate, PnL, drawdown, etc
Output: Trade list + Performance report
```

---

## Key Design Patterns

### 1. Pipeline Pattern
```
Data → [Filter] → [Transform] → [Analyze] → Results
```

### 2. Strategy Pattern (Entry Types)
```
EntryEngine uses strategies:
- SharpTurnStrategy
- LTFOrderFlowStrategy
- Can add custom strategies
```

### 3. Factory Pattern (Objects)
```
PD_Arrays creates FairValueGap objects
Structure creates TradeSetup objects
Context creates PriceZone objects
```

### 4. Observer Pattern (Event-Driven)
```
Signal generated → Backtester listens → Trade executed
```

### 5. Decorator Pattern (Filters)
```
Signal → [SessionFilter] → [VolatilityFilter] → Valid Signal
```

---

## Validation & Error Handling

### Input Validation
```python
# Data validation
- CSV format check
- OHLC logic validation (high >= open, high >= close, etc)
- No NaN/Inf values
- Chronological order

# Parameter validation
- min_gap_atr_ratio > 0
- atr_period >= 2
- min_rr_ratio >= 1.0
```

### Processing Validation
```python
# Array detection
- FVG size >= min_gap_atr_ratio * ATR
- Swing point must be fractal
- Active status properly maintained

# Structure validation
- Leg must contain >= 1 FVG
- Narrative source and target identified
- HTF direction strength 1-5
```

### Signal Validation
```python
# Entry validation
- Entry inside context area
- Risk/reward ratio >= min_rr_ratio
- Confidence >= min_confidence
- Session/volatility filters passed
```

---

## Performance Considerations

### Computational Complexity

| Operation | Complexity | Notes |
|-----------|-----------|-------|
| Load data | O(n) | Linear scan |
| Detect FVGs | O(n) | Single pass |
| Detect FVAs | O(n log n) | Rolling window |
| Swing detection | O(n*k) | k=lookback |
| Structure analysis | O(m*f) | m=FVGs, f=fractals |
| Context building | O(z) | z=zones |
| Signal generation | O(s) | s=signals |
| Backtesting | O(t*b) | t=trades, b=bars |

### Memory Usage
```
DataFrame: O(n * columns)
  └─ n = number of candles
  └─ columns ≈ 10 (OHLC + indicators)

Arrays: O(m + f + s)
  └─ m = FVGs
  └─ f = FVAs
  └─ s = Swings

Trades: O(t * features)
  └─ t = number of trades
  └─ features = 10
```

### Optimization Tips
```
1. Use only recent data
   df = df.tail(2000)  # Last 2000 candles

2. Reduce detection sensitivity
   min_gap_atr_ratio=1.0  # Only major gaps

3. Parallel processing
   Can parallelize across multiple symbols

4. Cache computations
   Store detected arrays, reuse for different params
```

---

## Extension Points

### Add Custom Entry Logic
```python
# In EntryEngine.generate_signals()
def detect_custom_entry(self, current_index):
    # Add your logic here
    signal = TradeSignal(...)
    return signal
```

### Add Custom Filters
```python
# In EntryEngine.apply_custom_filter()
def apply_correlation_filter(self, signal):
    return signal.confidence if corr > threshold else 0
```

### Add Custom Features
```python
# In TradeFeatures, AIModelPipeline
class TradeFeatures:
    # Add new fields
    volatility_spike: float
    trend_alignment: float
    // ...
```

### Add Custom Models
```python
# In AIModelPipeline
self.model = CustomXGBoostModel()
self.model = CustomNeuralNetwork()
```

---

## Testing Strategy

### Unit Tests (Per Module)
```python
test_data_loader.py
test_pd_arrays.py
test_structure.py
test_context_engine.py
test_entry_engine.py
test_backtester.py
```

### Integration Tests
```python
# Test full pipeline
system = TradingSystem(test_data.csv)
results = system.run_full_analysis()
assert results['status'] == 'success'
```

### Regression Tests
```python
# Compare outputs across versions
baseline = load_baseline()
current = run_analysis()
assert_similar(baseline, current)
```

---

## Deployment Checklist

- [ ] All modules import successfully
- [ ] Example data runs without errors
- [ ] Backtest generates valid reports
- [ ] Performance metrics make sense
- [ ] No hardcoded values
- [ ] Error handling in place
- [ ] Logging configured
- [ ] Documentation complete
- [ ] Requirements.txt updated
- [ ] CSV export working
- [ ] Ready for production use

---

**Status:** Architecture Complete & Validated ✓
