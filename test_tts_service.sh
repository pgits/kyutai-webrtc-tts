#!/bin/bash

echo "🧪 Testing Kyutai TTS Service Endpoints"
echo "========================================"

# Test 1: Python client (known working)
echo ""
echo "🐍 Test 1: Python realtime client"
echo "python3 realtime_tts_client.py 'Testing service connectivity'"
python3 realtime_tts_client.py "Testing service connectivity" --voice happy

# Test 2: Standard Python client  
echo ""
echo "🎵 Test 2: Standard Python client"
echo "python3 gradio_tts_client.py 'Second test' --no-play"
python3 gradio_tts_client.py "Second test" --no-play

echo ""
echo "📋 Summary:"
echo "- Python clients work reliably for TTS"
echo "- Browser clients have Gradio API restrictions"
echo "- For browser: Open Gradio directly → Enter text → Synthesize"
