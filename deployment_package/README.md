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

# Kyutai TTS Service v3

A high-performance Text-to-Speech streaming server using Kyutai's Delayed Streams Modeling (DSM) technology, optimized for T4 GPU deployment with real-time WebSocket audio streaming.

## Features

- **Real-time Streaming**: WebSocket-based audio streaming with ~350-500ms latency
- **RESTful API**: Easy integration with external applications
- **T4 GPU Optimized**: Memory-efficient configuration for 16GB T4 GPUs
- **Docker Containerized**: Ready for production deployment
- **Multiple Interfaces**: WebSocket text input, keyboard input, and API calls
- **Voice Cloning**: Support for multiple voices and emotional tones

## Architecture

- **FastAPI**: High-performance async web framework
- **WebSockets**: Real-time bidirectional communication
- **Kyutai TTS**: 1.6B parameter model with streaming capability
- **Docker**: Containerized deployment with NVIDIA GPU support

## Quick Start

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