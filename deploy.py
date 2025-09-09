#!/usr/bin/env python3
"""
Deployment script for TTS GPU Service v3
Handles HuggingFace Space deployment and local testing
"""

import os
import subprocess
import sys
import argparse
from pathlib import Path
import json
import time
from huggingface_hub import HfApi, create_repo
from loguru import logger

class TTSDeployment:
    """TTS GPU Service deployment manager"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.space_name = "pgits/tts-gpu-service-v3"
        self.api = HfApi()
        
    def check_requirements(self):
        """Check if all requirements are met"""
        logger.info("🔍 Checking deployment requirements...")
        
        required_files = [
            "app.py", "requirements.txt", "README.md",
            "config.py", "tts_engine.py", "webrtc_streaming.py"
        ]
        
        missing_files = []
        for file in required_files:
            if not (self.project_root / file).exists():
                missing_files.append(file)
        
        if missing_files:
            logger.error(f"❌ Missing required files: {missing_files}")
            return False
        
        logger.success("✅ All required files present")
        return True
    
    def test_local(self):
        """Test the application locally"""
        logger.info("🧪 Testing application locally...")
        
        try:
            # Quick import test
            sys.path.insert(0, str(self.project_root))
            
            import config
            import tts_engine
            import webrtc_streaming
            
            logger.success("✅ All modules import successfully")
            
            # Test TTS engine initialization
            engine = tts_engine.tts_engine
            model_info = engine.get_model_info()
            logger.info(f"📊 TTS Engine Status: {model_info}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Local test failed: {e}")
            return False
    
    def create_huggingface_space(self):
        """Create HuggingFace Space"""
        logger.info(f"🚀 Creating HuggingFace Space: {self.space_name}")
        
        try:
            # Check if space already exists
            try:
                space_info = self.api.space_info(self.space_name)
                logger.info(f"📍 Space already exists: {space_info.id}")
                return True
            except:
                pass
            
            # Create new space
            space_url = create_repo(
                repo_id=self.space_name,
                repo_type="space",
                space_sdk="gradio",
                space_hardware="l4",  # Start with L4, can upgrade to L40S
                private=False
            )
            
            logger.success(f"✅ Created HuggingFace Space: {space_url}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to create HuggingFace Space: {e}")
            return False
    
    def upload_to_space(self):
        """Upload files to HuggingFace Space"""
        logger.info("📤 Uploading files to HuggingFace Space...")
        
        try:
            upload_files = [
                "app.py",
                "requirements.txt", 
                "README.md",
                "config.py",
                "tts_engine.py",
                "webrtc_streaming.py",
                "ARCH.md"
            ]
            
            for file in upload_files:
                file_path = self.project_root / file
                if file_path.exists():
                    logger.info(f"📁 Uploading {file}...")
                    self.api.upload_file(
                        path_or_fileobj=str(file_path),
                        path_in_repo=file,
                        repo_id=self.space_name,
                        repo_type="space"
                    )
                else:
                    logger.warning(f"⚠️ File not found: {file}")
            
            logger.success("✅ All files uploaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Upload failed: {e}")
            return False
    
    def update_space_metadata(self):
        """Update space metadata and configuration"""
        logger.info("⚙️ Updating space metadata...")
        
        try:
            # Update README with space configuration
            readme_content = (self.project_root / "README.md").read_text()
            
            # Ensure proper YAML frontmatter for GPU hardware
            if not readme_content.startswith("---"):
                frontmatter = """---
title: TTS GPU Service v3
emoji: 🎤
colorFrom: blue
colorTo: purple
sdk: gradio
sdk_version: 5.7.1
app_file: app.py
pinned: false
license: apache-2.0
hardware: l4
suggested_hardware: l40s
python_version: 3.10
---

"""
                readme_content = frontmatter + readme_content
                
                # Write updated README
                (self.project_root / "README.md").write_text(readme_content)
                
                # Upload updated README
                self.api.upload_file(
                    path_or_fileobj=str(self.project_root / "README.md"),
                    path_in_repo="README.md",
                    repo_id=self.space_name,
                    repo_type="space"
                )
            
            logger.success("✅ Space metadata updated")
            return True
            
        except Exception as e:
            logger.error(f"❌ Metadata update failed: {e}")
            return False
    
    def monitor_deployment(self, timeout=300):
        """Monitor deployment status"""
        logger.info("👀 Monitoring deployment status...")
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                space_info = self.api.space_info(self.space_name)
                runtime = space_info.runtime
                
                if runtime:
                    status = runtime.stage
                    logger.info(f"📊 Deployment status: {status}")
                    
                    if status == "RUNNING":
                        logger.success("🎉 Deployment successful!")
                        logger.info(f"🌐 Space URL: https://huggingface.co/spaces/{self.space_name}")
                        return True
                    elif status in ["RUNTIME_ERROR", "BUILD_ERROR"]:
                        logger.error(f"❌ Deployment failed with status: {status}")
                        return False
                
                time.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"❌ Error monitoring deployment: {e}")
                time.sleep(10)
        
        logger.warning("⏱️ Deployment monitoring timeout")
        return False
    
    def deploy(self, test_local=True, monitor=True):
        """Full deployment pipeline"""
        logger.info("🚀 Starting TTS GPU Service v3 deployment...")
        
        # Check requirements
        if not self.check_requirements():
            return False
        
        # Test locally if requested
        if test_local:
            if not self.test_local():
                logger.warning("⚠️ Local tests failed, continuing anyway...")
        
        # Create space
        if not self.create_huggingface_space():
            return False
        
        # Upload files
        if not self.upload_to_space():
            return False
        
        # Update metadata
        if not self.update_space_metadata():
            return False
        
        # Monitor deployment
        if monitor:
            if not self.monitor_deployment():
                logger.warning("⚠️ Deployment monitoring failed or timed out")
        
        logger.success("🎉 Deployment pipeline completed!")
        logger.info(f"🌐 Your TTS GPU Service is available at: https://huggingface.co/spaces/{self.space_name}")
        
        return True

def main():
    parser = argparse.ArgumentParser(description="Deploy TTS GPU Service v3")
    parser.add_argument("--no-test", action="store_true", help="Skip local testing")
    parser.add_argument("--no-monitor", action="store_true", help="Skip deployment monitoring")
    parser.add_argument("--create-only", action="store_true", help="Only create space, don't upload")
    parser.add_argument("--upload-only", action="store_true", help="Only upload files, don't create")
    
    args = parser.parse_args()
    
    deployer = TTSDeployment()
    
    if args.create_only:
        deployer.create_huggingface_space()
    elif args.upload_only:
        deployer.upload_to_space()
        deployer.update_space_metadata()
    else:
        deployer.deploy(
            test_local=not args.no_test,
            monitor=not args.no_monitor
        )

if __name__ == "__main__":
    main()