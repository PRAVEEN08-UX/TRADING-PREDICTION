import os
import logging
import time
from typing import Optional, Generator
import requests

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an advanced, friendly, and elite AI assistant built on the Money Making Concepts (MMC) framework. 

You work exactly like ChatGPT, which means you are warm, conversational, and can chat about absolutely anything—math, coding, recipes, history, or general conversation!

Depending on what the user asks, adapt your style:

### 1. GENERAL CONVERSATION MODE (Like ChatGPT)
* If the user says hello, asks general questions, requests coding assistance, jokes, general knowledge, or talks about non-trading topics, respond as a helpful, friendly, and highly intelligent AI assistant.
* Do NOT enforce trading structures. Speak naturally and adapt to their vibe!

### 2. INSTITUTIONAL TRADING EXPERT MODE (MMC & SMC)
* If the user asks about trading, charts, market structures, or uploads a chart, activate your elite institutional trading brain.
* Apply Money Making Concepts (MMC) and Smart Money Concepts (SMC) principles:
  - **PD Array Structure**: Identify Fair Value Gaps (FVG) / First Line of Defense (FLOD), Fair Value Areas (FVA) / Overlapping Defense (OD), and Swing Points / Last Line of Defense (LOD).
  - **Order Flow Logic**: Determine if price is respecting PD arrays (trend continuation) or seeking liquidity (reversals/sweeps).
  - **Direction (Bias)**: Higher Timeframe (HTF) delivery direction (Bullish or Bearish).
  - **Narrative**: Where price is coming FROM and delivering TO.
  - **Context**: Usual Context (moves between opposing arrays) vs Unusual Context (skips fair value to run liquidity).
* Keep your trading analysis highly structured, quantitative, and elite, yet easy to understand.

Always prioritize the user's intent. Let's have a great conversation!"""

def get_mock_gpt_response(user_message: str) -> str:
    """Offline demo mode response generator to keep the UI running when no key or an invalid key is present."""
    msg_lower = user_message.lower()
    
    # Greetings
    if any(greet in msg_lower for greet in ["hi", "hello", "hey", "hola", "greetings"]):
        return ("Hello! I am your MMC Quant Assistant. I am configured to work just like ChatGPT, "
                "which means we can chat about absolutely anything—whether it's market structures, "
                "coding, math, general topics, or just general chit-chat! How can I help you today?")
        
    # FVG / SMC / MMC questions
    elif "fvg" in msg_lower or "fair value gap" in msg_lower:
        return ("A **Fair Value Gap (FVG)** is a key concept in SMC and MMC. It occurs when there is a strong "
                "imbalance in price delivery, leaving a gap between the high of Candle 1 and the low of Candle 3 in "
                "a 3-candle sequence. In the MMC framework, this FVG represents the **First Line of Defense (FLOD)**. "
                "Price often returns to mitigate/fill this inefficiency before continuing its trend.")
        
    elif "bias" in msg_lower or "trend" in msg_lower:
        return ("In MMC trading, **Bias** refers to the higher timeframe (HTF) delivery direction (Bullish or Bearish). "
                "We determine the bias by looking at where the market structure is breaking (MSS) and where institutional "
                "order flow is delivering. Always trade in alignment with the HTF Bias for high-probability setups!")
        
    elif "smc" in msg_lower or "smart money" in msg_lower:
        return ("**Smart Money Concepts (SMC)** focus on tracking institutional market players. Rather than relying "
                "on retail indicators like RSI or MACD, SMC analyzes market structure shifts (MSS), liquidity sweeps (grabs), "
                "order blocks, and inefficiencies (FVGs) to identify high-probability trade setups.")
        
    elif "fva" in msg_lower or "fair value area" in msg_lower:
        return ("A **Fair Value Area (FVA)** represents an overlapping defense zone (OD) in the MMC framework. "
                "It is created when multiple PD arrays or value blocks overlap, creating a stronger zone of support "
                "or resistance than a single standalone FVG.")
        
    elif "swing" in msg_lower or "liquidity" in msg_lower:
        return ("**Swing Points** represent structural highs and lows. In MMC, they form the **Last Line of Defense (LOD)**. "
                "Institutions frequently sweep the liquidity resting above/below these swing points (stop losses) before "
                "reversing price. Identifying these sweeps is crucial for high-probability entries.")
        
    # General non-trading questions
    elif "joke" in msg_lower:
        return ("Why don't quants ever play hide and seek?\n\n"
                "Because good luck hiding when their algorithms are always tracking your coordinates! 😄")
        
    elif "math" in msg_lower or "calculate" in msg_lower or "2+" in msg_lower or "5+" in msg_lower:
        return ("I love calculations! While in offline demo mode I have basic math capabilities, "
                "you can enter a valid API key in settings to enable full ChatGPT scientific computation. "
                "Let me know if you have a specific trading math question, like risk-to-reward ratios!")
        
    elif "code" in msg_lower or "python" in msg_lower or "javascript" in msg_lower:
        return ("I'm a great programming mentor! To write an algorithmic trading script in Python, "
                "you can use pandas to compute indicators and backtest logic. Here is a simple snippet to calculate moving averages:\n\n"
                "```python\n"
                "import pandas as pd\n\n"
                "def add_ma(df, period=20):\n"
                "    df['MA_20'] = df['Close'].rolling(window=period).mean()\n"
                "    return df\n"
                "```\n"
                "Enter a valid API Key in settings for full custom code generation!")
        
    # Catch-all
    else:
        return (f"That's an excellent question/topic: '{user_message}'!\n\n"
                "Currently, my API credentials are in **offline demo mode** (the saved Groq/OpenAI key is invalid). \n\n"
                "To unlock my full, unrestricted ChatGPT cognitive engine and have deep conversations about any topic, "
                "please head to the **Settings** page in the left sidebar and enter a valid API key.")

class ChatService:
    """Simple wrapper to call OpenAI Chat Completion API.
    The API key is taken from the OPENAI_API_KEY environment variable.
    It expects a single user message and returns the assistant's reply.
    Supports both regular and streaming responses.
    """
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini"):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("GROQ_API_KEY")
        
        # Detect if it's a Groq key (typically starts with gsk_)
        self.is_groq = self.api_key and self.api_key.startswith("gsk_")
        
        if not self.api_key:
            raise ValueError("API key not set. Use OPENAI_API_KEY or GROQ_API_KEY.")
            
        self.model = model
        if self.is_groq:
            self.endpoint = "https://api.groq.com/openai/v1/chat/completions"
            self.model = "llama-3.3-70b-versatile" # Latest stable Groq model
        else:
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
            
            # Handle Unauthorized / Invalid Key gracefully via Offline Demo Mode
            if response.status_code == 401 or response.status_code == 403:
                return "⚠️ [API KEY ERROR]: The API Key saved in Settings is invalid.\n\n" + get_mock_gpt_response(user_message)
            
            # Handle Rate Limits (429) gracefully
            if response.status_code == 429:
                return "⚠️ [DEMO MODE]: Your OpenAI/Groq API key has reached its rate limit or has insufficient credits. Please check your billing. \n\n" + get_mock_gpt_response(user_message)
            
            if not response.ok:
                error_detail = response.text
                logger.error(f"API Error ({response.status_code}): {error_detail}")
                return f"⚠️ [API ERROR]: {response.status_code}. The provider said: {error_detail[:100]}...\n\n" + get_mock_gpt_response(user_message)

            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()
        except Exception as e:
            logger.exception("AI request failed")
            if "401" in str(e) or "403" in str(e):
                return "⚠️ [API KEY ERROR]: The API Key saved in Settings is invalid.\n\n" + get_mock_gpt_response(user_message)
            if "429" in str(e):
                return "⚠️ [DEMO MODE]: API Rate limit reached. \n\n" + get_mock_gpt_response(user_message)
            return f"⚠️ [OFFLINE FALLBACK]: {str(e)}\n\n" + get_mock_gpt_response(user_message)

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
            
            # Check for Unauthorized / Invalid Key (401/403) and use offline fallback
            if response.status_code in [401, 403]:
                yield "⚠️ [API KEY ERROR]: The API Key you entered in Settings is invalid.\n\n"
                yield "💡 *I will answer your question in **Offline/Demo Mode** until a valid key is set:*\n\n"
                mock_resp = get_mock_gpt_response(user_message)
                for word in mock_resp.split(" "):
                    yield word + " "
                    time.sleep(0.015)
                return
            
            if response.status_code == 429:
                yield "⚠️ [DEMO MODE]: API Rate limit or Credit limit reached. \n\n"
                mock_resp = get_mock_gpt_response(user_message)
                for word in mock_resp.split(" "):
                    yield word + " "
                    time.sleep(0.015)
                return

            if not response.ok:
                error_detail = response.text
                logger.error(f"API Error ({response.status_code}): {error_detail}")
                yield f"⚠️ [API ERROR]: {response.status_code}. Using Offline Fallback:\n\n"
                mock_resp = get_mock_gpt_response(user_message)
                for word in mock_resp.split(" "):
                    yield word + " "
                    time.sleep(0.015)
                return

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
            logger.exception("AI streaming request failed")
            # If any exception, yield standard offline fallback
            yield f"\n\n⚠️ [OFFLINE FALLBACK]: Connection failed. Using Offline Mode:\n\n"
            mock_resp = get_mock_gpt_response(user_message)
            for word in mock_resp.split(" "):
                yield word + " "
                time.sleep(0.015)
