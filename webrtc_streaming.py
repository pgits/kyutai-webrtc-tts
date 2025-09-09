"""
WebRTC streaming implementation for real-time TTS audio delivery
"""

import asyncio
import json
import time
from typing import Dict, Any, Optional, Callable, List
import numpy as np
from loguru import logger
import threading
import queue
from dataclasses import dataclass

try:
    from gradio_webrtc import WebRTC, ReplyOnPause, StreamHandler
except ImportError:
    logger.warning("gradio-webrtc not available, using mock implementation")
    WebRTC = None
    ReplyOnPause = None
    StreamHandler = None

from config import WEBRTC_CONFIG, STREAMING_CONFIG
from tts_engine import tts_engine

@dataclass
class StreamingSession:
    """Streaming session information"""
    session_id: str
    voice_config: Dict[str, Any]
    created_at: float
    is_active: bool = True
    text_buffer: str = ""
    audio_queue: queue.Queue = None
    
    def __post_init__(self):
        if self.audio_queue is None:
            self.audio_queue = queue.Queue()

class WebRTCStreamingHandler:
    """WebRTC streaming handler for real-time TTS"""
    
    def __init__(self):
        self.sessions: Dict[str, StreamingSession] = {}
        self.session_lock = threading.Lock()
        self.is_streaming = False
        self.stream_thread = None
        
    def create_session(self, session_id: str, voice_config: Dict[str, Any]) -> StreamingSession:
        """Create new streaming session"""
        with self.session_lock:
            session = StreamingSession(
                session_id=session_id,
                voice_config=voice_config,
                created_at=time.time()
            )
            self.sessions[session_id] = session
            
            # Create TTS engine session
            tts_engine.create_streaming_session(session_id, voice_config)
            
            logger.info(f"Created WebRTC session: {session_id}")
            return session
    
    def close_session(self, session_id: str):
        """Close streaming session"""
        with self.session_lock:
            if session_id in self.sessions:
                self.sessions[session_id].is_active = False
                tts_engine.close_streaming_session(session_id)
                del self.sessions[session_id]
                logger.info(f"Closed WebRTC session: {session_id}")
    
    def update_voice_config(self, session_id: str, voice_config: Dict[str, Any]):
        """Update voice configuration for session"""
        with self.session_lock:
            if session_id in self.sessions:
                self.sessions[session_id].voice_config.update(voice_config)
                logger.debug(f"Updated voice config for session {session_id}")
    
    def process_text_chunk(self, session_id: str, text_chunk: str) -> Optional[np.ndarray]:
        """Process incoming text chunk and generate audio"""
        if session_id not in self.sessions:
            logger.warning(f"Session not found: {session_id}")
            return None
        
        session = self.sessions[session_id]
        if not session.is_active:
            return None
        
        try:
            # Add text to buffer
            session.text_buffer += text_chunk
            
            # Check for flush conditions (sentence boundaries)
            should_flush = any(punct in text_chunk for punct in '.!?;')
            
            if should_flush and session.text_buffer.strip():
                # Generate TTS for accumulated text
                audio_data = asyncio.run(
                    tts_engine.synthesize_async(
                        session.text_buffer.strip(),
                        session.voice_config,
                        session_id
                    )
                )
                
                # Clear buffer after processing
                session.text_buffer = ""
                
                return audio_data
            
            return None
            
        except Exception as e:
            logger.error(f"Text processing error for session {session_id}: {e}")
            return None
    
    def flush_session(self, session_id: str) -> Optional[np.ndarray]:
        """Flush remaining text in session buffer"""
        if session_id not in self.sessions:
            return None
        
        session = self.sessions[session_id]
        if session.text_buffer.strip():
            try:
                audio_data = asyncio.run(
                    tts_engine.synthesize_async(
                        session.text_buffer.strip(),
                        session.voice_config,
                        session_id
                    )
                )
                session.text_buffer = ""
                return audio_data
            except Exception as e:
                logger.error(f"Flush error for session {session_id}: {e}")
        
        return None

class TTSWebRTCInterface:
    """Complete WebRTC interface for TTS streaming"""
    
    def __init__(self):
        self.streaming_handler = WebRTCStreamingHandler()
        self.current_session_id = None
        
    def create_webrtc_component(self) -> Optional[object]:
        """Create WebRTC component if available"""
        if WebRTC is None:
            logger.warning("WebRTC component not available")
            return None
        
        try:
            webrtc = WebRTC(
                label="🎤 Real-time TTS Audio Stream",
                modality="audio",
                mode="send-receive",  # Bidirectional for future voice input
                rtc_configuration={
                    "iceServers": [
                        {"urls": "stun:stun.l.google.com:19302"},
                        {"urls": "stun:stun1.l.google.com:19302"}
                    ]
                },
                pulse_color="#ff6b35",  # Orange pulse for TTS activity
            )
            
            return webrtc
            
        except Exception as e:
            logger.error(f"Failed to create WebRTC component: {e}")
            return None
    
    def create_streaming_interface(self, voice_config: Dict[str, Any]):
        """Create complete streaming interface"""
        components = {}
        
        # Create WebRTC component
        webrtc_component = self.create_webrtc_component()
        if webrtc_component:
            components["webrtc"] = webrtc_component
        
        # Streaming controls
        components.update({
            "session_status": f"Ready - Voice: {voice_config.get('voice_id', 'default')}",
            "latency_info": "Target: 350ms end-to-end",
            "connection_info": "WebRTC: Disconnected"
        })
        
        return components
    
    def handle_text_stream(self, text_input: str, voice_config: Dict[str, Any]) -> tuple:
        """Handle streaming text input"""
        try:
            # Create session if needed
            if self.current_session_id is None:
                self.current_session_id = f"session_{int(time.time() * 1000)}"
                self.streaming_handler.create_session(self.current_session_id, voice_config)
            
            # Update voice config
            self.streaming_handler.update_voice_config(self.current_session_id, voice_config)
            
            # Process text
            if text_input and text_input.strip():
                audio_data = self.streaming_handler.process_text_chunk(
                    self.current_session_id, 
                    text_input
                )
                
                if audio_data is not None and len(audio_data) > 0:
                    # Convert for Gradio audio component
                    audio_output = (tts_engine.sample_rate, audio_data)
                    status = f"Generated {len(audio_data)/tts_engine.sample_rate:.2f}s audio"
                    return audio_output, status
            
            return None, "Processing text..."
            
        except Exception as e:
            error_msg = f"Streaming error: {str(e)}"
            logger.error(error_msg)
            return None, error_msg
    
    def stop_streaming(self):
        """Stop current streaming session"""
        if self.current_session_id:
            # Flush any remaining text
            final_audio = self.streaming_handler.flush_session(self.current_session_id)
            self.streaming_handler.close_session(self.current_session_id)
            self.current_session_id = None
            
            if final_audio is not None and len(final_audio) > 0:
                return (tts_engine.sample_rate, final_audio), "Session completed"
            
        return None, "Session stopped"
    
    def get_session_stats(self) -> Dict[str, Any]:
        """Get current session statistics"""
        with self.streaming_handler.session_lock:
            active_sessions = len([s for s in self.streaming_handler.sessions.values() if s.is_active])
            
            stats = {
                "active_sessions": active_sessions,
                "total_sessions": len(self.streaming_handler.sessions),
                "current_session": self.current_session_id,
                "engine_ready": tts_engine.is_model_ready(),
                "model_info": tts_engine.get_model_info()
            }
            
            return stats

# Mock WebRTC implementation for when gradio-webrtc is not available
class MockWebRTC:
    """Mock WebRTC component for development"""
    
    def __init__(self, **kwargs):
        self.label = kwargs.get("label", "Mock WebRTC")
        self.modality = kwargs.get("modality", "audio")
        logger.info(f"Created mock WebRTC component: {self.label}")
    
    def stream(self, fn):
        """Mock stream decorator"""
        def wrapper(*args, **kwargs):
            logger.debug("Mock WebRTC stream called")
            return fn(*args, **kwargs)
        return wrapper

# Use mock if WebRTC not available
if WebRTC is None:
    WebRTC = MockWebRTC

# Global streaming interface
streaming_interface = TTSWebRTCInterface()