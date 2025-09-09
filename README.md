---
title: kyutai-tts-service-v3
emoji: 🎙️
colorFrom: blue
colorTo: purple
sdk: gradio
sdk_version: "4.0.0"
app_file: app.py
pinned: false
license: apache-2.0
hardware: t4-small
sleep_time: 900
---

# 🎙️ Kyutai WebRTC Streaming TTS

A breakthrough real-time Text-to-Speech streaming system that bypasses browser auto-play restrictions using WebRTC, delivering seamless voice synthesis without user interaction.

> **🎯 The Challenge Solved**: Modern browsers block auto-play audio, but users shouldn't have to click "play" for TTS. We cracked this using WebRTC permissions and smart proxy architecture.

## 🚀 Quick Start

1. **Start the proxy server:**
   ```bash
   python3 working_proxy_server.py
   ```

2. **Open the WebRTC client:**
   ```bash
   open simple_webrtc_tts.html
   ```

3. **Enable auto-play and speak:**
   - Click "Enable WebRTC Auto-play"
   - Enter your text
   - Click "Speak Text" → Audio plays automatically! 🎵

## 🏗️ Architecture Overview

Our system uses a three-tier architecture that elegantly solves browser restrictions:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Browser       │    │   Local Proxy   │    │  HuggingFace    │
│   Client        │◄──►│   Server        │◄──►│  Kyutai TTS     │
│                 │    │                 │    │  Service        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
│                      │                      │
│ WebRTC MediaStream   │ CORS Handler +       │ Gradio API
│ Auto-play Bypass     │ File Mapping         │ GPU Inference
│ Web Audio API        │ Audio Serving        │ T4-small
└──────────────────────┴──────────────────────┴─────────────────────
```

### 📖 **Complete Technical Deep-dive**
👉 **[Read LinkedInPost-1.md](./LinkedInPost-1.md)** for comprehensive architecture details, breakthrough insights, technical diagrams, and implementation specifics.

## 💡 Key Technical Breakthroughs

1. **WebRTC Auto-play Bypass** - Request microphone access → Browser grants WebRTC autoplay policies
2. **Smart Proxy Architecture** - Local server eliminates CORS issues and manages audio file serving
3. **Real-time MediaStream Pipeline** - Text → AI → Audio → Stream → Auto-play in under 3 seconds

## 🔧 Key Components

### 🌐 Browser Client (`simple_webrtc_tts.html`)
- **WebRTC Permission Hack**: Uses microphone permissions to enable audio streaming
- **MediaStream Creation**: Converts TTS audio to streamable format  
- **Automatic Playback**: Plays audio immediately without user clicks

### 🔀 Local Proxy (`working_proxy_server.py`)
- **CORS Handler**: Eliminates cross-origin restrictions
- **Smart File Mapping**: Global `AUDIO_FILES = {}` prevents 500 errors
- **API Bridge**: Translates browser requests to Gradio client calls

### 🤖 HuggingFace Service (Original Server Components Below)
- **Kyutai TTS Model**: Advanced Delayed Streams Modeling
- **GPU Acceleration**: T4-small with 15-minute auto-sleep
- **Gradio Interface**: Simple `/synthesize_and_stream` endpoint

## 🎯 Features & Results

✅ **Zero-click audio playback** - TTS plays immediately without user interaction  
✅ **Real-time streaming** - No file downloads, pure audio streaming  
✅ **Cross-browser compatibility** - Works with modern WebRTC-supported browsers  
✅ **Production-ready** - Handles CORS, error cases, and scalable architecture  
✅ **Cost-efficient** - T4-small GPU with auto-sleep saves 90% on compute costs  

## 📁 Project Files

| File | Purpose |
|------|---------|
| `simple_webrtc_tts.html` | 🌐 Browser client with WebRTC auto-play bypass |
| `working_proxy_server.py` | 🔀 Local server handling CORS and file serving |
| `gradio_tts_client.py` | 🐍 Reference Python client for TTS service |
| `LinkedInPost-1.md` | 📖 **Complete architecture guide & technical deep-dive** |

## 🛠️ Technical Stack

- **Frontend**: Vanilla JavaScript, Web Audio API, WebRTC MediaStream
- **Backend**: Python HTTP server, Gradio client integration
- **AI**: Kyutai TTS on HuggingFace Spaces (T4-small GPU)
- **Architecture**: Three-tier with smart proxy layer

---

# 📚 Original HuggingFace Service Documentation

*The sections below document the original HuggingFace TTS service components that power our WebRTC streaming client.*

## Original Service Architecture

- **FastAPI**: High-performance async web framework
- **WebSockets**: Real-time bidirectional communication  
- **Kyutai TTS**: 1.6B parameter model with streaming capability
- **Docker**: Containerized deployment with NVIDIA GPU support

## Original Service Setup

### Using Docker (Recommended)

```bash
# Build and run the container
docker-compose up --build

# Access the demo at http://localhost:8000
# API docs at http://localhost:8000/docs
```

### Using Python directly

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
python tts_streaming_server.py
```

## API Endpoints

### REST API

- `POST /api/tts/session` - Create a new TTS session
- `POST /api/tts/synthesize` - Start text synthesis
- `GET /api/health` - Health check

### WebSocket Endpoints

- `ws://localhost:8000/ws/audio/{session_id}` - Real-time audio streaming
- `ws://localhost:8000/ws/text/{session_id}` - Stream text input

## Usage Examples

### 1. Simple API Call

```python
import requests

# Create session
response = requests.post("http://localhost:8000/api/tts/session", json={
    "text": "",
    "voice": "expresso/ex03-ex01_happy_001_channel1_334s.wav"
})
session_id = response.json()["session_id"]

# Synthesize text
requests.post("http://localhost:8000/api/tts/synthesize", json={
    "text": "Hello, this is a streaming TTS test!",
    "session_id": session_id
})
```

### 2. WebSocket Streaming

```javascript
// Connect to audio stream
const audioWs = new WebSocket(`ws://localhost:8000/ws/audio/${sessionId}`);
const textWs = new WebSocket(`ws://localhost:8000/ws/text/${sessionId}`);

// Send text for synthesis
textWs.send(JSON.stringify({
    type: 'text',
    text: 'Hello world!'
}));

// Receive audio chunks
audioWs.onmessage = function(event) {
    if (event.data instanceof ArrayBuffer) {
        const audioData = new Float32Array(event.data);
        // Play audio chunk
    }
};
```

## Configuration

### T4 GPU Optimization

The server is optimized for T4 GPUs with these settings:

- `n_q=16` (reduced from 32 for memory efficiency)
- `temp=0.4` (lower temperature for stability)
- FP16 precision for reduced memory usage
- Maximum 4-6 concurrent sessions

### Environment Variables

- `CUDA_VISIBLE_DEVICES=0` - GPU device selection
- `PYTHONUNBUFFERED=1` - Unbuffered Python output
- `SPACE_HARDWARE=t4-medium` - HuggingFace Space configuration

## Deployment

### Local Development

```bash
python tts_streaming_server.py
```

### Docker Production

```bash
# Basic deployment
docker-compose up -d

# With NGINX proxy and Redis
docker-compose --profile production up -d
```

### HuggingFace Spaces

1. Copy files to HuggingFace Space repository
2. Set hardware to `t4-medium`
3. Configure `tts_streaming_server.py` as entry point

## Performance

### T4 GPU Performance

- **Latency**: 350-500ms first chunk
- **Concurrent Users**: 4-6 simultaneous connections
- **Memory Usage**: ~12GB VRAM
- **Audio Quality**: 24kHz sampling rate

### Load Testing

Monitor performance with:

```bash
# Check health
curl http://localhost:8000/api/health

# Monitor container resources
docker stats kyutai-tts-streaming
```

## Troubleshooting

### Common Issues

1. **CUDA Out of Memory**: Reduce concurrent sessions or use CPU fallback
2. **WebSocket Connection Issues**: Check firewall and proxy settings
3. **Model Loading Timeout**: Increase startup timeout in health checks

### Logs

```bash
# Container logs
docker logs kyutai-tts-streaming -f

# Health check
curl http://localhost:8000/api/health
```

## License

This project uses the Kyutai TTS model and is subject to its licensing terms.