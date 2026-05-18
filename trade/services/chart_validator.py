"""
Chart Validator Service
Validates that uploaded images are trading charts before analysis.
Uses AI vision to detect chart characteristics.
"""

import os
import logging
from typing import Dict, Tuple
import base64
import requests
from PIL import Image
import io

logger = logging.getLogger(__name__)


class ChartValidator:
    """
    Validates images to ensure they are trading charts.
    Uses OpenAI Vision API or fallback heuristics.
    """
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("GROQ_API_KEY")
        self.use_ai = bool(self.api_key)
        
    def validate(self, image_path: str) -> Dict:
        """
        Validate if image is a trading chart.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            {
                "valid": bool,
                "confidence": float (0-100),
                "message": str,
                "detected_features": list
            }
        """
        try:
            # First, basic image checks
            if not os.path.exists(image_path):
                return {
                    "valid": False,
                    "confidence": 0,
                    "message": "Image file not found",
                    "detected_features": []
                }
            
            # Check if file is a valid image
            try:
                img = Image.open(image_path)
                img.verify()
                img = Image.open(image_path)  # Reopen after verify
            except Exception as e:
                return {
                    "valid": False,
                    "confidence": 0,
                    "message": "Invalid image file",
                    "detected_features": []
                }
            
            # Use AI validation if API key available
            if self.use_ai:
                return self._validate_with_ai(image_path)
            else:
                return self._validate_with_heuristics(image_path, img)
                
        except Exception as e:
            logger.exception("Chart validation failed")
            return {
                "valid": False,
                "confidence": 0,
                "message": f"Validation error: {str(e)}",
                "detected_features": []
            }
    
    def _validate_with_ai(self, image_path: str) -> Dict:
        """
        Use OpenAI Vision API to validate chart.
        """
        try:
            # Detect if it's a Groq key
            is_groq = self.api_key.startswith("gsk_")
            
            if is_groq:
                endpoint = "https://api.groq.com/openai/v1/chat/completions"
                model = "llama-3.2-11b-vision-preview" # Groq vision model
            else:
                endpoint = "https://api.openai.com/v1/chat/completions"
                model = "gpt-4o-mini"

            # Prepare the prompt
            prompt = """Analyze this image and determine if it is a trading chart (candlestick chart, price chart, or technical analysis chart).

A valid trading chart MUST contain:
1. Candlesticks, bars, or line chart showing price movement
2. Time axis (horizontal) with dates/times
3. Price axis (vertical) with price levels

Respond in JSON format:
{
    "is_chart": true/false,
    "confidence": 0-100,
    "detected_features": ["feature1", "feature2", ...],
    "symbol": "e.g. BTCUSD, EURUSD, XAUUSD or 'Unknown'",
    "timeframe": "e.g. 15m, 1h, 1d, 1w or 'Unknown'",
    "reason": "brief explanation"
}

If this is NOT a trading chart (e.g., photo, screenshot of text, random image), set is_chart to false.
Also, if the image is blurry or unreadable, set is_chart to false and specify why in reason."""

            # Encode image to base64
            with open(image_path, "rb") as image_file:
                base64_image = base64.b64encode(image_file.read()).decode('utf-8')

            # Call API
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            
            payload = {
                "model": model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                "max_tokens": 500
            }
            
            response = requests.post(
                endpoint,
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                
                # Parse JSON response
                import json
                # Extract JSON from markdown code blocks if present
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
                
                ai_result = json.loads(content)
                
                is_chart = ai_result.get("is_chart", False)
                confidence = ai_result.get("confidence", 0)
                features = ai_result.get("detected_features", [])
                reason = ai_result.get("reason", "")
                symbol = ai_result.get("symbol", "Unknown")
                detected_tf = ai_result.get("timeframe", "Unknown")
                
                if is_chart and confidence >= 70:
                    return {
                        "valid": True,
                        "confidence": confidence,
                        "message": "Valid trading chart detected",
                        "detected_features": features,
                        "reason": reason,
                        "symbol": symbol,
                        "timeframe": detected_tf
                    }
                else:
                    return {
                        "valid": False,
                        "confidence": confidence,
                        "message": f"This is not a trading chart. {reason}",
                        "detected_features": features,
                        "reason": reason,
                        "symbol": symbol,
                        "timeframe": detected_tf
                    }
            else:
                logger.error(f"OpenAI API error: {response.status_code}")
                # Fallback to heuristics
                img = Image.open(image_path)
                return self._validate_with_heuristics(image_path, img)
                
        except Exception as e:
            logger.exception("AI validation failed, falling back to heuristics")
            img = Image.open(image_path)
            return self._validate_with_heuristics(image_path, img)
    
    def _validate_with_heuristics(self, image_path: str, img: Image.Image) -> Dict:
        """
        Fallback validation using image heuristics.
        Checks for chart-like characteristics.
        """
        features = []
        confidence = 0
        
        # Check 1: Image dimensions (charts are usually landscape)
        width, height = img.size
        aspect_ratio = width / height
        
        if 1.2 <= aspect_ratio <= 3.0:
            features.append("landscape_orientation")
            confidence += 20
        
        # Check 2: Image size (charts are usually reasonably sized)
        if width >= 400 and height >= 300:
            features.append("adequate_resolution")
            confidence += 15
        
        # Check 3: Color analysis (charts have specific color patterns)
        try:
            # Convert to RGB if needed
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Sample pixels
            pixels = list(img.getdata())
            
            # Count unique colors (charts have limited palette but anti-aliasing adds many)
            unique_colors = len(set(pixels[:2000]))  # Sample more pixels
            
            if 5 <= unique_colors <= 2000:
                features.append("chart_color_palette")
                confidence += 25
            
            # Check for dark/light background (common in charts)
            avg_brightness = sum(sum(p) for p in pixels[:1000]) / (len(pixels[:1000]) * 3)
            
            if avg_brightness < 80 or avg_brightness > 180:
                features.append("chart_background_profile")
                confidence += 10
                
        except Exception as e:
            logger.warning(f"Color analysis failed: {e}")
        
        # Check 4: File size (charts are usually moderate size)
        file_size = os.path.getsize(image_path)
        if 5_000 < file_size < 10_000_000:  # 5KB to 10MB
            features.append("reasonable_file_size")
            confidence += 10
        
        # Check 5: Aspect ratio suggests structured content
        if 1.0 <= aspect_ratio <= 3.5:
            features.append("typical_chart_aspect_ratio")
            confidence += 20
        
        # Decision threshold - lowered slightly for better UX
        is_valid = confidence >= 40
        
        if is_valid:
            message = "Image appears to be a chart (heuristic validation)"
        else:
            message = "This image does not appear to be a trading chart. Please upload a clear chart screenshot."
        
        return {
            "valid": is_valid,
            "confidence": min(confidence, 100),
            "message": message,
            "detected_features": features,
            "validation_method": "heuristic"
        }


def validate_chart_image(image_path: str) -> Dict:
    """
    Convenience function to validate a chart image.
    
    Args:
        image_path: Path to image file
        
    Returns:
        Validation result dictionary
    """
    validator = ChartValidator()
    return validator.validate(image_path)
