# Comprehensive Streaming TTS Service Architecture Plan

Based on research into unmute.sh, Kyutai Moshi libraries, and WebRTC streaming patterns, this document outlines the architectural plan for creating a streaming voice TTS capability.

## Core Architecture Overview

### **Hybrid WebRTC + WebSocket Architecture**
- **WebSocket**: Handle signaling, text streaming input, voice configuration, and control messages
- **WebRTC**: Ultra-low latency audio streaming output to clients
- **Rust Backend**: Leverage Kyutai's proven Rust server for production-grade streaming TTS

## Technical Stack

### **Backend Components**
1. **Kyutai TTS Rust Server** (`kyutai/tts-1.6b-en_fr`)
   - Streaming TTS with 350ms latency
   - Support for 32+ simultaneous connections on L40S GPU 
   - Real-time factor of 3x performance
   - WebSocket-based streaming access

2. **WebRTC Signaling Server**
   - Handle peer connection establishment
   - Manage audio codec negotiation  
   - Route audio streams between TTS engine and clients

3. **Voice Configuration Manager**
   - Dynamic voice model loading
   - Voice parameter tuning (pitch, speed, emotion)
   - A/B testing different voice models

### **Frontend/Client Components**
1. **WebSocket Client**
   - Stream text input in real-time
   - Send voice configuration changes
   - Handle connection state management

2. **WebRTC Audio Player**
   - Receive and play TTS audio streams
   - Handle audio buffering and smoothing
   - Manage audio quality adaptation

## Streaming Protocol Design

### **Text Input Stream** (Client → Server)
```json
{
  "type": "text_chunk",
  "data": "Hello world, this is streaming text...",
  "voice_config": "voice_id_1",
  "stream_id": "unique_session_id",
  "sequence": 1,
  "is_final": false
}
```

### **Audio Output Stream** (Server → Client via WebRTC)
- **Codec**: Opus (optimized for speech, low latency)
- **Sample Rate**: 24kHz (Kyutai TTS native)
- **Bitrate**: Adaptive based on network conditions
- **Chunking**: 20ms audio frames for real-time playback

### **Voice Configuration Protocol**
```json
{
  "type": "voice_config",
  "voice_id": "kyutai_voice_en_1",
  "parameters": {
    "speed": 1.0,
    "pitch": 0.0,
    "emotion": "neutral",
    "language": "en"
  },
  "apply_immediately": true
}
```

## Implementation Strategy

### **Phase 1: Core Streaming TTS**
1. **Kyutai Integration**
   - Set up Rust TTS server with WebSocket endpoint
   - Implement text streaming with "flush trick" for low latency
   - Configure GPU acceleration and batch processing

2. **WebSocket Text Handler**
   - Real-time text chunk processing
   - Buffer management for partial sentences
   - Stream state synchronization

### **Phase 2: WebRTC Audio Streaming**
1. **Audio Stream Pipeline**
   - TTS output → WebRTC encoder → Client audio player
   - Implement audio buffering to prevent dropouts
   - Add adaptive bitrate based on network conditions

2. **Signaling Server**
   - ICE candidate exchange
   - SDP offer/answer handling
   - Connection state management

### **Phase 3: Voice Selection System**

1. **Voice Model Management**
   - Dynamic loading of multiple Kyutai TTS voice models
   - Voice preview/sample generation
   - Real-time voice switching during streaming

2. **Configuration Interface**
   - Voice parameter controls (speed, pitch, emotion)
   - Language selection (English/French supported by kyutai/tts-1.6b-en_fr)
   - Custom voice model upload capability

## Performance Optimizations

### **Latency Reduction Techniques**
1. **Kyutai's "Flush Trick"**
   - Process text chunks at 4x real-time when detecting sentence boundaries
   - Reduce response latency to ~125ms for sentence processing

2. **Predictive Audio Buffering**
   - Pre-generate audio for common words/phrases
   - Implement intelligent buffering for smooth playback

3. **GPU Optimization**
   - Batch multiple client requests efficiently
   - Utilize L40S GPU's capability for 64 simultaneous connections

### **Network Resilience**
1. **Adaptive Streaming**
   - Dynamic audio quality adjustment based on network conditions
   - Fallback to WebSocket audio streaming if WebRTC fails

2. **Error Recovery**
   - Reconnection logic for dropped WebSocket connections
   - Audio continuity during brief network interruptions

## Voice Configuration System Design

### **Voice Model Architecture**
```javascript
{
  "voice_models": [
    {
      "id": "kyutai_en_neutral",
      "name": "English Neutral",
      "language": "en",
      "model_path": "kyutai/tts-1.6b-en_fr",
      "parameters": {
        "speed_range": [0.5, 2.0],
        "pitch_range": [-1.0, 1.0],
        "emotions": ["neutral", "happy", "calm", "energetic"]
      }
    },
    {
      "id": "kyutai_fr_neutral", 
      "name": "French Neutral",
      "language": "fr",
      "model_path": "kyutai/tts-1.6b-en_fr",
      "parameters": {
        "speed_range": [0.5, 2.0],
        "pitch_range": [-1.0, 1.0], 
        "emotions": ["neutral", "happy", "calm", "energetic"]
      }
    }
  ]
}
```

### **Real-time Voice Switching**
- Seamless voice changes mid-stream without audio interruption
- Voice configuration caching for instant switching
- Preview mode for testing voice settings before applying

## Implementation Roadmap

### **Phase 1: Foundation (Weeks 1-3)**
1. **Environment Setup**
   - Set up Kyutai Moshi development environment
   - Configure Rust TTS server with GPU acceleration
   - Install and test `moshi` PyTorch/MLX clients

2. **Basic Streaming TTS**
   - Implement WebSocket server for text input streaming
   - Integrate with Kyutai TTS Rust server
   - Basic text chunking and processing logic
   - Test with simple text-to-audio streaming

### **Phase 2: WebRTC Integration (Weeks 4-6)**
1. **WebRTC Setup**
   - Implement WebRTC signaling server
   - Configure audio codec support (Opus)
   - Set up ICE servers and STUN/TURN infrastructure

2. **Audio Pipeline**
   - Connect TTS output to WebRTC audio streams
   - Implement audio buffering and synchronization
   - Add network quality monitoring and adaptation

### **Phase 3: Voice System (Weeks 7-9)**
1. **Voice Model Management**
   - Multi-voice model loading system
   - Voice parameter control interface
   - Real-time voice switching capability

2. **Configuration API**
   - RESTful API for voice management
   - WebSocket commands for real-time config changes
   - Voice preview and testing endpoints

### **Phase 4: Production Optimization (Weeks 10-12)**
1. **Performance Tuning**
   - Implement Kyutai's "flush trick" optimization
   - GPU batch processing optimization
   - Memory management and resource pooling

2. **Production Features**
   - Connection pooling and load balancing
   - Monitoring and analytics
   - Error recovery and failover systems

## Technology Showcase Features

### **Demo Interface**
1. **Real-time Text Input**
   - Live typing with immediate audio output
   - Sentence boundary detection and processing
   - Visual feedback for processing state

2. **Voice Gallery**
   - Interactive voice selection interface
   - Real-time parameter adjustment sliders
   - A/B voice comparison tools

3. **Performance Metrics**
   - Real-time latency monitoring
   - Audio quality indicators
   - Connection status and diagnostics

### **Advanced Capabilities**
1. **Streaming Text Processing**
   - Handle incomplete sentences gracefully
   - Smart punctuation and pause insertion
   - Context-aware pronunciation

2. **Multi-client Support**
   - Concurrent stream handling (up to 64 clients)
   - Per-client voice configuration
   - Resource allocation and prioritization

## Expected Performance Metrics

- **Latency**: ~350ms end-to-end (text input to audio output)
- **Throughput**: 64 simultaneous connections on L40S GPU
- **Real-time Factor**: 3x faster than real-time processing
- **Audio Quality**: 24kHz, Opus-encoded streaming audio
- **Network Efficiency**: Adaptive bitrate 32-128 kbps

## Key Research Sources

### **Unmute.sh Architecture**
- WebSocket-based real-time communication
- Kyutai TTS Rust server integration with streaming capabilities
- "Flush trick" for latency reduction (125ms processing time)
- Production performance: 64 simultaneous connections on L40S GPU

### **Kyutai Moshi Libraries**
- Repository: `github.com/kyutai-labs/moshi` - Speech-text foundation model with full-duplex dialogue
- Repository: `github.com/kyutai-labs/delayed-streams-modeling` - Core TTS/STT implementation
- Model: `kyutai/tts-1.6b-en_fr` - 1.6B parameter multilingual TTS model
- Available implementations: PyTorch (research), Rust (production), MLX (Apple devices)

### **WebRTC Streaming Patterns**
- Hybrid WebRTC + WebSocket architecture for optimal performance
- WebSocket for signaling and control, WebRTC for low-latency audio streaming
- Opus codec optimization for speech with adaptive bitrate
- 2024 patterns include integration with AI services for real-time processing

This architecture leverages cutting-edge capabilities of Kyutai's Moshi libraries while implementing modern WebRTC streaming patterns to create a showcase-worthy streaming TTS service that demonstrates the future of real-time voice synthesis.