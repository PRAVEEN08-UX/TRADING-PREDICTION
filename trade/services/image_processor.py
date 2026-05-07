import cv2
import numpy as np

class ImageProcessor:
    """
    Robust chart image preprocessing for messy real-world screenshots.
    Step 1 of the pipeline.
    """

    def __init__(self):
        self.confidence_penalty = 0

    def process(self, image_path):
        """
        Accept raw chart image, detect theme, isolate chart, and filter noise.
        """
        # Load image
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image at {image_path}")

        # 0. Validate if it's actually a chart
        if not self._is_valid_chart(img):
            raise ValueError("Image does not appear to be a valid trading chart. Please upload a clear chart image.")

        # 1. Theme Detection
        is_dark = self._detect_theme(img)
        
        # 2. Convert to Grayscale & Normalize
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        if is_dark:
            # Invert for dark themes so candles/lines are dark on light for easier contouring
            # Or just normalize appropriately
            pass

        # 3. Auto Chart Detection (Isolate the region with candles)
        chart_region, crop_confidence = self._auto_detect_chart_area(img, gray)
        self.confidence_penalty += (100 - crop_confidence)

        # 4. Noise Handling (Indicators, Grid Lines)
        clean_img = self._filter_noise(chart_region, is_dark)

        # 5. Contrast Normalization
        final_img = self._normalize_contrast(clean_img)

        return final_img, is_dark, 100 - self.confidence_penalty

    def _is_valid_chart(self, img):
        """
        Validates if the provided image is likely a trading chart.
        Checks for:
        1. Axis/Grid line density.
        2. Vertical structure density (characteristic of candles).
        """
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 1. Check for Lines (Axes/Grids)
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=80, minLineLength=40, maxLineGap=10)
        
        hv_lines = 0
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                if abs(y1 - y2) < 5 or abs(x1 - x2) < 5:
                    hv_lines += 1
                
        # 2. Check for vertical "Candle-like" blobs
        # Use morphological opening to find vertical segments
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 10))
        vertical = cv2.morphologyEx(edges, cv2.MORPH_OPEN, kernel)
        cnts, _ = cv2.findContours(vertical, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # A valid chart should have many vertical candle wicks/bodies AND some grid lines
        has_enough_lines = hv_lines > 8
        has_enough_candles = len(cnts) > 10
        
        return has_enough_lines or has_enough_candles

    def _detect_theme(self, img):
        """Detect if image is dark or light based on mean pixel value."""
        mean_val = np.mean(img)
        return mean_val < 127

    def _auto_detect_chart_area(self, img, gray):
        """
        Detects the main chart area by looking for the largest high-entropy region.
        Ignores toolbars and side panels.
        """
        # Edge detection to find structured areas
        edges = cv2.Canny(gray, 50, 150)
        
        # Morphological close to connect edge-heavy regions (candles)
        kernel = np.ones((25, 25), np.uint8)
        closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
        
        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return img, 50 # Fallback to original with low confidence
            
        # Sort by area and find the one that best fits a chart (usually large rectangle)
        cnt = max(contours, key=cv2.contourArea)
        x, y, w, h = cv2.boundingRect(cnt)
        
        # Sanity check: if too small, fallback
        if w < img.shape[1] * 0.4 or h < img.shape[0] * 0.4:
            return img, 60
            
        return img[y:y+h, x:x+w], 95

    def _filter_noise(self, img, is_dark):
        """
        Removes indicators, grid lines, and drawings.
        Focuses on vertical structures (candles).
        """
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Threshold to isolate foreground
        if is_dark:
            _, thresh = cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY)
        else:
            _, thresh = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY_INV)

        # Morphological operations to isolate vertical candle structures
        # Remove horizontal lines (indicators, grid lines)
        horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 1))
        detected_lines = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, horizontal_kernel, iterations=2)
        cnts = cv2.findContours(detected_lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cnts = cnts[0] if len(cnts) == 2 else cnts[1]
        for c in cnts:
            cv2.drawContours(img, [c], -1, (127,127,127), 2) # Neutralize horizontal lines

        # Vertical kernel to preserve candles
        vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 10))
        img = cv2.morphologyEx(img, cv2.MORPH_DILATE, vertical_kernel, iterations=1)
        
        return img

    def _normalize_contrast(self, img):
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
        cl = clahe.apply(l)
        limg = cv2.merge((cl,a,b))
        return cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
