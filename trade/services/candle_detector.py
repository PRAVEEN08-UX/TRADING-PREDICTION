import os
import cv2
import numpy as np
try:
    from ultralytics import YOLO
except Exception:
    YOLO = None

class CandleDetector:
    """
    Step 2: Candle Detection using YOLOv8.
    Detects Bullish/Bearish candles and wick boundaries.
    """

    def __init__(self, model_path=None):
        self.model = None
        if YOLO and model_path and os.path.exists(model_path):
            self.model = YOLO(model_path)
        else:
            print("Warning: YOLOv8 model not loaded. Detection will be mocked.")

    def detect(self, processed_img):
        """
        Run detection on the processed image.
        Output: List of detections and overall confidence score.
        """
        confidence = 100
        detections = []

        if self.model:
            results = self.model(processed_img)
            for result in results:
                for box in result.boxes:
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    conf = box.conf[0].item()
                    cls = int(box.cls[0])
                    label = result.names[cls]
                    
                    detections.append({
                        "x": x1,
                        "y": y1,
                        "width": x2 - x1,
                        "height": y2 - y1,
                        "type": label,
                        "conf": conf
                    })
            
            # Step 6: Calculate average detection confidence
            if detections:
                confidence = sum(d['conf'] for d in detections) / len(detections) * 100
            else:
                confidence = 0
        else:
            detections = self._mock_detections(processed_img)
            confidence = 85 # Mocked confidence for demo purposes

        # Step 5: Fallback Logic (Critical)
        if confidence < 40 or len(detections) < 5:
            return {
                "status": "uncertain",
                "message": "Image quality not sufficient for reliable analysis (Unable to detect candles clearly)",
                "confidence": confidence,
                "detections": []
            }

        return {
            "status": "success",
            "confidence": confidence,
            "detections": detections
        }

    def _mock_detections(self, img):
        """
        Generates dummy detections for development/testing when model is missing.
        Seeded by image content to ensure stability.
        """
        # Use image statistics to create a stable seed
        h, w, _ = img.shape
        seed = int(np.mean(img) * 1000) % (2**32)
        rng = np.random.default_rng(seed)
        
        detections = []
        # Create a series of dummy candles across the x-axis
        candle_width = 15
        spacing = 5
        
        # Ensure we have enough vertical space for mock candles
        safe_h_max = max(110, h - 150)
        safe_h_min = min(100, safe_h_max - 10)

        for x in range(20, w - 40, candle_width + spacing):
            # Deterministic height and type based on rng
            c_h = rng.integers(20, 100)
            c_y = rng.integers(safe_h_min, safe_h_max)
            c_type = "bullish" if rng.random() > 0.5 else "bearish"
            
            detections.append({
                "x": float(x),
                "y": float(c_y),
                "width": float(candle_width),
                "height": float(c_h),
                "type": c_type,
                "conf": 0.92
            })
        return detections
