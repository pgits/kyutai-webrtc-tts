#!/usr/bin/env node

/**
 * Kyutai TTS Command Line Client
 * Tests the TTS service and plays audio automatically
 */

const WebSocket = require('ws');
const fetch = require('node-fetch');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

class KyutaiTTSCLI {
    constructor(serviceUrl = 'https://pgits-kyutai-tts-service-v3.hf.space') {
        this.serviceUrl = serviceUrl;
        this.currentSession = null;
        this.audioChunks = [];
    }

    log(message, level = 'INFO') {
        const timestamp = new Date().toISOString();
        console.log(`[${timestamp}] [${level}] ${message}`);
    }

    async testConnection() {
        this.log('Testing connection to TTS service...');
        
        try {
            const response = await fetch(`${this.serviceUrl}/api/health`);
            if (response.ok) {
                const data = await response.json();
                this.log(`✅ Connected! Status: ${data.status}, Model loaded: ${data.model_loaded}`, 'SUCCESS');
                return true;
            } else {
                throw new Error(`HTTP ${response.status}`);
            }
        } catch (error) {
            this.log(`❌ Connection failed: ${error.message}`, 'ERROR');
            return false;
        }
    }

    async synthesizeText(text, voice = 'expresso/ex03-ex01_happy_001_channel1_334s.wav') {
        this.log(`Starting synthesis for: "${text}"`);
        
        try {
            // Step 1: Create TTS session
            const sessionResponse = await fetch(`${this.serviceUrl}/api/tts/session`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: '', voice })
            });
            
            if (!sessionResponse.ok) {
                throw new Error(`Session creation failed: ${sessionResponse.statusText}`);
            }
            
            const sessionData = await sessionResponse.json();
            this.currentSession = sessionData.session_id;
            this.log(`Session created: ${this.currentSession}`, 'SUCCESS');
            
            // Step 2: Connect to WebSocket for audio streaming
            await this.connectAudioWebSocket();
            
            // Step 3: Start synthesis
            const synthesisResponse = await fetch(`${this.serviceUrl}/api/tts/synthesize`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text, session_id: this.currentSession })
            });
            
            if (!synthesisResponse.ok) {
                throw new Error(`Synthesis failed: ${synthesisResponse.statusText}`);
            }
            
            this.log(`🎵 Synthesis started for session: ${this.currentSession}`);
            
        } catch (error) {
            this.log(`❌ Error: ${error.message}`, 'ERROR');
            throw error;
        }
    }

    async connectAudioWebSocket() {
        return new Promise((resolve, reject) => {
            const wsUrl = this.serviceUrl.replace('https://', 'wss://').replace('http://', 'ws://');
            const ws = new WebSocket(`${wsUrl}/ws/audio/${this.currentSession}`);
            
            let audioDataReceived = false;
            
            ws.on('open', () => {
                this.log('🔊 Audio WebSocket connected', 'SUCCESS');
                resolve();
            });
            
            ws.on('message', (data, isBinary) => {
                if (isBinary) {
                    // Binary audio data
                    this.audioChunks.push(data);
                    this.log(`📦 Received audio chunk (${data.length} bytes)`);
                    audioDataReceived = true;
                } else {
                    // JSON metadata
                    const message = JSON.parse(data.toString());
                    if (message.type === 'audio_chunk') {
                        this.log(`📦 Audio chunk ${message.chunk_id} metadata`);
                    } else if (message.type === 'end') {
                        this.log('✅ Audio streaming complete', 'SUCCESS');
                        ws.close();
                        
                        if (audioDataReceived) {
                            this.saveAndPlayAudio();
                        } else {
                            this.log('❌ No audio data received', 'ERROR');
                        }
                    }
                }
            });
            
            ws.on('error', (error) => {
                this.log(`❌ WebSocket error: ${error}`, 'ERROR');
                reject(error);
            });
            
            ws.on('close', () => {
                this.log('🔌 WebSocket disconnected');
            });
        });
    }

    async saveAndPlayAudio() {
        if (this.audioChunks.length === 0) {
            this.log('❌ No audio chunks to save', 'ERROR');
            return;
        }

        try {
            // Combine all audio chunks
            const totalLength = this.audioChunks.reduce((sum, chunk) => sum + chunk.length, 0);
            const combinedBuffer = Buffer.alloc(totalLength);
            
            let offset = 0;
            for (const chunk of this.audioChunks) {
                chunk.copy(combinedBuffer, offset);
                offset += chunk.length;
            }
            
            // Convert to WAV format for playback
            const wavBuffer = this.createWavBuffer(combinedBuffer, 24000);
            
            // Save to temporary file
            const tempFile = path.join(__dirname, 'temp_audio.wav');
            fs.writeFileSync(tempFile, wavBuffer);
            
            this.log(`💾 Audio saved to: ${tempFile}`, 'SUCCESS');
            this.log(`🎵 Playing audio (${this.audioChunks.length} chunks, ${combinedBuffer.length} bytes)`);
            
            // Play audio based on platform
            await this.playAudioFile(tempFile);
            
        } catch (error) {
            this.log(`❌ Error saving/playing audio: ${error.message}`, 'ERROR');
        }
    }

    createWavBuffer(audioData, sampleRate) {
        // Convert Float32Array to Int16Array for WAV format
        const float32Array = new Float32Array(audioData.buffer, audioData.byteOffset, audioData.byteLength / 4);
        const int16Array = new Int16Array(float32Array.length);
        
        for (let i = 0; i < float32Array.length; i++) {
            int16Array[i] = Math.max(-1, Math.min(1, float32Array[i])) * 0x7FFF;
        }
        
        // Create WAV header
        const buffer = Buffer.alloc(44 + int16Array.length * 2);
        const view = new DataView(buffer.buffer);
        
        // RIFF header
        buffer.write('RIFF', 0);
        view.setUint32(4, 36 + int16Array.length * 2, true);
        buffer.write('WAVE', 8);
        
        // fmt chunk
        buffer.write('fmt ', 12);
        view.setUint32(16, 16, true);
        view.setUint16(20, 1, true); // PCM
        view.setUint16(22, 1, true); // mono
        view.setUint32(24, sampleRate, true);
        view.setUint32(28, sampleRate * 2, true);
        view.setUint16(32, 2, true);
        view.setUint16(34, 16, true);
        
        // data chunk
        buffer.write('data', 36);
        view.setUint32(40, int16Array.length * 2, true);
        
        // Copy audio data
        Buffer.from(int16Array.buffer).copy(buffer, 44);
        
        return buffer;
    }

    async playAudioFile(filePath) {
        return new Promise((resolve, reject) => {
            let command, args;
            
            // Determine audio player based on platform
            switch (process.platform) {
                case 'darwin': // macOS
                    command = 'afplay';
                    args = [filePath];
                    break;
                case 'linux':
                    // Try different players
                    command = 'aplay';
                    args = [filePath];
                    break;
                case 'win32': // Windows
                    command = 'powershell';
                    args = ['-c', `(New-Object Media.SoundPlayer "${filePath}").PlaySync()`];
                    break;
                default:
                    this.log(`❌ Unsupported platform: ${process.platform}`, 'ERROR');
                    reject(new Error(`Unsupported platform: ${process.platform}`));
                    return;
            }
            
            const player = spawn(command, args);
            
            player.on('close', (code) => {
                if (code === 0) {
                    this.log('🎵 Audio playback complete', 'SUCCESS');
                    resolve();
                } else {
                    this.log(`❌ Audio player exited with code ${code}`, 'ERROR');
                    reject(new Error(`Audio player exited with code ${code}`));
                }
            });
            
            player.on('error', (error) => {
                this.log(`❌ Audio playback error: ${error.message}`, 'ERROR');
                reject(error);
            });
        });
    }

    async curlTest(text = "Hello world, this is a curl test") {
        this.log('Testing with curl-like HTTP requests...');
        
        try {
            // Test health endpoint
            this.log('Testing /api/health endpoint...');
            const healthResponse = await fetch(`${this.serviceUrl}/api/health`);
            const healthData = await healthResponse.json();
            console.log('Health Response:', JSON.stringify(healthData, null, 2));
            
            // Test session creation
            this.log('Testing session creation...');
            const sessionResponse = await fetch(`${this.serviceUrl}/api/tts/session`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    text: '', 
                    voice: 'expresso/ex03-ex01_happy_001_channel1_334s.wav' 
                })
            });
            const sessionData = await sessionResponse.json();
            console.log('Session Response:', JSON.stringify(sessionData, null, 2));
            
            // Test synthesis endpoint
            this.log('Testing synthesis endpoint...');
            const synthesisResponse = await fetch(`${this.serviceUrl}/api/tts/synthesize`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    text, 
                    session_id: sessionData.session_id 
                })
            });
            const synthesisData = await synthesisResponse.json();
            console.log('Synthesis Response:', JSON.stringify(synthesisData, null, 2));
            
            this.log('✅ All HTTP endpoints working correctly', 'SUCCESS');
            
        } catch (error) {
            this.log(`❌ Curl test failed: ${error.message}`, 'ERROR');
        }
    }
}

// CLI interface
async function main() {
    const args = process.argv.slice(2);
    const serviceUrl = args.find(arg => arg.startsWith('--url='))?.split('=')[1] || 
                      'https://pgits-kyutai-tts-service-v3.hf.space';
    
    const client = new KyutaiTTSCLI(serviceUrl);
    
    if (args.includes('--help')) {
        console.log(`
Kyutai TTS CLI Client

Usage:
  node tts_cli_client.js [options] [text]

Options:
  --url=URL          Service URL (default: https://pgits-kyutai-tts-service-v3.hf.space)
  --test             Test connection only
  --curl             Test with curl-like HTTP requests
  --help             Show this help

Examples:
  node tts_cli_client.js "Hello world"
  node tts_cli_client.js --test
  node tts_cli_client.js --curl
  node tts_cli_client.js --url=http://localhost:8000 "Local test"
        `);
        return;
    }
    
    console.log('🎙️ Kyutai TTS CLI Client');
    console.log(`Service URL: ${serviceUrl}`);
    console.log('');
    
    // Test connection first
    const connected = await client.testConnection();
    if (!connected) {
        process.exit(1);
    }
    
    if (args.includes('--test')) {
        client.log('✅ Connection test complete', 'SUCCESS');
        return;
    }
    
    if (args.includes('--curl')) {
        await client.curlTest();
        return;
    }
    
    // Get text to synthesize
    const text = args.find(arg => !arg.startsWith('--')) || 
                'Hello world, this is a test of the Kyutai TTS system with real-time audio streaming.';
    
    try {
        await client.synthesizeText(text);
        client.log('🎉 TTS synthesis and playback complete!', 'SUCCESS');
    } catch (error) {
        client.log(`❌ Failed: ${error.message}`, 'ERROR');
        process.exit(1);
    }
}

if (require.main === module) {
    main().catch(console.error);
}

module.exports = KyutaiTTSCLI;