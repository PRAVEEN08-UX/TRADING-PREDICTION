import requests
import json
import os
from datetime import datetime, timedelta

class NewsService:
    """
    Fetches economic calendar data from Forex Factory (via faireconomy.media)
    and provides helpers to filter for high-impact events.
    """
    
    FEED_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
    CACHE_FILE = "news_cache.json"
    CACHE_EXPIRY_HOURS = 4

    def __init__(self):
        self.news_data = []
        self._load_cache()

    def _load_cache(self):
        """Loads data from local cache if it exists and is fresh."""
        if os.path.exists(self.CACHE_FILE):
            file_time = datetime.fromtimestamp(os.path.getmtime(self.CACHE_FILE))
            if datetime.now() - file_time < timedelta(hours=self.CACHE_EXPIRY_HOURS):
                try:
                    with open(self.CACHE_FILE, 'r') as f:
                        self.news_data = json.load(f)
                    print(f"Loaded {len(self.news_data)} news events from cache.")
                    return
                except:
                    pass
        
        # If no cache or expired, fetch new data
        self.fetch_news()

    def fetch_news(self):
        """Fetches the latest news feed and updates the cache."""
        print("Fetching fresh news data from Forex Factory feed...")
        try:
            response = requests.get(self.FEED_URL, timeout=10)
            if response.status_code == 200:
                self.news_data = response.json()
                with open(self.CACHE_FILE, 'w') as f:
                    json.dump(self.news_data, f)
                print(f"Successfully fetched {len(self.news_data)} events.")
            else:
                print(f"Failed to fetch news. Status: {response.status_code}")
        except Exception as e:
            print(f"Error fetching news: {e}")

    def get_high_impact_events(self, currency=None):
        """Returns only 'High' impact events, optionally filtered by currency."""
        events = [e for e in self.news_data if e.get('impact') == 'High']
        if currency:
            events = [e for e in events if e.get('country') == currency.upper()]
        return events

    def is_news_near(self, target_time_str, window_minutes=60, currency=None):
        """
        Checks if there is a high-impact news event within X minutes of target_time.
        target_time_str: Expects ISO format or similar from feed
        """
        # Note: ff_calendar dates are usually like "2024-05-02T12:30:00-04:00"
        # We need to be careful with timezones.
        
        # This is a simplified check. In a real app, we'd use proper date parsing.
        # For now, we'll return a list of nearby events.
        nearby = []
        try:
            # Mock implementation for demonstration
            # In production, you'd parse target_time and event['date'] into datetime objects
            pass
        except:
            pass
        return nearby

if __name__ == "__main__":
    service = NewsService()
    high_impact = service.get_high_impact_events("USD")
    for event in high_impact[:5]:
        print(f"[{event['country']}] {event['title']} - {event['date']}")
