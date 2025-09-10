#!/usr/bin/env python3
"""
Startup script for the AI Talking Video Generator
"""
import os
import sys
import subprocess
import logging
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def check_dependencies():
    """Check if required system dependencies are installed"""
    required_commands = ['ffmpeg']
    missing = []
    
    for cmd in required_commands:
        try:
            subprocess.run([cmd, '-version'], 
                         stdout=subprocess.PIPE, 
                         stderr=subprocess.PIPE, 
                         check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            missing.append(cmd)
    
    if missing:
        print(f"❌ Missing required system dependencies: {', '.join(missing)}")
        print("\nTo install on Ubuntu/Debian:")
        print("sudo apt update && sudo apt install -y ffmpeg")
        print("\nTo install on macOS:")
        print("brew install ffmpeg")
        print("\nTo install on Windows:")
        print("Download from https://ffmpeg.org/download.html")
        return False
    
    print("✅ All system dependencies are installed")
    return True

def check_python_dependencies():
    """Check if Python dependencies are installed"""
    try:
        import fastapi
        import uvicorn
        import moviepy
        import cv2
        import numpy
        print("✅ All Python dependencies are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing Python dependency: {e}")
        print("\nTo install Python dependencies:")
        print("pip install -r requirements.txt")
        return False

def create_directories():
    """Create necessary directories"""
    directories = [
        "static/outputs",
        "logs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    print("✅ Created necessary directories")

def main():
    """Main startup function"""
    print("🚀 Starting AI Talking Video Generator...")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    if not check_python_dependencies():
        sys.exit(1)
    
    # Create directories
    create_directories()
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/app.log'),
            logging.StreamHandler()
        ]
    )
    
    print("\n🎬 Starting FastAPI server...")
    print("📍 Server will be available at: http://localhost:8000")
    print("📊 API documentation at: http://localhost:8000/docs")
    print("🔍 Health check at: http://localhost:8000/api/health")
    print("\nPress Ctrl+C to stop the server")
    print("=" * 50)
    
    # Start the server
    try:
        import uvicorn
        from server.main import app
        
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

