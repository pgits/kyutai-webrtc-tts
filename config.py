"""
Configuration settings for TTS GPU Service v3
"""

import os
from typing import Dict, Any, List
from dataclasses import dataclass

@dataclass
class ModelConfig:
    """Model configuration settings"""
    name: str
    repo_id: str
    filename: str
    device: str = "cuda"
    sample_rate: int = 24000
    max_length: int = 1024

@dataclass
class VoiceProfile:
    """Voice profile configuration"""
    id: str
    name: str
    language: str
    model_config: ModelConfig
    speed_range: tuple = (0.5, 2.0)
    pitch_range: tuple = (-1.0, 1.0)
    emotions: List[str] = None

    def __post_init__(self):
        if self.emotions is None:
            self.emotions = ["neutral", "happy", "calm", "energetic"]

class ServiceConfig:
    """Service configuration"""
    
    # Hardware and performance
    DEVICE = "cuda" if os.environ.get("CUDA_VISIBLE_DEVICES") else "cpu"
    MODEL_SAMPLE_RATE = 24000
    AUDIO_CHUNK_SIZE = 1024
    
    # Deployment configuration
    SPACE_HARDWARE = os.environ.get("SPACE_HARDWARE", "cpu-basic")
    MAX_CONCURRENT_USERS = 32 if "l40s" in SPACE_HARDWARE.lower() else 8
    
    # Model configurations
    KYUTAI_TTS_MODEL = ModelConfig(
        name="Kyutai TTS 1.6B",
        repo_id="kyutai/tts-1.6b-en_fr", 
        filename="pytorch_model.bin",
        device=DEVICE,
        sample_rate=MODEL_SAMPLE_RATE
    )
    
    # Voice profiles
    VOICE_PROFILES = {
        "kyutai_en_neutral": VoiceProfile(
            id="kyutai_en_neutral",
            name="English Neutral",
            language="en",
            model_config=KYUTAI_TTS_MODEL,
            emotions=["neutral", "happy", "calm", "energetic", "professional"]
        ),
        "kyutai_fr_neutral": VoiceProfile(
            id="kyutai_fr_neutral", 
            name="French Neutral",
            language="fr",
            model_config=KYUTAI_TTS_MODEL,
            emotions=["neutral", "happy", "calm", "energetic", "professional"]
        ),
        "kyutai_en_expressive": VoiceProfile(
            id="kyutai_en_expressive",
            name="English Expressive", 
            language="en",
            model_config=KYUTAI_TTS_MODEL,
            emotions=["neutral", "happy", "excited", "dramatic", "storytelling"]
        )
    }
    
    # Streaming configuration
    STREAMING_CONFIG = {
        "chunk_duration_ms": 20,  # 20ms audio chunks
        "buffer_size": 4096,
        "flush_threshold": 0.5,  # Trigger flush at sentence boundaries
        "latency_target_ms": 350,  # Target end-to-end latency
    }
    
    # WebRTC configuration
    WEBRTC_CONFIG = {
        "audio_codec": "opus",
        "sample_rate": MODEL_SAMPLE_RATE,
        "channels": 1,
        "bitrate_range": (32000, 128000),  # 32-128 kbps
        "frame_duration": 20,  # 20ms frames
    }
    
    # Gradio interface configuration  
    GRADIO_CONFIG = {
        "server_name": "0.0.0.0",
        "server_port": 7860,
        "share": False,
        "debug": False,
        "show_error": True,
        "theme": "soft",
        "title": "TTS GPU Service v3",
        "description": "Real-time streaming TTS with Kyutai Moshi"
    }
    
    # Logging configuration
    LOG_CONFIG = {
        "level": "INFO",
        "format": "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{line} - {message}",
        "rotation": "500 MB",
        "retention": "7 days"
    }

# Export commonly used configurations
VOICE_PROFILES = ServiceConfig.VOICE_PROFILES
STREAMING_CONFIG = ServiceConfig.STREAMING_CONFIG
WEBRTC_CONFIG = ServiceConfig.WEBRTC_CONFIG
MODEL_CONFIG = ServiceConfig.KYUTAI_TTS_MODEL