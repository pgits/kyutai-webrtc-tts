#!/usr/bin/env python3

"""
Kyutai TTS Streaming Client
Real-time streaming audio playback (no waiting for file completion)
"""

import sys
import os
import tempfile
import subprocess
import platform
import threading
import time
import json
from pathlib import Path

try:
    import websocket
    import requests
    import numpy as np
    import sounddevice as sd
    import soundfile as sf
except ImportError:
    print("Installing required dependencies...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "websocket-client", "requests", "numpy", "sounddevice", "soundfile"])
    import websocket
    import requests
    import numpy as np
    import sounddevice as sd
    import soundfile as sf

class KyutaiTTSStreamingClient:
    def __init__(self, service_url="https://pgits-kyutai-tts-service-v3.hf.space"):
        self.service_url = service_url
        self.session_id = None
        self.audio_chunks = []
        self.stream_active = False
        self.sample_rate = 24000  # Kyutai TTS sample rate
        
    def create_session(self, text, voice):
        """Create a TTS session and get session ID"""
        print(f"🔌 Creating streaming session...")
        
        # First, create a session via HTTP API
        session_data = {
            "text": text,
            "voice": voice,
            "streaming": True
        }
        
        try:
            response = requests.post(
                f"{self.service_url}/api/tts/session",
                json=session_data,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                self.session_id = result.get("session_id")
                print(f"✅ Session created: {self.session_id}")
                return True
            else:
                print(f"❌ Session creation failed: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Session creation error: {e}")
            return False
    
    def on_websocket_message(self, ws, message):
        """Handle incoming audio chunks from WebSocket"""
        try:
            # Parse the audio chunk
            if isinstance(message, bytes):
                # Raw audio data
                audio_data = np.frombuffer(message, dtype=np.float32)
                self.audio_chunks.append(audio_data)
                
                # Play audio chunk immediately (streaming)
                if len(audio_data) > 0:
                    sd.play(audio_data, self.sample_rate)
                    
            else:
                # JSON message with metadata
                data = json.loads(message)
                if data.get("type") == "audio_chunk":
                    # Base64 encoded audio data
                    import base64
                    audio_bytes = base64.b64decode(data["data"])
                    audio_data = np.frombuffer(audio_bytes, dtype=np.float32)
                    self.audio_chunks.append(audio_data)
                    
                    # Play immediately
                    if len(audio_data) > 0:
                        sd.play(audio_data, self.sample_rate)
                        
                elif data.get("type") == "status":
                    print(f"📡 {data.get('message', '')}")
                    
                elif data.get("type") == "complete":
                    print(f"✅ Streaming complete!")
                    self.stream_active = False
                    
        except Exception as e:
            print(f"❌ WebSocket message error: {e}")
    
    def on_websocket_error(self, ws, error):
        """Handle WebSocket errors"""
        print(f"❌ WebSocket error: {error}")
        self.stream_active = False
    
    def on_websocket_close(self, ws, close_status_code, close_msg):
        """Handle WebSocket close"""
        print(f"📡 WebSocket closed: {close_status_code} - {close_msg}")
        self.stream_active = False
    
    def on_websocket_open(self, ws):
        """Handle WebSocket open"""
        print(f"📡 WebSocket connected, starting stream...")
        self.stream_active = True
        
        # Send start streaming command
        start_command = {
            "action": "start_stream",
            "session_id": self.session_id
        }
        ws.send(json.dumps(start_command))
    
    def synthesize_streaming(self, text, voice="expresso/ex03-ex01_happy_001_channel1_334s.wav"):
        """Synthesize text with real-time streaming audio"""
        print(f"🎵 Starting streaming synthesis...")
        print(f"📝 Text: '{text}'")
        print(f"🎭 Voice: {voice}")
        
        # Create session first
        if not self.create_session(text, voice):
            return False
        
        # Connect to WebSocket for streaming audio
        ws_url = f"wss://pgits-kyutai-tts-service-v3.hf.space/ws/audio/{self.session_id}"
        print(f"📡 Connecting to WebSocket: {ws_url}")
        
        try:
            # Create WebSocket connection
            ws = websocket.WebSocketApp(
                ws_url,
                on_message=self.on_websocket_message,
                on_error=self.on_websocket_error,
                on_close=self.on_websocket_close,
                on_open=self.on_websocket_open
            )
            
            # Run WebSocket in background thread
            ws_thread = threading.Thread(target=ws.run_forever)
            ws_thread.daemon = True
            ws_thread.start()
            
            # Wait for streaming to complete
            print(f"🔊 Audio streaming started...")
            while self.stream_active and ws_thread.is_alive():
                time.sleep(0.1)
            
            print(f"✅ Streaming synthesis complete!")
            return True
            
        except Exception as e:
            print(f"❌ Streaming error: {e}")
            return False
    
    def save_streamed_audio(self, output_file=None):
        """Save the streamed audio chunks to a file"""
        if not self.audio_chunks:
            print("❌ No audio chunks to save")
            return None
        
        if output_file is None:
            output_file = f"streamed_audio_{int(time.time())}.wav"
        
        # Concatenate all audio chunks
        full_audio = np.concatenate(self.audio_chunks)
        
        # Save as WAV file
        sf.write(output_file, full_audio, self.sample_rate)
        print(f"💾 Streamed audio saved: {output_file}")
        return output_file

def main():
    if len(sys.argv) < 2:
        print("""
🎙️ Kyutai TTS Streaming Client

Usage:
    python3 streaming_tts_client.py "Text to synthesize"
    python3 streaming_tts_client.py "Text" --voice happy
    python3 streaming_tts_client.py "Text" --voice sad
    python3 streaming_tts_client.py "Text" --voice angry
    python3 streaming_tts_client.py "Text" --save output.wav

Examples:
    python3 streaming_tts_client.py "Hello world, streaming audio!"
    python3 streaming_tts_client.py "I am feeling sad today" --voice sad --save sad_audio.wav
        """)
        sys.exit(1)
    
    text = sys.argv[1]
    voice_map = {
        "happy": "expresso/ex03-ex01_happy_001_channel1_334s.wav",
        "sad": "expresso/ex03-ex01_sad_001_channel1_334s.wav",
        "angry": "expresso/ex03-ex01_angry_001_channel1_334s.wav"
    }
    
    voice = "expresso/ex03-ex01_happy_001_channel1_334s.wav"  # default
    save_file = None
    
    # Parse arguments
    if "--voice" in sys.argv:
        idx = sys.argv.index("--voice")
        if idx + 1 < len(sys.argv):
            voice_name = sys.argv[idx + 1].lower()
            if voice_name in voice_map:
                voice = voice_map[voice_name]
            else:
                print(f"❌ Unknown voice: {voice_name}. Using happy voice.")
    
    if "--save" in sys.argv:
        idx = sys.argv.index("--save")
        if idx + 1 < len(sys.argv):
            save_file = sys.argv[idx + 1]
        else:
            save_file = "streamed_output.wav"
    
    print("🎙️ Kyutai TTS Streaming Client v3.0.4")
    print("=" * 50)
    
    client = KyutaiTTSStreamingClient()
    
    success = client.synthesize_streaming(text, voice)
    
    if success:
        print("✅ Streaming synthesis completed!")
        
        if save_file:
            client.save_streamed_audio(save_file)
    else:
        print("❌ Streaming synthesis failed")
        sys.exit(1)

if __name__ == "__main__":
    main()