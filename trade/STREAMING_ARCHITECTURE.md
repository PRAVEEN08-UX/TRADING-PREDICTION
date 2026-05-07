# Streaming Chat Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                          │
│                     (React + Vite Frontend)                     │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP POST
                              │ /api/chat/stream
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        FLASK SERVER                             │
│                      (Python Backend)                           │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  Route: /api/chat/stream                                  │ │
│  │  - Receives user message                                  │ │
│  │  - Creates SSE response                                   │ │
│  │  - Calls ChatService.chat_stream()                        │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ Generator yields chunks
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                       CHAT SERVICE                              │
│                    (chat_service.py)                            │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  chat_stream(message)                                     │ │
│  │  - Calls OpenAI API with stream=True                      │ │
│  │  - Processes SSE from OpenAI                              │ │
│  │  - Yields content chunks                                  │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ HTTPS POST (streaming)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      OPENAI API                                 │
│                  (api.openai.com)                               │
│                                                                 │
│  - GPT-4o-mini model                                            │
│  - Streams response tokens                                      │
│  - Returns SSE format                                           │
└─────────────────────────────────────────────────────────────────┘
```

---

## Data Flow Diagram

### Request Flow (User → AI)

```
┌──────────┐
│  User    │
│  Types   │
│ Message  │
└────┬─────┘
     │
     │ 1. Press Enter
     ▼
┌──────────────────┐
│  Chat.jsx        │
│  handleSendMessage()
│                  │
│  - Add user msg  │
│  - Create AI     │
│    placeholder   │
└────┬─────────────┘
     │
     │ 2. fetch('/api/chat/stream')
     ▼
┌──────────────────┐
│  Flask Route     │
│  /api/chat/stream│
│                  │
│  - Parse JSON    │
│  - Call service  │
└────┬─────────────┘
     │
     │ 3. chat_stream(message)
     ▼
┌──────────────────┐
│  ChatService     │
│  chat_stream()   │
│                  │
│  - Build payload │
│  - POST to OpenAI│
└────┬─────────────┘
     │
     │ 4. HTTPS POST (stream=True)
     ▼
┌──────────────────┐
│  OpenAI API      │
│                  │
│  - Process prompt│
│  - Generate text │
└──────────────────┘
```

### Response Flow (AI → User)

```
┌──────────────────┐
│  OpenAI API      │
│                  │
│  Generates:      │
│  "Hello" → "!"   │
└────┬─────────────┘
     │
     │ 5. SSE Stream
     │    data: Hello
     │    data: !
     ▼
┌──────────────────┐
│  ChatService     │
│  chat_stream()   │
│                  │
│  - Parse SSE     │
│  - Yield chunks  │
└────┬─────────────┘
     │
     │ 6. Generator yields
     │    "Hello", "!"
     ▼
┌──────────────────┐
│  Flask Route     │
│  generate()      │
│                  │
│  - Format as SSE │
│  - Send to client│
└────┬─────────────┘
     │
     │ 7. HTTP Stream
     │    data: Hello\n\n
     │    data: !\n\n
     ▼
┌──────────────────┐
│  Chat.jsx        │
│  ReadableStream  │
│                  │
│  - Read chunks   │
│  - Decode text   │
│  - Update state  │
└────┬─────────────┘
     │
     │ 8. React re-render
     ▼
┌──────────────────┐
│  User sees       │
│  "Hello!"        │
│  (with typing    │
│   animation)     │
└──────────────────┘
```

---

## Component Architecture

### Frontend Components

```
App.jsx
  │
  ├─ Sidebar.jsx
  │    └─ Navigation items
  │         └─ "AI Chat" button
  │
  └─ Chat.jsx (Main Chat Component)
       │
       ├─ State Management
       │    ├─ messages[]
       │    ├─ input
       │    ├─ isStreaming
       │    └─ error
       │
       ├─ Message List
       │    ├─ User messages (right)
       │    ├─ AI messages (left)
       │    ├─ Streaming indicator
       │    └─ Error display
       │
       ├─ Input Area
       │    ├─ Textarea (auto-resize)
       │    ├─ Send button
       │    └─ Keyboard handlers
       │
       └─ Effects
            ├─ Auto-scroll
            └─ Cleanup (abort)
```

### Backend Components

```
app.py
  │
  ├─ /api/chat (Legacy)
  │    └─ Non-streaming response
  │
  └─ /api/chat/stream (New)
       │
       ├─ Request validation
       ├─ API key check
       │
       ├─ generate() function
       │    ├─ Mock mode (no API key)
       │    │    └─ Simulated streaming
       │    │
       │    └─ Real mode (with API key)
       │         └─ ChatService.chat_stream()
       │
       └─ Response headers
            ├─ Content-Type: text/event-stream
            ├─ Cache-Control: no-cache
            └─ Connection: keep-alive

chat_service.py
  │
  ├─ __init__()
  │    ├─ Load API key
  │    ├─ Set model
  │    └─ Configure headers
  │
  ├─ chat() (Legacy)
  │    └─ Non-streaming
  │
  └─ chat_stream() (New)
       │
       ├─ Build payload
       │    ├─ model
       │    ├─ messages
       │    ├─ temperature
       │    └─ stream: True
       │
       ├─ POST to OpenAI
       │    └─ stream=True
       │
       └─ Process response
            ├─ iter_lines()
            ├─ Parse SSE
            ├─ Extract content
            └─ yield chunks
```

---

## State Management Flow

### React State Updates

```
Initial State:
messages = [
  { role: 'assistant', content: 'Hello!', timestamp: Date }
]

User sends "What is FVG?":
messages = [
  { role: 'assistant', content: 'Hello!', timestamp: Date },
  { role: 'user', content: 'What is FVG?', timestamp: Date },
  { id: 123, role: 'assistant', content: '', isStreaming: true, timestamp: Date }
]

First chunk arrives ("A"):
messages = [
  { role: 'assistant', content: 'Hello!', timestamp: Date },
  { role: 'user', content: 'What is FVG?', timestamp: Date },
  { id: 123, role: 'assistant', content: 'A', isStreaming: true, timestamp: Date }
]

Second chunk arrives (" Fair"):
messages = [
  { role: 'assistant', content: 'Hello!', timestamp: Date },
  { role: 'user', content: 'What is FVG?', timestamp: Date },
  { id: 123, role: 'assistant', content: 'A Fair', isStreaming: true, timestamp: Date }
]

... (continues for each chunk)

Stream completes:
messages = [
  { role: 'assistant', content: 'Hello!', timestamp: Date },
  { role: 'user', content: 'What is FVG?', timestamp: Date },
  { id: 123, role: 'assistant', content: 'A Fair Value Gap...', isStreaming: false, timestamp: Date }
]
```

---

## Network Protocol

### Server-Sent Events (SSE) Format

**Request:**
```http
POST /api/chat/stream HTTP/1.1
Host: localhost:5000
Content-Type: application/json

{
  "message": "What is FVG?"
}
```

**Response:**
```http
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive
X-Accel-Buffering: no

data: A

data:  Fair

data:  Value

data:  Gap

data:  (FVG)

data:  is

data:  a

data:  price

data:  imbalance

data: ...

data: [DONE]

```

**Key Points:**
- Each chunk prefixed with `data: `
- Double newline (`\n\n`) separates events
- `[DONE]` signals stream completion
- Connection stays open during streaming

---

## Error Handling Flow

```
┌─────────────────┐
│  User Action    │
└────┬────────────┘
     │
     ▼
┌─────────────────┐
│  Try Block      │
│  - fetch()      │
│  - read stream  │
└────┬────────────┘
     │
     ├─ Success ──────────────────┐
     │                            │
     └─ Error ───┐                │
                 │                │
                 ▼                ▼
         ┌──────────────┐  ┌──────────────┐
         │ Catch Block  │  │ Continue     │
         │              │  │ Processing   │
         │ - Log error  │  └──────────────┘
         │ - Set error  │
         │   state      │
         │ - Remove     │
         │   placeholder│
         └──────────────┘
                 │
                 ▼
         ┌──────────────┐
         │ Display      │
         │ Error UI     │
         │              │
         │ [!] Failed   │
         │ to get       │
         │ response     │
         └──────────────┘
```

### Error Types

1. **Network Error**
   - No internet connection
   - Server unreachable
   - Display: "Failed to connect"

2. **HTTP Error**
   - 4xx/5xx status codes
   - Invalid request
   - Display: "Server error"

3. **Stream Error**
   - Connection interrupted
   - Malformed SSE
   - Display: "Stream interrupted"

4. **Abort Error**
   - User navigates away
   - Component unmounts
   - Silent (no display)

---

## Performance Characteristics

### Latency Breakdown

```
User presses Enter
    │
    ├─ 0ms: React state update (user message)
    │
    ├─ 10-50ms: Network request to Flask
    │
    ├─ 50-200ms: Flask → OpenAI API
    │
    ├─ 500-1500ms: OpenAI processing (first token)
    │
    └─ 50-100ms per token: Streaming tokens
                           │
                           ├─ Network transfer: 10-20ms
                           ├─ React state update: 5-10ms
                           └─ Re-render: 5-10ms
```

### Throughput

- **Tokens per second**: 20-50 (OpenAI dependent)
- **Chunks per second**: 10-30 (network dependent)
- **UI updates per second**: 10-30 (React batching)

### Resource Usage

**Backend:**
- Memory: ~50MB per active stream
- CPU: <5% per stream
- Network: ~1KB/s per stream

**Frontend:**
- Memory: ~10MB for chat component
- CPU: <2% during streaming
- Network: ~1KB/s receiving

---

## Scalability Considerations

### Concurrent Users

```
Single Flask Instance:
├─ Max concurrent streams: 100-500
├─ Bottleneck: OpenAI API rate limits
└─ Solution: Load balancer + multiple instances

Multiple Instances:
├─ Load balancer (nginx/HAProxy)
├─ Flask instance 1 (50 streams)
├─ Flask instance 2 (50 streams)
├─ Flask instance N (50 streams)
└─ Shared OpenAI API key pool
```

### Optimization Strategies

1. **Connection Pooling**
   - Reuse HTTP connections to OpenAI
   - Reduce handshake overhead

2. **Response Caching**
   - Cache common questions
   - Serve from cache instantly

3. **Rate Limiting**
   - Limit requests per user
   - Prevent API quota exhaustion

4. **Graceful Degradation**
   - Fall back to non-streaming
   - Queue requests during high load

---

## Security Considerations

### API Key Protection

```
Environment Variable (Secure)
    ↓
Flask Server (Backend only)
    ↓
Never exposed to frontend
    ↓
Used only in ChatService
```

### Request Validation

```python
# In Flask route
if not user_message:
    return error_response

if len(user_message) > 10000:
    return error_response

# Sanitize input
user_message = sanitize(user_message)
```

### Rate Limiting

```python
from flask_limiter import Limiter

limiter = Limiter(app, key_func=get_remote_address)

@app.route('/api/chat/stream')
@limiter.limit("10 per minute")
def chat_stream():
    # ...
```

---

## Monitoring & Debugging

### Backend Logging

```python
logger.info(f"Stream started for message: {user_message[:50]}")
logger.debug(f"Chunk received: {chunk}")
logger.error(f"Stream failed: {error}")
```

### Frontend Debugging

```javascript
console.log('Sending message:', userMessage);
console.log('Chunk received:', chunk);
console.log('Stream complete');
console.error('Stream error:', error);
```

### Metrics to Track

- **Response time**: Time to first token
- **Stream duration**: Total streaming time
- **Error rate**: Failed streams / total streams
- **Token rate**: Tokens per second
- **User engagement**: Messages per session

---

## Deployment Architecture

### Development

```
localhost:5173 (Vite Dev Server)
    ↓
localhost:5000 (Flask Dev Server)
    ↓
api.openai.com (OpenAI API)
```

### Production

```
yourdomain.com (Frontend - Static hosting)
    ↓
api.yourdomain.com (Flask - Gunicorn + nginx)
    ↓
api.openai.com (OpenAI API)
```

**Production Stack:**
- **Frontend**: Vercel/Netlify (static hosting)
- **Backend**: AWS EC2/DigitalOcean (Flask + Gunicorn)
- **Reverse Proxy**: nginx (SSL termination, load balancing)
- **Process Manager**: systemd/supervisor (keep Flask running)

---

This architecture provides a robust, scalable, and maintainable streaming chat system that delivers a ChatGPT-like experience to users.
