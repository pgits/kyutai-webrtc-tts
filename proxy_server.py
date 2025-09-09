#!/usr/bin/env python3
"""
Local proxy server to handle CORS and API calls to Kyutai TTS service
Run this to enable the browser client to work properly
"""

import sys
import os
import json
import asyncio
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import urllib.request
import urllib.error

try:
    from gradio_client import Client
    import requests
except ImportError:
    print("Installing required dependencies...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "gradio-client", "requests"])
    from gradio_client import Client
    import requests

class TTSProxyHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(Path(__file__).parent), **kwargs)
        
    def end_headers(self):
        # Add CORS headers (avoid duplicates)
        if not hasattr(self, '_cors_headers_sent'):
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self._cors_headers_sent = True
        super().end_headers()
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()
    
    def do_GET(self):
        if self.path.startswith('/audio/'):
            self.handle_audio_request()
        else:
            super().do_GET()
    
    def do_POST(self):
        if self.path == '/api/synthesize':
            self.handle_tts_request()
        else:
            super().do_POST()
    
    def handle_audio_request(self):
        try:
            filename = self.path.split('/')[-1]
            print(f"🔍 Audio request for: {filename}")
            
            # Check if we have the file mapping
            if hasattr(self.__class__, 'audio_files') and filename in self.__class__.audio_files:
                audio_path = self.__class__.audio_files[filename]
                print(f"🔍 Found file mapping: {audio_path}")
            else:
                # Fallback: look in temp directories
                audio_path = f"/tmp/{filename}"
                print(f"🔍 Using fallback path: {audio_path}")
            
            if os.path.exists(audio_path):
                print(f"✅ Serving audio file: {audio_path}")
                self.send_response(200)
                self.send_header('Content-Type', 'audio/wav')
                self.send_header('Cache-Control', 'no-cache')
                self.end_headers()
                
                with open(audio_path, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                print(f"❌ Audio file not found: {audio_path}")
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b'Audio file not found')
                
        except Exception as e:
            print(f"❌ Audio serve error: {e}")
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Error: {e}".encode())
    
    def handle_tts_request(self):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            request_data = json.loads(post_data.decode('utf-8'))
            
            text = request_data.get('text', '')
            voice = request_data.get('voice', 'expresso/ex03-ex01_happy_001_channel1_334s.wav')
            
            print(f"🎵 Synthesizing: '{text}' with voice: {voice}")
            
            # Use Gradio client to call the service
            client = Client("https://pgits-kyutai-tts-service-v3.hf.space")
            result = client.predict(
                text,
                voice,
                {},
                api_name="/synthesize_and_stream"
            )
            
            if result and len(result) >= 2:
                audio_file = result[0]
                status_message = result[1]
                
                # Extract audio URL
                print(f"🔍 Debug - Audio file type: {type(audio_file)}")
                print(f"🔍 Debug - Audio file content: {audio_file}")
                
                audio_url = None
                if hasattr(audio_file, 'url'):
                    # Use the proper .url attribute from Gradio file object
                    audio_url = f"https://pgits-kyutai-tts-service-v3.hf.space{audio_file.url}"
                    print(f"🔍 Debug - Using .url: {audio_url}")
                elif hasattr(audio_file, 'name'):
                    # Use the full Gradio file path format
                    audio_url = f"https://pgits-kyutai-tts-service-v3.hf.space/file={audio_file.name}"
                    print(f"🔍 Debug - Using .name: {audio_url}")
                elif isinstance(audio_file, dict) and 'url' in audio_file:
                    audio_url = f"https://pgits-kyutai-tts-service-v3.hf.space{audio_file['url']}"
                    print(f"🔍 Debug - Using dict[url]: {audio_url}")
                elif isinstance(audio_file, str):
                    # Use the full Gradio file path format (not just filename)
                    audio_url = f"https://pgits-kyutai-tts-service-v3.hf.space/file={audio_file}"
                    print(f"🔍 Debug - Using string: {audio_url}")
                
                # Instead of returning a URL, download the file and serve it locally
                if isinstance(audio_file, str):
                    # Download the audio file from Gradio and save locally
                    import tempfile
                    import shutil
                    
                    try:
                        # Create a local temp file
                        local_temp = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
                        local_filename = local_temp.name.split('/')[-1]
                        
                        # Copy the Gradio temp file to our local temp
                        if audio_file.startswith('/'):
                            # It's a local file path, copy it
                            shutil.copy2(audio_file, local_temp.name)
                            local_temp.close()
                            
                            # Store the file mapping for serving
                            if not hasattr(self, 'audio_files'):
                                self.__class__.audio_files = {}
                            self.__class__.audio_files[local_filename] = local_temp.name
                            
                            # Serve from our local proxy
                            local_audio_url = f"http://localhost:8081/audio/{local_filename}"
                            
                            response_data = {
                                'success': True,
                                'audio_url': local_audio_url,
                                'status': status_message,
                                'local_file': local_temp.name
                            }
                        else:
                            # Fallback to original approach
                            response_data = {
                                'success': True,
                                'audio_url': audio_url,
                                'status': status_message,
                                'audio_data': str(audio_file)
                            }
                    except Exception as copy_error:
                        print(f"❌ File copy error: {copy_error}")
                        response_data = {
                            'success': True,
                            'audio_url': audio_url,
                            'status': status_message,
                            'audio_data': str(audio_file)
                        }
                else:
                    response_data = {
                        'success': True,
                        'audio_url': audio_url,
                        'status': status_message,
                        'audio_data': str(audio_file)
                    }
                
                print(f"✅ Success: {status_message}")
                print(f"🔊 Audio URL: {audio_url}")
                
            else:
                response_data = {
                    'success': False,
                    'error': 'No audio data received from server'
                }
                
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response_data).encode('utf-8'))
            
        except Exception as e:
            print(f"❌ TTS Error: {e}")
            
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
    
    print("🚀 Starting TTS Proxy Server...")
    print(f"📡 Server running at: http://localhost:{port}")
    print(f"🎵 TTS API available at: http://localhost:{port}/api/synthesize")
    print("📁 Serving files from current directory")
    print("Press Ctrl+C to stop")
    
    httpd = HTTPServer(server_address, TTSProxyHandler)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
        httpd.server_close()

if __name__ == "__main__":
    main()