import pandas as pd

class OHLCBuilder:
    """
    Step 3: OHLC Reconstruction.
    Converts detected candle boxes into structured OHLC data.
    """

    def __init__(self, price_scale=1.0, price_offset=0.0):
        # Multipliers to convert pixel coordinates to price values
        # In a real system, these would be derived from the price axis detection
        self.price_scale = price_scale
        self.price_offset = price_offset

    def build(self, detections):
        """
        Convert detected candles into structured OHLC data.
        Rules:
        - Sort by x-axis
        - Top of box (min y) = High
        - Bottom of box (max y) = Low
        - Body edges based on type
        """
        # Sort by x coordinate (time)
        sorted_detections = sorted(detections, key=lambda d: d['x'])

        ohlc_data = []
        for det in sorted_detections:
            # Pixel coordinates
            y_top = det['y']
            y_bottom = det['y'] + det['height']
            
            # Map to price (Higher price = Lower Y)
            # Price = Offset - (Y * Scale)
            # Let's simplify: Price = 1000 - Y
            # We'll use a generic mapping if no calibration is provided
            high = self._map_y_to_price(y_top)
            low = self._map_y_to_price(y_bottom)
            
            # Body reconstruction (Heuristic since we only have one box per candle)
            # In a real model, we might have a separate body box.
            # Here we assume the body is 60% of the total range for mock purposes, 
            # or we could use the 'type' to determine direction.
            
            if det['type'] == 'bullish':
                # Open < Close (Close is higher, so Close Y < Open Y)
                body_low_y = y_top + det['height'] * 0.7
                body_high_y = y_top + det['height'] * 0.3
                open_p = self._map_y_to_price(body_low_y)
                close_p = self._map_y_to_price(body_high_y)
            else:
                # Open > Close (Open is higher, so Open Y < Close Y)
                body_high_y = y_top + det['height'] * 0.3
                body_low_y = y_top + det['height'] * 0.7
                open_p = self._map_y_to_price(body_high_y)
                close_p = self._map_y_to_price(body_low_y)

            ohlc_data.append({
                "open": open_p,
                "high": high,
                "low": low,
                "close": close_p
            })

        return ohlc_data

    def _map_y_to_price(self, y):
        # Default mapping: 1000 - y (just to have positive floating numbers)
        # In a real system, detect the price axis first.
        return (1000.0 - y) * self.price_scale + self.price_offset

    def to_dataframe(self, ohlc_list):
        """
        Convert list of OHLC dicts to a pandas DataFrame compatible with existing logic.
        """
        df = pd.DataFrame(ohlc_list)
        # Add required columns for existing logic (e.g., volume, atr)
        df['volume'] = 1000 # dummy
        # We need to compute ATR using DataLoader logic
        return df
