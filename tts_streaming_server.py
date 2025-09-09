"""
Kyutai TTS Streaming Server with WebSocket Audio and RESTful API
Optimized for T4 GPU with real-time audio streaming
"""

import asyncio
import json
import logging
import queue
import threading
import time
import signal
import os
from typing import Optional, Dict, List, Any
import uuid
from dataclasses import dataclass, asdict

import numpy as np
import torch
import websockets
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn

from moshi.models.loaders import CheckpointInfo
from moshi.models.tts import (
    DEFAULT_DSM_TTS_REPO,
    DEFAULT_DSM_TTS_VOICE_REPO,
    TTSModel,
    script_to_entries,
    Entry,
    ConditionAttributes
)
from moshi.conditioners import dropout_all_conditions
from moshi.models.lm import LMGen

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TTSRequest(BaseModel):
    text: str
    voice: str = "expresso/ex03-ex01_happy_001_channel1_334s.wav"
    session_id: Optional[str] = None
    stream: bool = True

class TTSResponse(BaseModel):
    session_id: str
    status: str
    message: Optional[str] = None

@dataclass
class AudioChunk:
    data: np.ndarray
    sample_rate: int
    session_id: str
    chunk_id: int
    timestamp: float

class TTSStreamingClient:
    def __init__(self, device: str = "cuda", max_concurrent: int = 4):
        self.device = torch.device(device)
        self.max_concurrent = max_concurrent
        self.active_sessions = {}
        self.model = None
        self.model_lock = threading.Lock()
        
    async def initialize_model(self):
        """Initialize TTS model with T4 GPU optimization"""
        if self.model is None:
            with self.model_lock:
                if self.model is None:  # Double check
                    logger.info("Loading Kyutai TTS model...")
                    checkpoint_info = CheckpointInfo.from_hf_repo(DEFAULT_DSM_TTS_REPO)
                    # T4 optimization: reduce n_q for memory efficiency
                    self.model = TTSModel.from_checkpoint_info(
                        checkpoint_info, 
                        n_q=16,  # Reduced from 32 for T4 memory constraints
                        temp=0.4,  # Lower temp for stability
                        device=self.device
                    )
                    logger.info("Model loaded successfully!")

    def create_session(self, voice_path: str) -> str:
        """Create a new TTS session"""
        if len(self.active_sessions) >= self.max_concurrent:
            raise HTTPException(status_code=503, detail="Server at capacity")
            
        session_id = str(uuid.uuid4())
        
        # Prepare voice conditioning
        if voice_path.endswith(".safetensors"):
            full_voice_path = voice_path
        else:
            full_voice_path = self.model.get_voice_path(voice_path)
            
        condition_attributes = self.model.make_condition_attributes(
            [full_voice_path], cfg_coef=2.0
        )
        
        self.active_sessions[session_id] = {
            'condition_attributes': condition_attributes,
            'audio_queue': asyncio.Queue(),
            'created_at': time.time(),
            'active': True
        }
        
        logger.info(f"Created session {session_id}")
        return session_id

    async def stream_text_to_audio(self, session_id: str, text: str):
        """Stream text to audio with real-time generation"""
        if session_id not in self.active_sessions:
            raise ValueError(f"Session {session_id} not found")
            
        session = self.active_sessions[session_id]
        condition_attributes = session['condition_attributes']
        audio_queue = session['audio_queue']
        
        # Prepare text entries
        entries = script_to_entries(
            self.model.tokenizer,
            self.model.machine.token_ids,
            self.model.mimi.frame_rate,
            [text],
            multi_speaker=False,
            padding_between=1,
        )
        
        chunk_id = 0
        
        def on_frame(frame):
            nonlocal chunk_id
            if (frame != -1).all():
                # Decode audio frame
                pcm = self.model.mimi.decode(frame[:, 1:, :]).cpu().numpy()
                audio_data = np.clip(pcm[0, 0], -1, 1)
                
                # Create audio chunk
                chunk = AudioChunk(
                    data=audio_data,
                    sample_rate=self.model.mimi.sample_rate,
                    session_id=session_id,
                    chunk_id=chunk_id,
                    timestamp=time.time()
                )
                
                # Add to queue (non-blocking)
                try:
                    audio_queue.put_nowait(chunk)
                    chunk_id += 1
                except asyncio.QueueFull:
                    logger.warning(f"Audio queue full for session {session_id}")

        # Generate audio with streaming callback
        try:
            with self.model.mimi.streaming(1):
                result = self.model.generate(
                    [entries],
                    [condition_attributes],
                    on_frame=on_frame
                )
                
            # Signal end of stream
            await audio_queue.put(None)
            
        except Exception as e:
            logger.error(f"Error generating audio for session {session_id}: {e}")
            await audio_queue.put(None)

    def cleanup_session(self, session_id: str):
        """Cleanup a TTS session"""
        if session_id in self.active_sessions:
            self.active_sessions[session_id]['active'] = False
            del self.active_sessions[session_id]
            logger.info(f"Cleaned up session {session_id}")

# Global TTS client
tts_client = TTSStreamingClient()

# FastAPI app
app = FastAPI(title="Kyutai TTS Streaming Server", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Initialize the TTS model on startup"""
    await tts_client.initialize_model()

@app.post("/api/tts/session", response_model=TTSResponse)
async def create_tts_session(request: TTSRequest):
    """Create a new TTS session"""
    try:
        session_id = tts_client.create_session(request.voice)
        return TTSResponse(
            session_id=session_id,
            status="created",
            message="Session created successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/tts/synthesize")
async def synthesize_text(request: TTSRequest):
    """Start text synthesis (non-blocking)"""
    try:
        session_id = request.session_id or tts_client.create_session(request.voice)
        
        # Start synthesis in background
        asyncio.create_task(
            tts_client.stream_text_to_audio(session_id, request.text)
        )
        
        return TTSResponse(
            session_id=session_id,
            status="processing",
            message="Text synthesis started"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.websocket("/ws/audio/{session_id}")
async def websocket_audio_stream(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time audio streaming"""
    await websocket.accept()
    
    if session_id not in tts_client.active_sessions:
        await websocket.close(code=1008, reason="Session not found")
        return
        
    session = tts_client.active_sessions[session_id]
    audio_queue = session['audio_queue']
    
    try:
        while session['active']:
            # Get audio chunk from queue
            chunk = await audio_queue.get()
            
            if chunk is None:  # End of stream
                await websocket.send_json({
                    "type": "end",
                    "session_id": session_id
                })
                break
                
            # Send audio data as binary
            audio_bytes = chunk.data.astype(np.float32).tobytes()
            
            # Send metadata first
            await websocket.send_json({
                "type": "audio_chunk",
                "session_id": chunk.session_id,
                "chunk_id": chunk.chunk_id,
                "sample_rate": chunk.sample_rate,
                "timestamp": chunk.timestamp,
                "size": len(audio_bytes)
            })
            
            # Send audio data
            await websocket.send_bytes(audio_bytes)
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for session {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error for session {session_id}: {e}")
    finally:
        tts_client.cleanup_session(session_id)

@app.websocket("/ws/text/{session_id}")
async def websocket_text_stream(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for streaming text input"""
    await websocket.accept()
    
    if session_id not in tts_client.active_sessions:
        await websocket.close(code=1008, reason="Session not found")
        return
    
    try:
        while True:
            # Receive text from client
            data = await websocket.receive_json()
            
            if data.get("type") == "text":
                text = data.get("text", "")
                if text.strip():
                    # Start synthesis
                    asyncio.create_task(
                        tts_client.stream_text_to_audio(session_id, text)
                    )
                    
                    await websocket.send_json({
                        "type": "ack",
                        "message": "Text received and processing started"
                    })
            elif data.get("type") == "end":
                break
                
    except WebSocketDisconnect:
        logger.info(f"Text WebSocket disconnected for session {session_id}")
    except Exception as e:
        logger.error(f"Text WebSocket error for session {session_id}: {e}")

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "active_sessions": len(tts_client.active_sessions),
        "max_concurrent": tts_client.max_concurrent,
        "model_loaded": tts_client.model is not None
    }

@app.get("/")
async def get_demo_page():
    """Simple HTML demo page"""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Kyutai TTS Streaming Demo</title>
        <script>
            let audioContext;
            let audioQueue = [];
            let isPlaying = false;
            
            async function initAudio() {
                audioContext = new (window.AudioContext || window.webkitAudioContext)();
            }
            
            async function playAudioChunk(audioData, sampleRate) {
                const audioBuffer = audioContext.createBuffer(1, audioData.length, sampleRate);
                audioBuffer.copyToChannel(audioData, 0);
                
                const source = audioContext.createBufferSource();
                source.buffer = audioBuffer;
                source.connect(audioContext.destination);
                source.start();
            }
            
            async function startStreaming() {
                await initAudio();
                
                // Create session
                const response = await fetch('/api/tts/session', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        text: '',
                        voice: 'expresso/ex03-ex01_happy_001_channel1_334s.wav'
                    })
                });
                
                const session = await response.json();
                const sessionId = session.session_id;
                
                // Connect to audio WebSocket
                const audioWs = new WebSocket(`ws://localhost:8000/ws/audio/${sessionId}`);
                const textWs = new WebSocket(`ws://localhost:8000/ws/text/${sessionId}`);
                
                audioWs.onmessage = async function(event) {
                    if (event.data instanceof ArrayBuffer) {
                        const audioData = new Float32Array(event.data);
                        await playAudioChunk(audioData, 24000);
                    }
                };
                
                // Text input handler
                document.getElementById('sendBtn').onclick = function() {
                    const text = document.getElementById('textInput').value;
                    textWs.send(JSON.stringify({type: 'text', text: text}));
                    document.getElementById('textInput').value = '';
                };
            }
        </script>
    </head>
    <body>
        <h1>Kyutai TTS Streaming Demo</h1>
        <div>
            <input type="text" id="textInput" placeholder="Enter text to synthesize..." style="width: 400px;">
            <button id="sendBtn">Send</button>
        </div>
        <button onclick="startStreaming()">Start Streaming</button>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    uvicorn.run(
        "tts_streaming_server:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        access_log=True
    )