#!/usr/bin/env python3
"""
Simple working proxy server for TTS with proper file serving
"""

import sys
import json
import tempfile
import shutil
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler

try:
    from gradio_client import Client
except ImportError:
    print("Installing gradio-client...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "gradio-client"])
    from gradio_client import Client

# Global file mapping to store audio files
AUDIO_FILES = {}

class WorkingTTSHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(Path(__file__).parent), **kwargs)
        
    def end_headers(self):
        # Add CORS headers
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()
    
    def do_GET(self):
        if self.path.startswith('/audio/'):
            self.serve_audio_file()
        else:
            super().do_GET()
    
    def do_POST(self):
        if self.path == '/api/synthesize':
            self.handle_tts_synthesis()
        else:
            super().do_POST()
    
    def serve_audio_file(self):
        try:
            filename = self.path.split('/')[-1]
            print(f"🔍 Looking for audio file: {filename}")
            
            if filename in AUDIO_FILES:
                audio_path = AUDIO_FILES[filename]
                print(f"🔍 Found file mapping: {audio_path}")
                
                if audio_path and Path(audio_path).exists():
                    print(f"✅ Serving audio file: {audio_path}")
                    
                    self.send_response(200)
                    self.send_header('Content-Type', 'audio/wav')
                    self.send_header('Cache-Control', 'no-cache')
                    self.end_headers()
                    
                    with open(audio_path, 'rb') as f:
                        self.wfile.write(f.read())
                    return
            
            print(f"❌ Audio file not found: {filename}")
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'Audio file not found')
            
        except Exception as e:
            print(f"❌ Audio serve error: {e}")
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Error: {e}".encode())
    
    def handle_tts_synthesis(self):
        try:
            # Parse request
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            request_data = json.loads(post_data.decode('utf-8'))
            
            text = request_data.get('text', '')
            voice = request_data.get('voice', 'expresso/ex03-ex01_happy_001_channel1_334s.wav')
            
            print(f"🎵 Synthesizing: '{text}' with voice: {voice}")
            
            # Use Gradio client (same as working Python client)
            # Replace with your own HuggingFace Space URL
            client = Client("https://your-username-kyutai-tts-service.hf.space")
            result = client.predict(
                text,
                voice,
                {},
                api_name="/synthesize_and_stream"
            )
            
            if result and len(result) >= 2:
                audio_file_path = result[0]  # This is the full path string
                status_message = result[1]
                
                print(f"✅ TTS Success: {status_message}")
                print(f"📁 Original audio file: {audio_file_path}")
                
                if isinstance(audio_file_path, str) and audio_file_path.startswith('/'):
                    # Create a simple filename for serving
                    temp_filename = f"tts_{len(AUDIO_FILES)}.wav"
                    
                    # Store the mapping
                    AUDIO_FILES[temp_filename] = audio_file_path
                    
                    # Create the URL
                    audio_url = f"http://localhost:8081/audio/{temp_filename}"
                    
                    response_data = {
                        'success': True,
                        'audio_url': audio_url,
                        'status': status_message,
                        'debug_path': audio_file_path
                    }
                    
                    print(f"🔊 Audio URL: {audio_url}")
                    print(f"🗂️ File mapping: {temp_filename} -> {audio_file_path}")
                    
                else:
                    raise Exception("Invalid audio file path format")
            else:
                raise Exception("No audio data received from TTS service")
            
            # Send response
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response_data).encode('utf-8'))
            
        except Exception as e:
            print(f"❌ TTS Synthesis error: {e}")
            
            error_response = {
                'success': False,
                'error': str(e)
            }
            
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(error_response).encode('utf-8'))

def main():
    port = 8081
    server_address = ('', port)
    
    print("🚀 Starting Working TTS Proxy Server...")
    print(f"📡 Server running at: http://localhost:{port}")
    print(f"🎵 TTS API: http://localhost:{port}/api/synthesize")
    print("Press Ctrl+C to stop")
    
    httpd = HTTPServer(server_address, WorkingTTSHandler)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
        httpd.server_close()

if __name__ == "__main__":
    main()