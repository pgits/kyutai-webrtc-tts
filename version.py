"""
Semantic versioning for Kyutai TTS Service v3
"""

__version__ = "3.0.4"
__version_info__ = (3, 0, 4)

# Version history:
# 3.0.4 - Implement real-time streaming TTS audio via WebSocket (replace placeholder tone)
# 3.0.3 - Implement actual audio generation - connect Gradio to TTS backend with audio output
# 3.0.2 - Fix Gradio State parameter mismatch error - proper input/output mapping  
# 3.0.1 - Fix TTSModel.half() AttributeError by removing unsupported FP16 conversion
# 3.0.0 - T4-small GPU optimization, 15-minute auto-sleep, WebSocket streaming, and Docker containerization
# 1.0.0 - Initial release with T4 GPU optimization, WebSocket streaming, and Docker containerization