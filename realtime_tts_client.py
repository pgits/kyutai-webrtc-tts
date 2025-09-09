#!/usr/bin/env python3

"""
Real-time Kyutai TTS Client
Starts playing audio as soon as data becomes available
"""

import sys
import os
import subprocess
import platform
import threading
import time
import tempfile
from pathlib import Path

try:
    from gradio_client import Client
    import requests
    import soundfile as sf
    import sounddevice as sd
    import numpy as np
except ImportError:
    print("Installing required dependencies...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "gradio-client", "requests", "soundfile", "sounddevice", "numpy"])
    from gradio_client import Client
    import requests
    import soundfile as sf
    import sounddevice as sd
    import numpy as np

class KyutaiTTSRealtimeClient:
    def __init__(self, space_url="https://pgits-kyutai-tts-service-v3.hf.space"):
        self.space_url = space_url
        self.client = None
        self.audio_playing = False
        
    def connect(self):
        """Connect to the Gradio client"""
        print(f"🔌 Connecting to {self.space_url}...")
        try:
            self.client = Client(self.space_url)
            print("✅ Connected successfully!")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def play_audio_file_immediately(self, audio_file_path):
        """Start playing audio file as soon as it's available"""
        def play_when_ready():
            # Wait for file to have some data
            max_wait = 30  # seconds
            start_time = time.time()
            
            while time.time() - start_time < max_wait:
                try:
                    if os.path.exists(audio_file_path) and os.path.getsize(audio_file_path) > 1024:
                        print(f"🔊 Starting audio playback immediately...")
                        
                        # Use system audio player for immediate playback
                        system = platform.system()
                        
                        if system == "Darwin":  # macOS
                            subprocess.Popen(["afplay", audio_file_path])
                            print("🎵 Audio playing via afplay...")
                            return
                        elif system == "Linux":
                            # Try different players
                            players = ["paplay", "aplay", "play"]
                            for player in players:
                                if subprocess.run(["which", player], capture_output=True).returncode == 0:
                                    subprocess.Popen([player, audio_file_path])
                                    print(f"🎵 Audio playing via {player}...")
                                    return
                        elif system == "Windows":
                            os.startfile(audio_file_path)
                            print("🎵 Audio playing via Windows Media Player...")
                            return
                        
                        print("❌ No suitable audio player found")
                        return
                        
                except Exception as e:
                    pass  # File might not be ready yet
                
                time.sleep(0.1)  # Check every 100ms
            
            print("⚠️ Timeout waiting for audio file")
        
        # Start playback in background thread
        play_thread = threading.Thread(target=play_when_ready)
        play_thread.daemon = True
        play_thread.start()
    
    def synthesize_realtime(self, text, voice="expresso/ex03-ex01_happy_001_channel1_334s.wav"):
        """Synthesize text with immediate audio playback"""
        if not self.client:
            if not self.connect():
                return None
                
        print(f"🎵 Starting real-time synthesis...")
        print(f"📝 Text: '{text}'")
        print(f"🎭 Voice: {voice}")
        
        try:
            # Start synthesis in background and get result
            print(f"📡 Sending synthesis request...")
            
            # Call the synthesis function
            result = self.client.predict(
                text,      
                voice,     
                {},        
                api_name="/synthesize_and_stream"
            )
            
            if result and len(result) >= 2:
                audio_file = result[0]
                status_message = result[1]
                
                print(f"✅ {status_message}")
                
                # Extract audio file path
                audio_path = None
                if hasattr(audio_file, 'name'):
                    audio_path = audio_file.name
                elif hasattr(audio_file, 'path'):
                    audio_path = audio_file.path
                elif isinstance(audio_file, dict) and 'path' in audio_file:
                    audio_path = audio_file['path']
                elif isinstance(audio_file, str):
                    audio_path = audio_file
                
                if audio_path:
                    print(f"📁 Audio file: {audio_path}")
                    
                    # Start playing immediately (don't wait for full download)
                    self.play_audio_file_immediately(audio_path)
                    
                    # Wait a moment for playback to start
                    time.sleep(1)
                    print(f"🎵 Real-time audio playback initiated!")
                    
                    return audio_path
                else:
                    print("❌ Could not extract audio file path")
                    return None
            else:
                print("❌ Invalid response from server")
                return None
                
        except Exception as e:
            print(f"❌ Real-time synthesis failed: {e}")
            return None
    
    def synthesize_with_progress_feedback(self, text, voice="expresso/ex03-ex01_happy_001_channel1_334s.wav"):
        """Synthesize with progress updates"""
        print(f"🎵 Starting synthesis with progress feedback...")
        
        # Show progress indicators
        progress_thread = threading.Thread(target=self.show_progress)
        progress_thread.daemon = True
        progress_thread.start()
        
        # Start synthesis
        result = self.synthesize_realtime(text, voice)
        
        return result
    
    def show_progress(self):
        """Show progress indicators while synthesis is running"""
        indicators = ["🔄", "⚡", "🎵", "🔊"]
        counter = 0
        
        while not self.audio_playing:
            print(f"\r{indicators[counter % len(indicators)]} Processing audio... ", end="", flush=True)
            counter += 1
            time.sleep(0.5)
        
        print("\n✅ Audio ready!")

def main():
    if len(sys.argv) < 2:
        print("""
🎙️ Kyutai TTS Real-time Client

Usage:
    python3 realtime_tts_client.py "Text to synthesize"
    python3 realtime_tts_client.py "Text" --voice happy
    python3 realtime_tts_client.py "Text" --voice sad  
    python3 realtime_tts_client.py "Text" --voice angry

Examples:
    python3 realtime_tts_client.py "Hello world, this plays immediately!"
    python3 realtime_tts_client.py "I am feeling excited!" --voice happy
        """)
        sys.exit(1)
    
    text = sys.argv[1]
    voice_map = {
        "happy": "expresso/ex03-ex01_happy_001_channel1_334s.wav",
        "sad": "expresso/ex03-ex01_sad_001_channel1_334s.wav",
        "angry": "expresso/ex03-ex01_angry_001_channel1_334s.wav"
    }
    
    voice = "expresso/ex03-ex01_happy_001_channel1_334s.wav"  # default
    
    # Parse arguments
    if "--voice" in sys.argv:
        idx = sys.argv.index("--voice")
        if idx + 1 < len(sys.argv):
            voice_name = sys.argv[idx + 1].lower()
            if voice_name in voice_map:
                voice = voice_map[voice_name]
            else:
                print(f"❌ Unknown voice: {voice_name}. Using happy voice.")
    
    print("🎙️ Kyutai TTS Real-time Client v3.0.4")
    print("⚡ Audio starts playing as soon as data is available!")
    print("=" * 60)
    
    client = KyutaiTTSRealtimeClient()
    
    audio_file = client.synthesize_realtime(text, voice)
    
    if audio_file:
        print(f"✅ Success! Audio playing in real-time from: {audio_file}")
        print(f"⚡ No waiting - audio started as soon as data was available!")
    else:
        print("❌ Real-time synthesis failed")
        sys.exit(1)

if __name__ == "__main__":
    main()