"""
AI Model Module - Machine Learning integration layer

Implements:
1. Feature extraction from trading data
2. ML model for trade quality probability scoring
3. Model training and prediction
4. Preparation for future AI-driven trading system
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import logging

logger = logging.getLogger(__name__)


@dataclass
class TradeFeatures:
    """
    Feature vector for ML model.
    
    Features include:
    - FVG size (normalized by ATR)
    - Distance to target (pips)
    - Current ATR (volatility)
    - Session indicator
    - Leg type (continuation vs liquidity seeking)
    - Context type (usual vs unusual)
    - Risk/Reward ratio
    - Narrative strength
    """
    fvg_size_atr_ratio: float
    distance_to_target: float
    current_atr: float
    session_encoded: float  # London=0, NY=1, Other=2
    leg_type_encoded: float  # Continuation=0, Liquidity=1
    context_type_encoded: float  # Usual=0, Unusual=1
    risk_reward_ratio: float
    narrative_strength: float
    path_quality: float
    confidence_base: float
    
    def to_array(self) -> np.ndarray:
        """Convert features to numpy array for model."""
        return np.array([
            self.fvg_size_atr_ratio,
            self.distance_to_target,
            self.current_atr,
            self.session_encoded,
            self.leg_type_encoded,
            self.context_type_encoded,
            self.risk_reward_ratio,
            self.narrative_strength,
            self.path_quality,
            self.confidence_base
        ]).reshape(1, -1)
    
    @staticmethod
    def feature_names() -> List[str]:
        """Get feature names for model interpretation."""
        return [
            'fvg_size_atr_ratio',
            'distance_to_target',
            'current_atr',
            'session_encoded',
            'leg_type_encoded',
            'context_type_encoded',
            'risk_reward_ratio',
            'narrative_strength',
            'path_quality',
            'confidence_base'
        ]


class FeatureExtractor:
    """
    Extract features from trading signals and PD arrays.
    """
    
    def __init__(self, df: pd.DataFrame, pd_arrays_obj, 
                 atr_column: str = 'atr'):
        """
        Initialize FeatureExtractor.
        
        Args:
            df: DataFrame with OHLC data
            pd_arrays_obj: PD_Arrays object
            atr_column: Name of ATR column
        """
        self.df = df
        self.pd_arrays = pd_arrays_obj
        self.atr_column = atr_column
    
    def extract_features(self, signal, trading_context) -> TradeFeatures:
        """
        Extract feature vector from trade signal and context.
        
        Args:
            signal: TradeSignal object
            trading_context: TradingContext object
            
        Returns:
            TradeFeatures object
        """
        current_idx = len(self.df) - 1
        current_candle = self.df.iloc[current_idx]
        current_atr = current_candle.get(self.atr_column, 1.0)
        
        # 1. FVG size relative to ATR
        fvg_sizes = [f.size for f in self.pd_arrays.get_active_fvgs()]
        avg_fvg_size = np.mean(fvg_sizes) if fvg_sizes else 0
        fvg_size_atr_ratio = avg_fvg_size / current_atr if current_atr > 0 else 0
        
        # 2. Distance to target
        if trading_context.target_zone:
            distance = abs(signal.take_profit - signal.entry_price)
        else:
            distance = 0
        
        # 3. Session encoding
        session = current_candle.get('session', 'Unknown')
        session_encoded = self._encode_session(session)
        
        # 4. Leg type encoding
        if hasattr(signal.signal_details, 'get'):
            leg_type = signal.signal_details.get('strategy', 'unknown')
            leg_type_encoded = 0 if 'continuation' in leg_type else 1
        else:
            leg_type_encoded = 0.5
        
        # 5. Context type encoding
        context_encoded = 0 if trading_context.context_type.value == 'usual' else 1
        
        # 6. Narrative strength (0-100 scale)
        narrative_strength = trading_context.narrative_alignment / 100
        
        # 7. Path quality
        path_quality = trading_context.path_quality / 100
        
        # 8. Confidence base
        confidence_base = signal.confidence / 100
        
        features = TradeFeatures(
            fvg_size_atr_ratio=fvg_size_atr_ratio,
            distance_to_target=distance,
            current_atr=current_atr,
            session_encoded=session_encoded,
            leg_type_encoded=leg_type_encoded,
            context_type_encoded=context_encoded,
            risk_reward_ratio=signal.risk_reward,
            narrative_strength=narrative_strength,
            path_quality=path_quality,
            confidence_base=confidence_base
        )
        
        return features
    
    def _encode_session(self, session: str) -> float:
        """Encode session as number."""
        if session == 'London':
            return 0.0
        elif session == 'New_York':
            return 1.0
        else:
            return 2.0
    
    def extract_batch_features(self, signals: List,
                               trading_context) -> np.ndarray:
        """
        Extract features for multiple signals.
        
        Args:
            signals: List of TradeSignal objects
            trading_context: TradingContext object
            
        Returns:
            Array of shape (n_signals, n_features)
        """
        features_list = []
        for signal in signals:
            features = self.extract_features(signal, trading_context)
            features_list.append(features.to_array())
        
        if features_list:
            return np.vstack(features_list)
        else:
            return np.array([]).reshape(0, 10)


class TradeQualityModel:
    """
    ML model for predicting trade quality probability.
    
    Trained on historical trade outcomes to predict
    probability of successful trades.
    """
    
    def __init__(self, model_type: str = 'random_forest'):
        """
        Initialize model.
        
        Args:
            model_type: 'random_forest' or 'gradient_boosting'
        """
        self.model_type = model_type
        self.model = None
        self.scaler = StandardScaler()
        self.is_trained = False
        self.feature_importances = {}
    
    def build_model(self):
        """Build ML model architecture."""
        if self.model_type == 'random_forest':
            self.model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            )
        elif self.model_type == 'gradient_boosting':
            self.model = GradientBoostingClassifier(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=42
            )
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
        
        logger.info(f"Built {self.model_type} model")
    
    def train(self, X: np.ndarray, y: np.ndarray,
              test_size: float = 0.2):
        """
        Train model on historical data.
        
        Args:
            X: Feature array of shape (n_samples, n_features)
            y: Labels array of shape (n_samples,) - 1 for winning trades, 0 for losing
            test_size: Train/test split ratio
        """
        if X.shape[0] < 10:
            logger.warning("Not enough training samples. Skipping training.")
            return
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Build and train model
        if self.model is None:
            self.build_model()
        
        self.model.fit(X_train_scaled, y_train)
        
        # Evaluate
        train_score = self.model.score(X_train_scaled, y_train)
        test_score = self.model.score(X_test_scaled, y_test)
        
        self.is_trained = True
        
        # Store feature importances
        if hasattr(self.model, 'feature_importances_'):
            feature_names = TradeFeatures.feature_names()
            self.feature_importances = dict(zip(
                feature_names,
                self.model.feature_importances_
            ))
        
        logger.info(f"Model trained. Train score: {train_score:.3f}, "
                   f"Test score: {test_score:.3f}")
    
    def predict_probability(self, features: TradeFeatures) -> float:
        """
        Predict win probability for a trade.
        
        Args:
            features: TradeFeatures object
            
        Returns:
            Probability score (0-1)
        """
        if not self.is_trained:
            logger.warning("Model not trained. Using base confidence.")
            return features.confidence_base
        
        X = features.to_array()
        X_scaled = self.scaler.transform(X)
        
        if hasattr(self.model, 'predict_proba'):
            # Return probability of winning class (1)
            probabilities = self.model.predict_proba(X_scaled)
            return probabilities[0, 1]  # Probability of class 1
        else:
            # Fallback: use decision function
            score = self.model.decision_function(X_scaled)[0]
            return 1 / (1 + np.exp(-score))  # Sigmoid transform
    
    def predict_batch(self, features_array: np.ndarray) -> np.ndarray:
        """
        Predict probabilities for multiple trades.
        
        Args:
            features_array: Array of shape (n_samples, n_features)
            
        Returns:
            Array of probabilities
        """
        if not self.is_trained or features_array.shape[0] == 0:
            return np.array([])
        
        X_scaled = self.scaler.transform(features_array)
        
        if hasattr(self.model, 'predict_proba'):
            probabilities = self.model.predict_proba(X_scaled)
            return probabilities[:, 1]
        else:
            scores = self.model.decision_function(X_scaled)
            return 1 / (1 + np.exp(-scores))
    
    def get_feature_importance(self, top_n: int = 5) -> Dict[str, float]:
        """
        Get most important features.
        
        Args:
            top_n: Number of top features to return
            
        Returns:
            Dictionary of feature names and importances
        """
        if not self.feature_importances:
            logger.warning("No feature importances available")
            return {}
        
        sorted_features = sorted(
            self.feature_importances.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return dict(sorted_features[:top_n])


class AIModelPipeline:
    """
    Complete ML pipeline for trade quality prediction.
    """
    
    def __init__(self, df: pd.DataFrame, pd_arrays_obj,
                 model_type: str = 'random_forest'):
        """
        Initialize pipeline.
        
        Args:
            df: DataFrame with OHLC data
            pd_arrays_obj: PD_Arrays object
            model_type: Type of ML model
        """
        self.df = df
        self.pd_arrays = pd_arrays_obj
        self.feature_extractor = FeatureExtractor(df, pd_arrays_obj)
        self.model = TradeQualityModel(model_type=model_type)
        self.model.build_model()
        self.training_data = []
    
    def add_training_data(self, signal, outcome: bool, 
                         trading_context):
        """
        Add training example (signal -> outcome).
        
        Args:
            signal: TradeSignal object
            outcome: True if trade won, False if lost
            trading_context: TradingContext object
        """
        features = self.feature_extractor.extract_features(signal, trading_context)
        self.training_data.append((features, int(outcome)))
    
    def train_model(self):
        """Train model on accumulated training data."""
        if len(self.training_data) < 5:
            logger.warning("Insufficient training data")
            return
        
        features_list = [f[0].to_array() for f in self.training_data]
        labels = [f[1] for f in self.training_data]
        
        X = np.vstack(features_list)
        y = np.array(labels)
        
        self.model.train(X, y)
    
    def score_signal(self, signal, trading_context) -> float:
        """
        Score a signal using ML model.
        
        Args:
            signal: TradeSignal object
            trading_context: TradingContext object
            
        Returns:
            Score 0-100
        """
        features = self.feature_extractor.extract_features(signal, trading_context)
        
        if self.model.is_trained:
            probability = self.model.predict_probability(features)
            return probability * 100
        else:
            # Use base confidence if model not trained
            return signal.confidence
