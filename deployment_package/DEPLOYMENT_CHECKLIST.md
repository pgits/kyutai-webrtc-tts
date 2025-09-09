# 🚀 Deployment Checklist for kyutai-tts-service-v3

## ✅ Pre-Deployment Verification

### Files to Upload (in order):
1. **README.md** - Contains HF Space configuration metadata
2. **requirements.txt** - Python dependencies 
3. **app.py** - Main Gradio application
4. **tts_streaming_server.py** - FastAPI backend server
5. **tts_pytorch_streaming.py** - Original Kyutai streaming implementation
6. **version.py** - Version information

### Key Configuration Settings:
- **Hardware**: t4-small ✅
- **Sleep Time**: 900 seconds (15 minutes) ✅
- **SDK**: Gradio ✅
- **Version**: 3.0.0 ✅

## 📋 Upload Steps:

1. **Create Space** at https://huggingface.co/new-space
2. **Upload README.md first** - This sets the Space configuration
3. **Upload requirements.txt** - Dependencies will start installing
4. **Upload remaining Python files**
5. **Wait for build to complete** (may take 5-10 minutes)
6. **Test the Space** once it's running

## 🧪 Post-Deployment Testing:

### Test Gradio Interface:
- [ ] Space loads without errors
- [ ] Text input accepts text
- [ ] Voice selection dropdown works
- [ ] "Synthesize" button functions
- [ ] Status messages appear

### Test API Endpoints:
- [ ] `/api/health` returns healthy status
- [ ] Can create TTS session via API
- [ ] WebSocket connections work

### Test Auto-Sleep:
- [ ] Space goes to sleep after 15 minutes of inactivity
- [ ] Space wakes up when accessed

## 🚨 Troubleshooting:

**If build fails:**
1. Check logs in Space settings
2. Verify all dependencies in requirements.txt
3. Ensure Python syntax is correct

**If memory issues:**
- T4-small has 16GB VRAM, should be sufficient
- Model loading may take 2-3 minutes on first run

**If WebSocket issues:**
- Only port 7860 exposed externally
- Internal FastAPI runs on port 8000

## 🎯 Expected Performance:
- **Cold start**: 2-3 minutes (model loading)
- **Warm start**: 10-20 seconds  
- **TTS latency**: 350-500ms
- **Concurrent users**: 4-6 max
- **Auto-sleep**: After 15 minutes inactivity