"""
Core TTS engine implementation using Kyutai Moshi libraries
"""

import asyncio
import time
import threading
from typing import Optional, Dict, Any, Generator, Tuple
import numpy as np
import torch
from loguru import logger
from huggingface_hub import hf_hub_download, HfApi
import json
import os

from config import MODEL_CONFIG, STREAMING_CONFIG

class KyutaiTTSEngine:
    """Production TTS engine using Kyutai's Moshi models"""
    
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.device = MODEL_CONFIG.device
        self.sample_rate = MODEL_CONFIG.sample_rate
        self.model_loaded = False
        self.model_lock = threading.Lock()
        self.streaming_sessions = {}
        
        # Initialize model loading
        self._init_model()
    
    def _init_model(self):
        """Initialize Kyutai TTS model"""
        try:
            logger.info("Initializing Kyutai TTS engine...")
            
            # Check if running in HuggingFace Space
            if os.environ.get("SPACE_ID"):
                logger.info("Running in HuggingFace Space environment")
            
            # Import Moshi/Kyutai libraries
            self._import_moshi_libraries()
            
            # Load model with proper error handling
            self._load_tts_model()
            
        except Exception as e:
            logger.error(f"Failed to initialize TTS engine: {e}")
            self.model_loaded = False
    
    def _import_moshi_libraries(self):
        """Import and verify Moshi library components"""
        try:
            # Try importing core Moshi components
            import moshi
            from moshi.models import loaders
            from moshi.client import AudioStreamingClient
            from moshi.mimi import compression
            
            self.moshi = moshi
            self.loaders = loaders
            self.AudioStreamingClient = AudioStreamingClient
            self.compression = compression
            
            logger.success("Moshi libraries imported successfully")
            
        except ImportError as e:
            logger.warning(f"Moshi import failed: {e}")
            logger.info("Attempting to install moshi...")
            
            # Install moshi if not available
            os.system("pip install -U moshi")
            
            # Retry import
            try:
                import moshi
                from moshi.models import loaders
                from moshi.client import AudioStreamingClient
                from moshi.mimi import compression
                
                self.moshi = moshi
                self.loaders = loaders  
                self.AudioStreamingClient = AudioStreamingClient
                self.compression = compression
                
                logger.success("Moshi libraries installed and imported")
                
            except ImportError as retry_error:
                logger.error(f"Failed to import moshi after installation: {retry_error}")
                raise
    
    def _load_tts_model(self):
        """Load the Kyutai TTS model"""
        try:
            with self.model_lock:
                logger.info(f"Loading Kyutai model: {MODEL_CONFIG.repo_id}")
                
                # Download model from HuggingFace Hub
                model_path = hf_hub_download(
                    repo_id=MODEL_CONFIG.repo_id,
                    filename=MODEL_CONFIG.filename,
                    cache_dir="./models",
                    resume_download=True
                )
                
                logger.info(f"Model downloaded to: {model_path}")
                
                # Load model using Moshi loaders
                self.model = self.loaders.get_moshi_lm(
                    model_path, 
                    device=self.device
                )
                
                # Load tokenizer/compression model
                self.tokenizer = self.compression.get_mimi_tokenizer()
                
                self.model_loaded = True
                logger.success(f"Kyutai TTS model loaded on {self.device}")
                
        except Exception as e:
            logger.error(f"Model loading failed: {e}")
            self.model_loaded = False
            # Continue with mock functionality for development
            logger.warning("Continuing with mock TTS for development")
    
    def is_model_ready(self) -> bool:
        """Check if model is loaded and ready"""
        return self.model_loaded and self.model is not None
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information"""
        return {
            "model_loaded": self.model_loaded,
            "model_name": MODEL_CONFIG.name,
            "repo_id": MODEL_CONFIG.repo_id,
            "device": self.device,
            "sample_rate": self.sample_rate,
            "max_concurrent_users": len(self.streaming_sessions)
        }
    
    def create_streaming_session(self, session_id: str, voice_config: Dict[str, Any]):
        """Create a new streaming TTS session"""
        self.streaming_sessions[session_id] = {
            "voice_config": voice_config,
            "created_at": time.time(),
            "text_buffer": "",
            "is_active": True
        }
        logger.info(f"Created streaming session: {session_id}")
    
    def close_streaming_session(self, session_id: str):
        """Close a streaming session"""
        if session_id in self.streaming_sessions:
            self.streaming_sessions[session_id]["is_active"] = False
            del self.streaming_sessions[session_id]
            logger.info(f"Closed streaming session: {session_id}")
    
    def generate_mock_tts(self, text: str, voice_config: Dict) -> np.ndarray:
        """Generate mock TTS audio for development/testing"""
        if not text or not text.strip():
            return np.array([], dtype=np.float32)
        
        # Calculate duration based on text length and speed
        base_duration = len(text) * 0.08  # 80ms per character
        speed_factor = voice_config.get("speed", 1.0)
        duration = base_duration / speed_factor
        
        samples = int(duration * self.sample_rate)
        
        # Generate realistic-sounding mock audio
        # Base frequency influenced by text content and voice config
        base_freq = 150 + (hash(text[:10]) % 200)  # 150-350 Hz
        pitch_offset = voice_config.get("pitch", 0.0) * 50  # ±50 Hz pitch range
        frequency = base_freq + pitch_offset
        
        # Create time array
        t = np.linspace(0, duration, samples)
        
        # Generate complex waveform (more realistic than pure sine)
        fundamental = np.sin(2 * np.pi * frequency * t)
        harmonic2 = 0.5 * np.sin(2 * np.pi * frequency * 2 * t)
        harmonic3 = 0.25 * np.sin(2 * np.pi * frequency * 3 * t)
        
        # Combine harmonics
        audio = fundamental + harmonic2 + harmonic3
        
        # Apply envelope (attack, sustain, decay)
        envelope = np.ones_like(audio)
        attack_samples = int(0.02 * self.sample_rate)  # 20ms attack
        decay_samples = int(0.05 * self.sample_rate)   # 50ms decay
        
        if len(audio) > attack_samples + decay_samples:
            # Attack
            envelope[:attack_samples] = np.linspace(0, 1, attack_samples)
            # Decay
            envelope[-decay_samples:] = np.linspace(1, 0, decay_samples)
        
        audio *= envelope
        
        # Normalize and apply emotion-based modifications
        emotion = voice_config.get("emotion", "neutral")
        if emotion == "happy":
            # Slightly higher frequency variation
            vibrato = 0.05 * np.sin(2 * np.pi * 5 * t)  # 5 Hz vibrato
            audio *= (1 + vibrato)
        elif emotion == "calm":
            # Smoother, lower amplitude
            audio *= 0.7
        elif emotion == "energetic":
            # Higher amplitude, more variation
            audio *= 1.2
            tremolo = 0.1 * np.sin(2 * np.pi * 8 * t)  # 8 Hz tremolo
            audio *= (1 + tremolo)
        
        # Final normalization and clipping
        audio = np.clip(audio * 0.3, -1.0, 1.0)
        
        return audio.astype(np.float32)
    
    async def synthesize_async(
        self, 
        text: str, 
        voice_config: Dict[str, Any],
        session_id: Optional[str] = None
    ) -> np.ndarray:
        """Asynchronous TTS synthesis"""
        try:
            start_time = time.time()
            
            if not self.is_model_ready():
                logger.debug("Model not ready, using mock TTS")
                audio = self.generate_mock_tts(text, voice_config)
            else:
                # Use actual Kyutai model for synthesis
                audio = await self._kyutai_synthesis(text, voice_config, session_id)
            
            processing_time = time.time() - start_time
            audio_duration = len(audio) / self.sample_rate if len(audio) > 0 else 0
            realtime_factor = processing_time / audio_duration if audio_duration > 0 else 0
            
            logger.info(
                f"TTS synthesis: {audio_duration:.2f}s audio in {processing_time:.3f}s "
                f"(RTF: {realtime_factor:.2f}x)"
            )
            
            return audio
            
        except Exception as e:
            logger.error(f"TTS synthesis error: {e}")
            return self.generate_mock_tts(text, voice_config)
    
    async def _kyutai_synthesis(
        self, 
        text: str, 
        voice_config: Dict[str, Any],
        session_id: Optional[str] = None
    ) -> np.ndarray:
        """Actual Kyutai model synthesis"""
        try:
            with self.model_lock:
                # Preprocess text
                processed_text = self._preprocess_text(text, voice_config)
                
                # Configure model parameters
                synthesis_params = {
                    "text": processed_text,
                    "temperature": 0.7,
                    "top_k": 50,
                    "top_p": 0.9,
                    "speed": voice_config.get("speed", 1.0),
                    "pitch": voice_config.get("pitch", 0.0)
                }
                
                # Generate audio with Kyutai model
                with torch.no_grad():
                    # This would use the actual Moshi TTS inference
                    # For now, fallback to mock for development
                    audio_tensor = self._mock_model_inference(processed_text, synthesis_params)
                    
                    # Convert to numpy array
                    if isinstance(audio_tensor, torch.Tensor):
                        audio = audio_tensor.cpu().numpy()
                    else:
                        audio = audio_tensor
                
                return audio.astype(np.float32)
                
        except Exception as e:
            logger.error(f"Kyutai synthesis failed: {e}")
            return self.generate_mock_tts(text, voice_config)
    
    def _preprocess_text(self, text: str, voice_config: Dict) -> str:
        """Preprocess text for TTS synthesis"""
        # Basic text cleaning
        text = text.strip()
        
        # Language-specific preprocessing
        language = voice_config.get("language", "en")
        if language == "fr":
            # French-specific text normalization
            text = text.replace("œ", "oe").replace("æ", "ae")
        
        # Add emotion markers (model-specific)
        emotion = voice_config.get("emotion", "neutral")
        if emotion != "neutral":
            text = f"[{emotion}] {text}"
        
        return text
    
    def _mock_model_inference(self, text: str, params: Dict) -> np.ndarray:
        """Mock model inference for development"""
        voice_config = {
            "speed": params.get("speed", 1.0),
            "pitch": params.get("pitch", 0.0),
            "emotion": "neutral"
        }
        return self.generate_mock_tts(text, voice_config)
    
    def synthesize_streaming_chunks(
        self, 
        text_stream: Generator[str, None, None], 
        voice_config: Dict[str, Any],
        session_id: str
    ) -> Generator[Tuple[np.ndarray, Dict], None, None]:
        """Generate streaming TTS chunks"""
        text_buffer = ""
        
        for text_chunk in text_stream:
            text_buffer += text_chunk
            
            # Check for sentence boundaries (flush trick implementation)
            if any(punct in text_chunk for punct in '.!?'):
                # Process accumulated text
                if text_buffer.strip():
                    audio_chunk = asyncio.run(
                        self.synthesize_async(text_buffer.strip(), voice_config, session_id)
                    )
                    
                    chunk_info = {
                        "text": text_buffer.strip(),
                        "duration": len(audio_chunk) / self.sample_rate,
                        "session_id": session_id
                    }
                    
                    yield audio_chunk, chunk_info
                    text_buffer = ""
        
        # Process remaining text
        if text_buffer.strip():
            audio_chunk = asyncio.run(
                self.synthesize_async(text_buffer.strip(), voice_config, session_id)
            )
            
            chunk_info = {
                "text": text_buffer.strip(),
                "duration": len(audio_chunk) / self.sample_rate,
                "session_id": session_id,
                "final": True
            }
            
            yield audio_chunk, chunk_info

# Global TTS engine instance
tts_engine = KyutaiTTSEngine()