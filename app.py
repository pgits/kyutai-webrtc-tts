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
    
    async def synthesize_and_stream(text, voice, session_state):
        """Synthesize text and return audio"""
        if not text.strip():
            return None, session_state, "Enter text to synthesize"
            
        try:
            # Initialize model if needed
            await tts_client.initialize_model()
            
            # Create session if needed
            if not session_state.get('session_id'):
                session_id = tts_client.create_session(voice)
                session_state['session_id'] = session_id
            
            # Generate audio (simplified for Gradio)
            session_id = session_state['session_id']
            await tts_client.stream_text_to_audio(session_id, text)
            
            # For now, return a placeholder - in production this would stream
            return "Audio generated successfully!", session_state, "Processing completed"
            
        except Exception as e:
            return f"Error: {str(e)}", session_state, f"Error: {str(e)}"
    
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
            outputs=[output_text, session_state, output_text]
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