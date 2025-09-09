#!/usr/bin/env python3
"""
HuggingFace Spaces Deployment Entry Point
Combines FastAPI streaming server with Gradio interface for Kyutai TTS
"""

import os
import threading
import time
import asyncio
import logging
from typing import Dict, Any, Optional

import gradio as gr
import uvicorn
import torch
import numpy as np

# Import our streaming server
from tts_streaming_server import app as fastapi_app, tts_client

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global configuration
MAX_CONCURRENT_USERS = 4  # T4 optimization

def create_gradio_interface():
    """Create Gradio interface for HuggingFace Spaces"""
    
    def synthesize_and_stream(text, voice, session_state):
        """Synthesize text and return audio"""
        if not text.strip():
            return None, session_state, "Enter text to synthesize"
            
        try:
            import requests
            import numpy as np
            import tempfile
            import wave
            
            # Create session with TTS backend
            session_response = requests.post(
                "http://localhost:8000/api/tts/session", 
                json={"text": "", "voice": voice},
                timeout=10
            )
            
            if session_response.status_code != 200:
                return None, session_state, f"Failed to create TTS session: {session_response.text}"
                
            session_data = session_response.json()
            session_id = session_data["session_id"]
            
            # Synthesize text
            synthesis_response = requests.post(
                "http://localhost:8000/api/tts/synthesize",
                json={"text": text, "session_id": session_id},
                timeout=30
            )
            
            if synthesis_response.status_code != 200:
                return None, session_state, f"Failed to synthesize: {synthesis_response.text}"
            
            # Stream audio from WebSocket in real-time
            import websocket
            import threading
            import time
            
            audio_chunks = []
            sample_rate = 24000
            streaming_complete = threading.Event()
            
            def on_websocket_message(ws, message):
                try:
                    if isinstance(message, bytes):
                        # Binary audio data
                        audio_data = np.frombuffer(message, dtype=np.float32)
                        audio_chunks.append(audio_data)
                    else:
                        # JSON metadata
                        import json
                        data = json.loads(message)
                        if data.get("type") == "end":
                            streaming_complete.set()
                            ws.close()
                        elif data.get("type") == "audio_chunk":
                            sample_rate = data.get("sample_rate", 24000)
                except Exception as e:
                    logger.error(f"WebSocket message error: {e}")
            
            def on_websocket_error(ws, error):
                logger.error(f"WebSocket error: {error}")
                streaming_complete.set()
            
            def on_websocket_close(ws, close_status_code, close_msg):
                streaming_complete.set()
            
            # Connect to WebSocket for audio streaming
            ws_url = f"ws://localhost:8000/ws/audio/{session_id}"
            ws = websocket.WebSocketApp(ws_url,
                                      on_message=on_websocket_message,
                                      on_error=on_websocket_error,
                                      on_close=on_websocket_close)
            
            # Start WebSocket in background thread
            ws_thread = threading.Thread(target=ws.run_forever)
            ws_thread.daemon = True
            ws_thread.start()
            
            # Wait for streaming to complete (max 30 seconds)
            streaming_complete.wait(timeout=30)
            
            if not audio_chunks:
                return None, session_state, "❌ No audio data received from TTS backend"
            
            # Concatenate all audio chunks
            full_audio = np.concatenate(audio_chunks)
            
            # Save streamed audio to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
                with wave.open(temp_file.name, 'w') as wav_file:
                    wav_file.setnchannels(1)
                    wav_file.setsampwidth(2)
                    wav_file.setframerate(sample_rate)
                    wav_file.writeframes((full_audio * 32767).astype(np.int16).tobytes())
                
                temp_filename = temp_file.name
            
            return temp_filename, session_state, f"✅ Synthesized: '{text}' (Real-time TTS audio streaming)"
            
        except requests.exceptions.ConnectionError:
            return None, session_state, "❌ Cannot connect to TTS backend (port 8000). Backend may still be starting."
        except requests.exceptions.Timeout:
            return None, session_state, "❌ TTS request timed out. Model may still be loading."
        except Exception as e:
            return None, session_state, f"❌ Error: {str(e)}"
    
    with gr.Blocks(
        title="Kyutai TTS Service v3",
        theme=gr.themes.Soft(),
        css="""
        .gradio-container {
            max-width: 800px !important;
        }
        """
    ) as interface:
        
        gr.Markdown("""
        # 🎙️ Kyutai TTS Service v3
        
        Real-time Text-to-Speech using Kyutai's Delayed Streams Modeling (DSM).
        Optimized for T4-small GPU with WebSocket streaming capabilities and 15-minute auto-sleep.
        """)
        
        with gr.Row():
            with gr.Column(scale=2):
                text_input = gr.Textbox(
                    label="Text to Synthesize",
                    placeholder="Enter text to convert to speech...",
                    lines=3,
                    max_lines=10
                )
                
                voice_dropdown = gr.Dropdown(
                    label="Voice Selection",
                    choices=[
                        "expresso/ex03-ex01_happy_001_channel1_334s.wav",
                        "expresso/ex03-ex01_sad_001_channel1_334s.wav",
                        "expresso/ex03-ex01_angry_001_channel1_334s.wav",
                    ],
                    value="expresso/ex03-ex01_happy_001_channel1_334s.wav"
                )
                
            with gr.Column(scale=1):
                synthesize_btn = gr.Button("🎵 Synthesize", variant="primary")
                clear_btn = gr.Button("🗑️ Clear", variant="secondary")
        
        # Audio output component
        output_audio = gr.Audio(label="Generated Audio", visible=True)
        
        output_text = gr.Textbox(
            label="Status",
            interactive=False,
            lines=2
        )
        
        # Session state
        session_state = gr.State({})
        
        # API Information
        with gr.Accordion("API Endpoints", open=False):
            gr.Markdown("""
            ### REST API Endpoints:
            - `POST /api/tts/session` - Create TTS session
            - `POST /api/tts/synthesize` - Start synthesis
            - `GET /api/health` - Health check
            
            ### WebSocket Endpoints:
            - `ws://space-url/ws/audio/{session_id}` - Audio streaming
            - `ws://space-url/ws/text/{session_id}` - Text streaming
            
            ### Usage Example:
            ```python
            import requests
            
            # Create session
            response = requests.post("https://your-space-url.hf.space/api/tts/session", 
                json={"voice": "expresso/ex03-ex01_happy_001_channel1_334s.wav"})
            session_id = response.json()["session_id"]
            
            # Synthesize text  
            requests.post("https://your-space-url.hf.space/api/tts/synthesize",
                json={"text": "Hello world!", "session_id": session_id})
            ```
            """)
        
        # Button events
        synthesize_btn.click(
            fn=synthesize_and_stream,
            inputs=[text_input, voice_dropdown, session_state],
            outputs=[output_audio, session_state, output_text]
        )
        
        clear_btn.click(
            fn=lambda: ("", {}, "Ready"),
            outputs=[text_input, session_state, output_text]
        )
    
    return interface

def run_fastapi_server():
    """Run FastAPI server in background thread"""
    uvicorn.run(
        fastapi_app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )

def main():
    """Main entry point for HuggingFace Spaces"""
    
    # Start FastAPI server in background
    fastapi_thread = threading.Thread(target=run_fastapi_server, daemon=True)
    fastapi_thread.start()
    
    # Give FastAPI time to start
    time.sleep(3)
    
    # Create and launch Gradio interface
    interface = create_gradio_interface()
    
    # Launch Gradio on port 7860 (HuggingFace Spaces default)
    interface.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        show_api=True,
        show_error=True
    )

if __name__ == "__main__":
    main()