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

class VoiceConfigManager:
    """Enhanced voice configuration management"""
    
    def __init__(self):
        self.voices = VOICE_PROFILES
        self.current_config = {
            "voice_id": "kyutai_en_neutral",
            "speed": 1.0,
            "pitch": 0.0,
            "emotion": "neutral",
            "language": "en"
        }
    
    def get_voice_list(self) -> List[str]:
        return [f"{profile.name} ({voice_id})" for voice_id, profile in self.voices.items()]
    
    def get_voice_config(self, voice_display_name: str) -> Dict[str, Any]:
        voice_id = voice_display_name.split("(")[-1].rstrip(")")
        if voice_id in self.voices:
            profile = self.voices[voice_id]
            return {
                "voice_id": voice_id,
                "name": profile.name,
                "language": profile.language,
                "emotions": profile.emotions,
                "speed_range": profile.speed_range,
                "pitch_range": profile.pitch_range
            }
        return self.get_voice_config(list(self.voices.keys())[0])
    
    def update_config(self, voice_id: str, **params):
        """Update voice configuration"""
        self.current_config.update({
            "voice_id": voice_id,
            **params
        })

# Global voice configuration manager
voice_config_manager = VoiceConfigManager()

class EnhancedStreamingInterface:
    """Enhanced streaming TTS interface with WebRTC support"""
    
    def __init__(self):
        self.current_voice = "English Neutral (kyutai_en_neutral)"
        self.voice_params = {"speed": 1.0, "pitch": 0.0, "emotion": "neutral"}
        self.is_streaming = False
    
    def update_voice_config(self, voice_selection: str, speed: float, pitch: float, emotion: str):
        """Update voice configuration"""
        self.current_voice = voice_selection
        self.voice_params = {
            "speed": speed,
            "pitch": pitch, 
            "emotion": emotion
        }
        
        # Get voice ID from selection
        voice_id = voice_selection.split("(")[-1].rstrip(")")
        voice_config_manager.update_config(voice_id, **self.voice_params)
        
        logger.info(f"Voice config updated: {voice_selection} with params {self.voice_params}")
        return f"✅ Voice updated: {voice_selection}"
    
    def process_streaming_text(self, text_input: str) -> tuple:
        """Process streaming text input and generate audio"""
        if not text_input or not text_input.strip():
            return None, "Ready for text input..."
        
        try:
            # Create voice configuration
            voice_config = voice_config_manager.current_config.copy()
            voice_config.update(self.voice_params)
            
            # Use streaming interface for WebRTC processing
            audio_output, status = streaming_interface.handle_text_stream(text_input, voice_config)
            
            if audio_output:
                return audio_output, status
            else:
                return None, status or "Processing..."
                
        except Exception as e:
            error_msg = f"Processing error: {str(e)}"
            logger.error(error_msg)
            return None, error_msg
    
    def get_performance_stats(self) -> str:
        """Get performance statistics"""
        stats = streaming_interface.get_session_stats()
        model_info = tts_engine.get_model_info()
        
        return (
            f"🎯 **Performance Metrics**\n"
            f"• Active Sessions: {stats['active_sessions']}\n"
            f"• Engine Status: {'🟢 Ready' if model_info['model_loaded'] else '🟡 Mock Mode'}\n"
            f"• Device: {model_info['device'].upper()}\n"
            f"• Max Users: {MAX_CONCURRENT_USERS}\n"
            f"• Target Latency: 350ms"
        )

# Create enhanced interface instance
enhanced_interface = EnhancedStreamingInterface()

def create_demo_interface():
    """Create enhanced Gradio interface for streaming TTS with WebRTC"""
    
    custom_css = """
    .main-container { max-width: 1400px; margin: auto; padding: 20px; }
    .voice-controls { 
        background: linear-gradient(135deg, #f8f9fa 0%, #e3f2fd 100%); 
        padding: 25px; border-radius: 15px; border: 2px solid #e0e0e0;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .streaming-section { 
        background: linear-gradient(135deg, #e8f5e8 0%, #f0f8ff 100%); 
        padding: 25px; border-radius: 15px; border: 2px solid #4caf50;
        box-shadow: 0 4px 6px rgba(76,175,80,0.2);
    }
    .webrtc-section {
        background: linear-gradient(135deg, #fff3e0 0%, #ffebee 100%);
        padding: 25px; border-radius: 15px; border: 2px solid #ff6b35;
        box-shadow: 0 4px 6px rgba(255,107,53,0.2);
    }
    .performance-section {
        background: linear-gradient(135deg, #f3e5f5 0%, #e1f5fe 100%);
        padding: 20px; border-radius: 15px; border: 1px solid #9c27b0;
    }
    .status-indicator { 
        font-family: 'Courier New', monospace; 
        background: #1a1a1a; color: #00ff00; 
        padding: 10px; border-radius: 8px; 
    }
    """
    
    with gr.Blocks(
        title="🎤 TTS GPU Service v3 - Kyutai Streaming",
        theme=gr.themes.Soft(),
        css=custom_css
    ) as demo:
        
        gr.Markdown("""
        # 🎤 TTS GPU Service v3 - Kyutai Streaming
        
        ## Real-time streaming Text-to-Speech powered by Kyutai's Moshi libraries
        
        **🚀 Features**: Ultra-low latency (200-350ms) • Multiple voices • Real-time parameter control • WebRTC streaming • GPU acceleration
        
        ---
        """)
        
        with gr.Row():
            # Voice Configuration Panel
            with gr.Column(scale=1, elem_classes="voice-controls"):
                gr.Markdown("### 🎛️ Voice Configuration")
                
                voice_selector = gr.Dropdown(
                    choices=voice_config_manager.get_voice_list(),
                    value="English Neutral (kyutai_en_neutral)",
                    label="🎭 Voice Model",
                    info="Select voice model and language"
                )
                
                with gr.Group():
                    speed_slider = gr.Slider(
                        minimum=0.5, maximum=2.0, value=1.0, step=0.1,
                        label="⚡ Speed", info="Speech rate (0.5x - 2.0x)"
                    )
                    
                    pitch_slider = gr.Slider(
                        minimum=-1.0, maximum=1.0, value=0.0, step=0.1,
                        label="🎵 Pitch", info="Voice pitch adjustment"
                    )
                
                emotion_selector = gr.Dropdown(
                    choices=["neutral", "happy", "calm", "energetic", "professional"],
                    value="neutral",
                    label="😊 Emotion",
                    info="Voice emotional tone"
                )
                
                config_status = gr.Textbox(
                    label="📋 Configuration Status",
                    value="Ready",
                    interactive=False,
                    elem_classes="status-indicator"
                )
                
                # Voice preview button
                preview_btn = gr.Button("🔊 Preview Voice", variant="secondary")
                preview_audio = gr.Audio(
                    label="Voice Preview",
                    visible=False
                )
            
            # Main Streaming Panel
            with gr.Column(scale=2, elem_classes="streaming-section"):
                gr.Markdown("### 🎵 Real-time TTS Streaming")
                
                with gr.Tabs():
                    # Standard TTS Tab
                    with gr.TabItem("📝 Text Input"):
                        text_input = gr.Textbox(
                            label="Text Input",
                            placeholder="Type your text here for real-time TTS conversion...\n\nTry: 'Hello world! This is Kyutai's streaming TTS service with ultra-low latency.'",
                            lines=6,
                            max_lines=15,
                            show_copy_button=True
                        )
                        
                        with gr.Row():
                            generate_btn = gr.Button("🎤 Generate Speech", variant="primary", size="lg")
                            stream_btn = gr.Button("🔄 Stream Mode", variant="secondary")
                            clear_btn = gr.Button("🗑️ Clear", variant="stop")
                        
                        audio_output = gr.Audio(
                            label="🔊 Generated Speech",
                            type="numpy",
                            format="wav",
                            show_download_button=True,
                            show_share_button=True
                        )
                        
                        processing_status = gr.Textbox(
                            label="📊 Processing Status", 
                            value="Ready for text input...",
                            interactive=False,
                            elem_classes="status-indicator",
                            lines=2
                        )
                    
                    # WebRTC Streaming Tab (if available)
                    with gr.TabItem("🌐 WebRTC Stream"):
                        gr.Markdown("""
                        **🚀 Ultra-Low Latency WebRTC Streaming**
                        
                        Real-time audio streaming with sub-350ms latency using WebRTC protocol.
                        """)
                        
                        # Try to create WebRTC component
                        webrtc_component = streaming_interface.create_webrtc_component()
                        if webrtc_component:
                            webrtc_output = webrtc_component
                        else:
                            gr.Markdown("⚠️ WebRTC component not available. Using fallback audio streaming.")
                            webrtc_output = gr.Audio(label="Fallback Audio Stream")
                        
                        webrtc_status = gr.Textbox(
                            label="🌐 WebRTC Status",
                            value="WebRTC: Initializing...",
                            interactive=False,
                            elem_classes="status-indicator"
                        )
        
        # Performance and Statistics Section
        with gr.Row(elem_classes="performance-section"):
            with gr.Column():
                performance_display = gr.Markdown(
                    enhanced_interface.get_performance_stats(),
                    label="📊 Live Performance Metrics"
                )
                
                with gr.Row():
                    refresh_stats_btn = gr.Button("🔄 Refresh Stats", size="sm")
                    stop_session_btn = gr.Button("⏹️ Stop Session", variant="stop", size="sm")
        
        gr.Markdown("""
        ---
        ### 🏗️ Architecture Information
        
        **🔧 Technology Stack**: Kyutai Moshi TTS • WebRTC Streaming • GPU Acceleration • Gradio Interface  
        **🚀 Performance**: ~350ms end-to-end latency • 24kHz audio quality • {max_users} concurrent users  
        **🌍 Languages**: English (en) • French (fr) • **Models**: kyutai/tts-1.6b-en_fr  
        **💾 Hardware**: {device} optimized • L4/L40S recommended • WebSocket + WebRTC hybrid architecture
        
        Built with ❤️ using [Kyutai's Moshi Libraries](https://github.com/kyutai-labs/moshi)
        """.format(max_users=MAX_CONCURRENT_USERS, device=DEVICE.upper()))
        
        # === EVENT HANDLERS ===
        def update_config(voice, speed, pitch, emotion):
            """Update voice configuration"""
            return enhanced_interface.update_voice_config(voice, speed, pitch, emotion)
        
        def generate_speech(text):
            """Generate speech from text"""
            return enhanced_interface.process_streaming_text(text)
        
        def clear_inputs():
            """Clear all inputs"""
            return "", None, "Inputs cleared - Ready for new text"
        
        def preview_voice(voice, speed, pitch, emotion):
            """Generate voice preview"""
            preview_text = "Hello! This is a preview of the selected voice with current settings."
            # Update config first
            update_config(voice, speed, pitch, emotion)
            # Generate preview
            audio, status = enhanced_interface.process_streaming_text(preview_text)
            return audio, True  # Show preview audio component
        
        def refresh_performance():
            """Refresh performance statistics"""
            return enhanced_interface.get_performance_stats()
        
        def stop_current_session():
            """Stop current streaming session"""
            result = streaming_interface.stop_streaming()
            return result[1] if result else "No active session to stop"
        
        # === WIRE UP THE INTERFACE ===
        
        # Voice configuration updates
        for component in [voice_selector, speed_slider, pitch_slider, emotion_selector]:
            component.change(
                fn=update_config,
                inputs=[voice_selector, speed_slider, pitch_slider, emotion_selector],
                outputs=[config_status],
                show_progress=False
            )
        
        # Main TTS generation
        generate_btn.click(
            fn=generate_speech,
            inputs=[text_input],
            outputs=[audio_output, processing_status]
        )
        
        # Streaming mode (real-time text processing)
        stream_btn.click(
            fn=lambda: "🔄 Streaming mode activated - type to hear real-time TTS",
            outputs=[processing_status]
        )
        
        # Clear functionality
        clear_btn.click(
            fn=clear_inputs,
            inputs=[],
            outputs=[text_input, audio_output, processing_status]
        )
        
        # Voice preview
        preview_btn.click(
            fn=preview_voice,
            inputs=[voice_selector, speed_slider, pitch_slider, emotion_selector],
            outputs=[preview_audio, preview_audio.visible]
        )
        
        # Performance monitoring
        refresh_stats_btn.click(
            fn=refresh_performance,
            outputs=[performance_display]
        )
        
        stop_session_btn.click(
            fn=stop_current_session,
            outputs=[processing_status]
        )
        
        # Real-time text processing (when streaming mode is active)
        text_input.change(
            fn=generate_speech,
            inputs=[text_input],
            outputs=[audio_output, processing_status],
            show_progress=False,
            trigger_mode="on_blur"  # Only trigger when user stops typing
        )
    
    return demo

# === MAIN APPLICATION LAUNCH ===
if __name__ == "__main__":
    logger.info("🚀 Starting TTS GPU Service v3...")
    logger.info(f"📱 Device: {DEVICE}")
    logger.info(f"👥 Max concurrent users: {MAX_CONCURRENT_USERS}")  
    logger.info(f"🧠 TTS Engine ready: {tts_engine.is_model_ready()}")
    logger.info(f"🏠 Space hardware: {os.environ.get('SPACE_HARDWARE', 'Unknown')}")
    
    # Initialize services
    logger.info("🔧 Initializing services...")
    model_info = tts_engine.get_model_info()
    logger.info(f"📊 Model info: {model_info}")
    
    # Create demo interface
    demo = create_demo_interface()
    
    # Configure for HuggingFace Spaces deployment
    launch_config = ServiceConfig.GRADIO_CONFIG.copy()
    
    logger.info(f"🌐 Launching on {launch_config['server_name']}:{launch_config['server_port']}")
    
    demo.launch(
        server_name=launch_config["server_name"],
        server_port=launch_config["server_port"],
        share=launch_config["share"],
        debug=launch_config["debug"],
        show_error=launch_config["show_error"],
        quiet=False,
        show_api=True,  # Enable API documentation
        allowed_paths=["./models"],  # Allow access to model files
        favicon_path=None,  # Could add a custom favicon
        auth=None,  # No authentication for public demo
        max_threads=MAX_CONCURRENT_USERS,
        show_tips=True,
        height=800,
        prevent_thread_lock=False
    )