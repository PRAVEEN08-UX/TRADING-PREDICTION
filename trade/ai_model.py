"""
ai_model.py  –  MMC/SMC Trading System v2
=========================================
Feature extraction and model prediction for AI-driven trading scoring.
"""

import numpy as np
import pandas as pd
from typing import List
import logging

from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)


class FeatureExtractor:
    def __init__(self, df, detector):
        self.df = df
        self.detector = detector

    def extract(self, signal, ctx) -> np.ndarray:
        idx = signal.bar_index
        candle = self.df.iloc[idx]
        atr = candle.get("atr", 0.0)
        
        # Features
        rr = signal.risk_reward
        path_qual = ctx.path_quality / 100.0
        narr_score = ctx.narrative_score / 100.0
        conf = signal.confidence / 100.0
        
        sess_val = 0.0
        sess = candle.get("session", "Asia")
        if sess == "London": sess_val = 1.0
        elif sess == "New_York" or sess == "Overlap": sess_val = 2.0
        
        htf_align = 1.0 if ctx.htf_aligned else 0.0
        
        fvg_size_atr = 0.0
        if atr > 0:
            fvgs = self.detector.active_fvgs()
            avg_size = np.mean([f.size for f in fvgs]) if fvgs else 0
            fvg_size_atr = avg_size / atr

        return np.array([[rr, path_qual, narr_score, conf, sess_val, htf_align, fvg_size_atr, atr]])

class AIModelPipeline:
    def __init__(self, df, detector):
        self.extractor = FeatureExtractor(df, detector)
        self.scaler = StandardScaler()
        self.model = RandomForestClassifier(n_estimators=100, max_depth=5, random_state=42)
        self.is_trained = False
        
        # Pre-seed with dummy data to allow predictions
        X_dummy = np.random.rand(10, 8)
        y_dummy = np.random.randint(0, 2, 10)
        self.scaler.fit(X_dummy)
        self.model.fit(self.scaler.transform(X_dummy), y_dummy)
        self.is_trained = True

    def score_signal(self, signal, ctx) -> float:
        features = self.extractor.extract(signal, ctx)
        features_scaled = self.scaler.transform(features)
        prob = self.model.predict_proba(features_scaled)[0][1]
        return prob * 100.0
