#!/bin/bash
# Deployment script for Kyutai TTS Streaming Server

set -e

echo "🚀 Kyutai TTS Service v3 Deployment Script"
echo "============================================="

# Get current version
VERSION=$(python -c "from version import __version__; print(__version__)")
echo "📦 Version: $VERSION"

# Build Docker image
echo "🐳 Building Docker image..."
docker build -t kyutai-tts-service-v3:$VERSION .
docker tag kyutai-tts-service-v3:$VERSION kyutai-tts-service-v3:latest

# Test the build
echo "🧪 Testing Docker build..."
docker run --rm kyutai-tts-service-v3:$VERSION python --version

echo "✅ Build completed successfully!"
echo "📋 Next steps:"
echo "  1. Push to HuggingFace Space: Copy files to your HF Space repo"
echo "  2. Local testing: docker-compose up"
echo "  3. Production deployment: docker-compose --profile production up -d"

# Optional: Commit and tag if in git repo
if [ -d ".git" ]; then
    echo "🔖 Git operations:"
    echo "  Current commit: $(git rev-parse --short HEAD)"
    echo "  To tag this version: git tag v$VERSION && git push origin v$VERSION"
fi

echo "🎉 Deployment ready for version $VERSION"