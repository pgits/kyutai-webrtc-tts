#!/usr/bin/env python3

"""
Kyutai TTS Client using Gradio Client
Works with the deployed HuggingFace Space
"""

import sys
import os
import tempfile
import subprocess
import platform
from pathlib import Path

try:
    from gradio_client import Client
    import requests
except ImportError:
    print("Installing required dependencies...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "gradio-client", "requests"])
    from gradio_client import Client
    import requests

class KyutaiTTSClient:
    def __init__(self, space_url="https://your-username-kyutai-tts-service.hf.space"):
        self.space_url = space_url
        self.client = None
        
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
    
    def synthesize_text(self, text, voice="expresso/ex03-ex01_happy_001_channel1_334s.wav", auto_play=True):
        """Synthesize text to speech"""
        if not self.client:
            if not self.connect():
                return None
                
        print(f"🎵 Synthesizing: '{text}'")
        print(f"🎭 Voice: {voice}")
        
        try:
            # Call the Gradio function with correct parameters
            result = self.client.predict(
                text,      # First parameter: text
                voice,     # Second parameter: voice  
                {},        # Third parameter: session_state (unnamed)
                api_name="/synthesize_and_stream"
            )
            
            if result and len(result) >= 2:
                audio_file = result[0]  # Audio file path
                status_message = result[1]  # Status message
                
                print(f"✅ {status_message}")
                
                # Debug: print the actual result structure
                print(f"🔍 Debug - Audio file type: {type(audio_file)}")
                print(f"🔍 Debug - Audio file content: {audio_file}")
                
                if audio_file:
                    # Handle different possible return formats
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
                        
                        if auto_play:
                            self.play_audio(audio_path)
                        
                        return audio_path
                    else:
                        print("❌ Could not extract audio file path")
                        return None
                else:
                    print("❌ No audio file received")
                    return None
            else:
                print("❌ Invalid response from server")
                return None
                
        except Exception as e:
            print(f"❌ Synthesis failed: {e}")
            return None
    
    def play_audio(self, audio_file):
        """Play audio file using system player"""
        print(f"🔊 Playing audio: {audio_file}")
        
        try:
            system = platform.system()
            
            if system == "Darwin":  # macOS
                subprocess.run(["afplay", audio_file], check=True)
            elif system == "Linux":
                # Try different players
                players = ["paplay", "aplay", "play", "mpg123", "ffplay"]
                for player in players:
                    if subprocess.run(["which", player], capture_output=True).returncode == 0:
                        subprocess.run([player, audio_file], check=True)
                        break
                else:
                    print("❌ No audio player found. Please install paplay, aplay, or play")
            elif system == "Windows":
                # Use Windows Media Player or similar
                os.startfile(audio_file)
            else:
                print(f"❌ Unsupported platform: {system}")
                
            print("🎵 Audio playback complete!")
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Audio playback failed: {e}")
        except Exception as e:
            print(f"❌ Audio playback error: {e}")

def main():
    if len(sys.argv) < 2:
        print("""
🎙️ Kyutai TTS Client

Usage:
    python3 gradio_tts_client.py "Text to synthesize"
    python3 gradio_tts_client.py "Text" --voice happy
    python3 gradio_tts_client.py "Text" --voice sad
    python3 gradio_tts_client.py "Text" --voice angry
    python3 gradio_tts_client.py "Text" --no-play

Examples:
    python3 gradio_tts_client.py "Hello world, this is a test"
    python3 gradio_tts_client.py "I am feeling sad today" --voice sad
    python3 gradio_tts_client.py "This is awesome!" --voice happy --no-play
        """)
        sys.exit(1)
    
    text = sys.argv[1]
    voice_map = {
        "happy": "expresso/ex03-ex01_happy_001_channel1_334s.wav",
        "sad": "expresso/ex03-ex01_sad_001_channel1_334s.wav",
        "angry": "expresso/ex03-ex01_angry_001_channel1_334s.wav"
    }
    
    voice = "expresso/ex03-ex01_happy_001_channel1_334s.wav"  # default
    auto_play = True
    
    # Parse arguments
    if "--voice" in sys.argv:
        idx = sys.argv.index("--voice")
        if idx + 1 < len(sys.argv):
            voice_name = sys.argv[idx + 1].lower()
            if voice_name in voice_map:
                voice = voice_map[voice_name]
            else:
                print(f"❌ Unknown voice: {voice_name}. Using happy voice.")
    
    if "--no-play" in sys.argv:
        auto_play = False
    
    print("🎙️ Kyutai TTS Client v3.0.4")
    print("=" * 50)
    
    client = KyutaiTTSClient()
    
    audio_file = client.synthesize_text(text, voice, auto_play)
    
    if audio_file:
        print(f"✅ Success! Audio file: {audio_file}")
    else:
        print("❌ Synthesis failed")
        sys.exit(1)

if __name__ == "__main__":
    main()