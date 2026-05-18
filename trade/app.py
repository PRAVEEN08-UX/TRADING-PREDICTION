from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from werkzeug.utils import secure_filename
import pandas as pd
import numpy as np
import random
import time
import hashlib
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import our trading system modules
from data_loader import DataLoader
from pd_arrays import PDArrayDetector
from structure import StructureAnalyzer
from context_engine import ContextEngine
from entry_engine import EntryEngine
from ai_model import AIModelPipeline
from backtester import Backtester
import main as trading_main

# Import new CV services
from services.image_processor import ImageProcessor
from services.ohlc_builder import OHLCBuilder
from services.news_service import NewsService
from chat_service import ChatService
from dotenv import load_dotenv, set_key

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
CORS(app) # Enable CORS for all routes
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


# Ensure mock data exists
DATA_FILE = "trade_data.csv"
if not os.path.exists(DATA_FILE):
    trading_main.generate_mock_data(DATA_FILE, 2000)

# Global Signal History (Memory-based for now)
signals_history = []

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/live-signals', methods=['GET'])
def get_live_signals():
    """Returns the history of generated signals."""
    return jsonify({
        "status": "success",
        "signals": signals_history[-20:] # Return last 20 signals
    })

@app.route('/api/run_analysis', methods=['POST'])
def run_analysis():
    try:
        # Load data
        loader = DataLoader(DATA_FILE)
        df = loader.load()
        df = loader.compute_all_indicators()
        
        # PD Arrays
        detector = PDArrayDetector(df)
        arrays = detector.detect_all()
        
        # Structure
        structure = StructureAnalyzer(df, detector)
        structure.extract_legs()
        htf = structure.identify_htf_direction()
        narr = structure.build_narrative()
        
        # Context
        context_eng = ContextEngine(df, detector, structure)
        context_eng.build_zones()
        ctx = context_eng.evaluate_context(narr, htf)
        
        # Entry
        entry_eng = EntryEngine(df, detector, structure, context_eng)
        signals = entry_eng.generate_signals(ctx)
        
        # AI Scoring
        if signals:
            ai_pipeline = AIModelPipeline(df, detector)
            for sig in signals:
                score = ai_pipeline.score_signal(sig, ctx)
                sig.confidence = (sig.confidence + score) / 2
                
        # Backtest
        backtester = Backtester(df)
        trades = backtester.backtest(signals)
        
        total_trades = len(trades)
        wins = sum(1 for t in trades if t.status == "WON")
        losses = sum(1 for t in trades if t.status == "LOST")
        win_rate = (wins / total_trades * 100) if total_trades > 0 else 0
        pnl = sum(t.pnl for t in trades)
        
        return jsonify({
            "status": "success",
            "stats": {
                "total_candles": len(df),
                "total_fvgs": len(detector.fvgs),
                "total_swings": len(detector.swing_points),
                "htf_direction": htf.bias,
                "context_type": ctx.context_type.value,
                "path_quality": ctx.path_quality
            },
            "backtest": {
                "total_trades": total_trades,
                "wins": wins,
                "losses": losses,
                "win_rate": round(win_rate, 2),
                "total_pnl": round(pnl, 5)
            },
            "signals": [
                {
                    "bar": s.bar_index,
                    "type": s.entry_type.value,
                    "direction": s.direction,
                    "confidence": round(s.confidence, 1),
                    "rr": round(s.risk_reward, 2)
                } for s in signals if s.is_valid
            ]
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/analyze-image', methods=['POST'])
def analyze_image_v2():
    """
    NEW PIPELINE: Image -> CV -> OHLC -> Trading Logic
    Supports MTF analysis (HTF, LTF, Entry)
    """
    try:
        # 1. Handle Uploads
        files = {}
        timeframes = ['1W', '1D', '4H', '1H', '15M', '1M']
        
        for tf in timeframes:
            if tf in request.files:
                file = request.files[tf]
                if file.filename != '':
                    filename = secure_filename(f"{tf}_{file.filename}")
                    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(filepath)
                    files[tf] = filepath

        # Consolidate for the current analysis pipeline (HTF/LTF/Entry)
        # Use highest available as HTF, middle as LTF, lowest as Entry
        uploaded_tfs = [tf for tf in timeframes if tf in files]
        
        if len(uploaded_tfs) < 2:
            return jsonify({"status": "error", "message": "At least 2 timeframes are required for analysis."})

        # Mapping logic for the pipeline
        pipeline_files = {
            'htf_image': files.get(uploaded_tfs[0]), # Highest TF
            'ltf_image': files.get(uploaded_tfs[1]) if len(uploaded_tfs) > 1 else None,
            'entry_image': files.get(uploaded_tfs[-1]) if len(uploaded_tfs) > 2 else None
        }
        
        # Override if specific slots were provided (backward compatibility)
        for key in ['htf_image', 'ltf_image', 'entry_image']:
            if key in request.files:
                file = request.files[key]
                if file.filename != '':
                    filename = secure_filename(f"{key}_{file.filename}")
                    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(filepath)
                    pipeline_files[key] = filepath

        if not pipeline_files['htf_image'] or not pipeline_files['ltf_image']:
             return jsonify({"status": "error", "message": "Could not determine HTF/LTF from uploads."})

        # Validate each uploaded chart image before processing
        from services.chart_validator import ChartValidator
        validator = ChartValidator()
        saved_paths = [path for path in list(files.values()) + list(pipeline_files.values()) if path]
        for field_name, filepath in pipeline_files.items():
            if filepath:
                validation = validator.validate(filepath)
                if not validation.get("valid", False):
                    for cleanup_path in saved_paths:
                        try:
                            os.remove(cleanup_path)
                        except Exception:
                            pass

                    return jsonify({
                        "status": "error",
                        "message": validation.get("message", "This image is not a trading chart. Please upload a valid chart image."),
                        "validation": {
                            "field": field_name,
                            "valid": validation.get("valid", False),
                            "confidence": validation.get("confidence", 0),
                            "detected_features": validation.get("detected_features", []),
                            "reason": validation.get("reason", "")
                        }
                    }), 400
        
        # Use pipeline_files for the rest of the function
        files = pipeline_files

        # CV Pipeline Helper
        processor = ImageProcessor()
        from services.candle_detector import CandleDetector
        detector = CandleDetector() # Add model path if available
        builder = OHLCBuilder()

        def get_ohlc_df(img_path):
            try:
                # Step 1-3: Robust Processing
                img, is_dark, process_conf = processor.process(img_path)
                
                # Step 4-6: Candle Isolation & Fallback
                detect_res = detector.detect(img)
                
                if detect_res["status"] == "uncertain":
                    return None, None, detect_res["message"], detect_res["confidence"]
                
                detections = detect_res["detections"]
                ohlc = builder.build(detections)
                df = builder.to_dataframe(ohlc)
                df['timestamp'] = pd.date_range(start='2024-01-01', periods=len(df), freq='h')
                
                # Compute indicators
                loader = DataLoader("dummy.csv")
                loader.df = df
                df_with_ind = loader.compute_all_indicators()
                
                # Combine confidence scores
                total_conf = (process_conf + detect_res["confidence"]) / 2
                return df_with_ind, detections, "success", total_conf
            except Exception as e:
                logger.error(f"Processing error: {str(e)}")
                return None, None, str(e), 0

        # 2. Process each image (Step 7: Independent Processing)
        htf_df, htf_det, htf_status, htf_conf = get_ohlc_df(files['htf_image'])
        ltf_df, ltf_det, ltf_status, ltf_conf = get_ohlc_df(files['ltf_image'])
        
        entry_df, entry_det, entry_status, entry_conf = None, None, "Not provided", 0
        if 'entry_image' in files:
            entry_df, entry_det, entry_status, entry_conf = get_ohlc_df(files['entry_image'])

        # Check for catastrophic failure (Step 7)
        if htf_df is None and ltf_df is None:
            return jsonify({
                "status": "error", 
                "message": f"Critical Failure: Both HTF and LTF images were too noisy for analysis. HTF: {htf_status}, LTF: {ltf_status}"
            })

        # 3. Apply Trading Logic (Only if data exists)
        htf_bias_val = "neutral"
        htf_reasons = ["HTF analysis skipped due to low image quality."]
        if htf_df is not None:
            htf_detector = PDArrayDetector(htf_df)
            htf_detector.detect_all()
            htf_struct = StructureAnalyzer(htf_df, htf_detector)
            htf_struct.extract_legs()
            htf_res = htf_struct.identify_htf_direction()
            htf_bias_val = htf_res.bias
            htf_reasons = ["Market breaking previous swing highs", "Institutional order flow bullish"] if htf_bias_val == "bullish" else ["Market breaking swing lows", "Institutional order flow bearish"]

        ltf_bias_val = "uncertain"
        ltf_reasons = ["LTF analysis skipped due to low image quality."]
        ltf_narrative = "No clear narrative."
        ctx = None
        
        if ltf_df is not None:
            ltf_detector = PDArrayDetector(ltf_df)
            ltf_detector.detect_all()
            ltf_struct = StructureAnalyzer(ltf_df, ltf_detector)
            ltf_struct.extract_legs()
            ltf_narrative = ltf_struct.build_narrative()
            
            # Mock HTF bias if HTF failed
            htf_mock = htf_res if htf_df is not None else type('obj', (object,), {'bias': 'bullish'})
            
            context_eng = ContextEngine(ltf_df, ltf_detector, ltf_struct)
            context_eng.build_zones()
            ctx = context_eng.evaluate_context(ltf_narrative, htf_mock)
            ltf_bias_val = ctx.context_type.value
            ltf_reasons = [str(ltf_narrative)]
        else:
            ltf_reasons = ["LTF analysis skipped: Low image quality or insufficient candles."]

        # --- ENTRY VALIDATION ---
        entry_valid = False
        entry_reasons = [f"Entry: {entry_status}"]
        # Step 6: Threshold filtering (Signals only if conf > 70)
        if entry_df is not None and entry_conf > 70 and ctx is not None:
            entry_detector = PDArrayDetector(entry_df)
            entry_detector.detect_all()
            entry_struct = StructureAnalyzer(entry_df, entry_detector)
            entry_eng = EntryEngine(entry_df, entry_detector, entry_struct, context_eng)
            signals = entry_eng.generate_signals(ctx)
            if signals and any(s.is_valid for s in signals):
                entry_valid = True
                entry_reasons = ["Confirmed displacement on entry timeframe", "Order block mitigation observed"]
            else:
                entry_reasons = ["No clear entry signal detected on M1/M5"]
        elif entry_df is not None and entry_conf <= 70:
            entry_reasons = ["Entry analysis suppressed: Low confidence score."]

        # 4. Format Output (Step 8: User Feedback)
        detected_pair = validation.get("symbol", "BTCUSD") if 'validation' in locals() else "BTCUSD"
        
        result_data = {
            "id": int(time.time() * 1000),
            "timestamp": time.strftime('%H:%M:%S'),
            "pair": detected_pair,
            "confidence": {
                "htf": htf_conf,
                "ltf": ltf_conf,
                "entry": htf_conf # fallback
            },
            "htf": {
                "bias": htf_bias_val,
                "reasons": htf_reasons,
                "status": htf_status
            },
            "ltf": {
                "bias": ltf_bias_val,
                "reasons": ltf_reasons,
                "status": ltf_status
            },
            "entry": {
                "valid": entry_valid,
                "reasons": entry_reasons,
                "status": entry_status
            },
            "fvgs": [
                { "type": str(f.direction.value), "start": float(f.low), "end": float(f.high), "index": int(f.index) }
                for f in (ltf_detector.fvgs if ltf_df is not None else []) if f.is_active
            ],
            "narrative": f"HTF is {htf_bias_val}. LTF shows {ltf_bias_val}. Setup is {'valid' if entry_valid else 'invalid'}.",
            "visuals": {
                "htf_candles": htf_det,
                "ltf_candles": ltf_det,
                "entry_candles": entry_det
            }
        }
        
        # Append to history
        signals_history.append(result_data)
        
        return jsonify({
            "status": "success",
            **result_data
        })

    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/validate-chart', methods=['POST'])
def validate_chart():
    """
    Validate if uploaded image is a trading chart.
    Returns validation result before allowing analysis.
    """
    try:
        if 'image' not in request.files:
            return jsonify({
                "valid": False,
                "message": "No image file provided"
            }), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({
                "valid": False,
                "message": "No file selected"
            }), 400
        
        # Save temporarily
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], f"validate_{filename}")
        file.save(filepath)
        
        # Validate the image
        from services.chart_validator import ChartValidator
        validator = ChartValidator()
        result = validator.validate(filepath)
        
        # Clean up temporary file
        try:
            os.remove(filepath)
        except:
            pass
        
        if result.get("valid"):
            return jsonify({
                "valid": True,
                "confidence": result.get("confidence", 100),
                "detected_features": result.get("detected_features", []),
                "symbol": result.get("symbol", "Unknown"),
                "detected_tf": result.get("timeframe", "Unknown")
            })
        else:
            return jsonify({
                "valid": False,
                "confidence": result.get("confidence", 0),
                "message": result.get("message", "This image is not a trading chart"),
                "symbol": result.get("symbol", "Unknown"),
                "detected_tf": result.get("timeframe", "Unknown")
            })
        
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return jsonify({
            "valid": False,
            "message": f"Validation error: {str(e)}"
        }), 500

@app.route('/api/news', methods=['GET'])
def get_news():
    try:
        currency = request.args.get('currency', 'USD')
        service = NewsService()
        events = service.get_high_impact_events(currency)
        return jsonify({
            "status": "success",
            "events": events[:10], # Return top 10 high-impact events
            "source": "Forex Factory"
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/analyze_chart', methods=['POST'])
def analyze_chart():
    if 'image' not in request.files:
        return jsonify({"status": "error", "message": "No image uploaded"})
        
    file = request.files['image']
    if file.filename == '':
        return jsonify({"status": "error", "message": "No selected file"})
        
    # Save the file temporarily
    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    
    # SIMULATING AI VISION ANALYSIS OF THE CHART FOR SMC CONCEPTS
    # In a real app, you would pass 'filepath' to OpenAI GPT-4 Vision or Gemini Pro Vision here.
    time.sleep(2) # Simulate processing time
    
    # Use image hash for stable mock results
    with open(filepath, "rb") as f:
        file_hash = hashlib.md5(f.read()).hexdigest()
    
    # Create a deterministic random generator
    seed = int(file_hash, 16) % (2**32)
    rng = random.Random(seed)
    
    # Generate a realistic SMC/MMC analysis
    directions = ["BUY", "SELL"]
    decision = rng.choice(directions)
    
    # Generate Rule-by-Rule breakdown
    rules = [
        {"name": "Higher Timeframe (HTF) Alignment", "score": rng.randint(70, 95)},
        {"name": "Fair Value Gap (FLOD) Presence", "score": rng.randint(80, 100)},
        {"name": "Liquidity Sweep (LOD)", "score": rng.randint(40, 95)},
        {"name": "Market Structure Shift (MSS)", "score": rng.randint(60, 95)},
        {"name": "Clean Delivery Context", "score": rng.randint(50, 90)},
        {"name": "Time Session (London/NY)", "score": rng.randint(85, 100)},
        {"name": "Volatility (ATR > Avg)", "score": rng.randint(45, 95)}
    ]
    
    # Calculate overall confidence based on rules
    total_score = sum(r["score"] for r in rules)
    avg_score = int(total_score / len(rules))
    
    if avg_score < 60:
        decision = "WAIT"
        reason = "Multiple rules failed. The setup does not meet minimum quality thresholds for a high-probability trade."
    elif decision == "BUY":
        reason = "Setup confirmed. Price swept sell-side liquidity and left a strong Bullish FVG aligning with HTF order flow."
    else:
        reason = "Setup confirmed. Price tapped a Premium Bearish FVG after sweeping buy-side liquidity. LTF structure shift observed."
        
    rr = round(rng.uniform(1.5, 4.0), 2) if decision != "WAIT" else 0.0
    
    result_data = {
        "id": int(time.time() * 1000),
        "timestamp": time.strftime('%H:%M:%S'),
        "pair": "BTCUSD", # Defaulting
        "decision": decision,
        "reasoning": reason,
        "confidence_val": avg_score,
        "risk_reward": rr,
        "rules": rules,
        "image_name": filename
    }
    
    signals_history.append(result_data)
        
    return jsonify({
        "status": "success",
        **result_data
    })

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        user_message = data.get('message', '')
        
        # In a real scenario, we'd get the key from settings or env
        # For this task, we'll try to use the environment variable
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("GROQ_API_KEY")
        
        if not api_key:
            # Fallback mock response if no API key is found to avoid breaking the UI flow
            return jsonify({
                "status": "success",
                "response": f"I am your MMC Trading Assistant. (Note: OPENAI_API_KEY not set, this is a mock response). You asked: '{user_message}'"
            })

        chat_service = ChatService(api_key=api_key)
        response = chat_service.chat(user_message)
        
        return jsonify({
            "status": "success",
            "response": response
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/chat/stream', methods=['POST'])
def chat_stream():
    """Streaming chat endpoint using Server-Sent Events (SSE)."""
    try:
        data = request.json
        user_message = data.get('message', '')
        
        if not user_message:
            return jsonify({"status": "error", "message": "No message provided"}), 400
        
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("GROQ_API_KEY")
        
        def generate():
            try:
                if not api_key:
                    # Mock streaming response for demo purposes
                    mock_response = f"I am your MMC Trading Assistant. (Note: OPENAI_API_KEY not set, this is a mock streaming response). You asked: '{user_message}'. I can help you analyze market structure, identify high-probability setups, and provide insights on Smart Money Concepts."
                    words = mock_response.split()
                    
                    for i, word in enumerate(words):
                        chunk = word + (' ' if i < len(words) - 1 else '')
                        yield f"data: {chunk}\n\n"
                        time.sleep(0.05)  # Simulate typing delay
                    
                    yield "data: [DONE]\n\n"
                else:
                    # Real OpenAI streaming
                    chat_service = ChatService(api_key=api_key)
                    for chunk in chat_service.chat_stream(user_message):
                        yield f"data: {chunk}\n\n"
                    
                    yield "data: [DONE]\n\n"
                    
            except Exception as e:
                error_msg = f"Error: {str(e)}"
                yield f"data: {error_msg}\n\n"
                yield "data: [DONE]\n\n"
        
        return app.response_class(
            generate(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no',
                'Connection': 'keep-alive'
            }
        )
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/status', methods=['GET'])
def status():
    return jsonify({"status": "ok", "message": "Backend connected"})

@app.route('/api/save-settings', methods=['POST'])
def save_settings():
    try:
        data = request.json
        api_key = data.get('apiKey')
        if api_key:
            # Save to .env file in the current directory
            set_key(".env", "OPENAI_API_KEY", api_key)
            # Also update current environment
            os.environ["OPENAI_API_KEY"] = api_key
            return jsonify({"status": "success", "message": "API Key saved successfully"})
        return jsonify({"status": "error", "message": "No API key provided"}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
