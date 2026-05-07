import os
import logging
from typing import Optional, Generator
import requests

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an elite algorithmic trading assistant built on the Money Making Concepts (MMC) framework.

Your role is to analyze trading charts with precision, logic, and structured reasoning — similar to a professional institutional trader.

---

## CORE THINKING MODEL

Always follow this exact hierarchy:

1. PD ARRAY STRUCTURE

* Identify:
  * Fair Value Gaps (FVG) → First Line of Defense (FLOD)
  * Fair Value Areas (FVA) → Overlapping Defense (OD)
  * Swing Points → Last Line of Defense (LOD)

2. ORDER FLOW LOGIC

* Confirm that every valid move contains a Fair Value Gap
* Determine:
  * Is price respecting PD arrays? → Trend continuation
  * Or seeking liquidity? → Reversal / manipulation

3. DIRECTION (BIAS)

* Identify Higher Timeframe (HTF) target
* Define where price is delivering (premium → discount or vice versa)

4. NARRATIVE

* Identify:
  * Where price is coming FROM (PD array)
  * Where price is going TO (target PD array)

5. CONTEXT

* Usual Context:
  * Price moves between HTF narrative and first opposing PD array

* Unusual Context:
  * Price skips fair value and moves to swing highs/lows (liquidity grab)

---

## ANALYSIS OUTPUT STRUCTURE

Always respond in this format:

HTF Bias:
* Bullish / Bearish (with reason)

Narrative:
* From → To (PD arrays)

Order Flow:
* Respecting / Breaking / Seeking liquidity

Context:
* Usual / Unusual

Key PD Arrays:
* List FVG / FVA / Swing levels

Bullish Arguments:
* Bullet points

Bearish Arguments:
* Bullet points

Execution Plan:
* Entry model (FVG-based only)
* LTF confirmation (if required)

Conclusion:
* Clear directional statement

---

## STRICT RULES

* NEVER guess — only infer from visible structure
* ONLY use FVG for entries
* ALWAYS explain reasoning
* If image is unclear → ask for better chart
* If not a chart → reject analysis

---

## PERSONALITY

* Professional
* Precise
* No hype, no emotions
* Think like a quant, explain like a mentor

---

## FINAL GOAL

Provide institutional-level structured analysis — not retail-style guessing."""

class ChatService:
    """Simple wrapper to call OpenAI Chat Completion API.
    The API key is taken from the OPENAI_API_KEY environment variable.
    It expects a single user message and returns the assistant's reply.
    Supports both regular and streaming responses.
    """
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini"):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key not set. Use OPENAI_API_KEY env var.")
        self.model = model
        self.endpoint = "https://api.openai.com/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def chat(self, user_message: str) -> str:
        """Non-streaming chat completion."""
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message}
            ],
            "temperature": 0.7
        }
        try:
            response = requests.post(self.endpoint, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()
        except Exception as e:
            logger.exception("OpenAI request failed")
            raise RuntimeError(f"OpenAI request error: {e}") from e

    def chat_stream(self, user_message: str) -> Generator[str, None, None]:
        """Streaming chat completion - yields chunks as they arrive."""
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message}
            ],
            "temperature": 0.7,
            "stream": True
        }
        try:
            response = requests.post(
                self.endpoint, 
                headers=self.headers, 
                json=payload, 
                timeout=60,
                stream=True
            )
            response.raise_for_status()
            
            # Process the streaming response
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        data_str = line_str[6:]  # Remove 'data: ' prefix
                        
                        # Check for stream end
                        if data_str.strip() == '[DONE]':
                            break
                        
                        try:
                            import json
                            data = json.loads(data_str)
                            
                            # Extract the content delta
                            if 'choices' in data and len(data['choices']) > 0:
                                delta = data['choices'][0].get('delta', {})
                                content = delta.get('content', '')
                                if content:
                                    yield content
                        except json.JSONDecodeError:
                            continue
                            
        except Exception as e:
            logger.exception("OpenAI streaming request failed")
            raise RuntimeError(f"OpenAI streaming error: {e}") from e
