# AI Talking Video Generator

A modern, user-friendly web application that transforms static images into talking videos using AI-powered lip sync technology. Upload an image, enter text, and watch as the AI generates a realistic talking video with synchronized mouth movements.

## ✨ Features

- **🎨 Modern UI**: Clean, responsive design with drag-and-drop file upload
- **🎤 Text-to-Speech**: Multiple TTS engines with offline fallbacks
- **👄 AI Lip Sync**: Advanced facial landmark detection and mouth animation
- **📱 Responsive Design**: Works perfectly on desktop and mobile devices
- **💾 Local Storage**: All data stored locally with SQLite database
- **🔒 No External APIs**: Completely self-contained, no internet required for core functionality
- **📊 Session Management**: Track and manage generated videos
- **⚡ Real-time Progress**: Live progress indicators and status updates
- **🛡️ Robust Error Handling**: Comprehensive validation and error recovery

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- FFmpeg (for video processing)

### Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd First-Project-main/dist
   ```

2. **Install system dependencies:**
   
   **Ubuntu/Debian:**
   ```bash
   sudo apt update && sudo apt install -y ffmpeg espeak-ng
   ```
   
   **macOS:**
   ```bash
   brew install ffmpeg espeak-ng
   ```
   
   **Windows:**
   - Download FFmpeg from [https://ffmpeg.org/download.html](https://ffmpeg.org/download.html)
   - Add to your system PATH

3. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Start the application:**
   ```bash
   python start_server.py
   ```

5. **Open your browser:**
   - Main application: [http://localhost:8000](http://localhost:8000)
   - API documentation: [http://localhost:8000/docs](http://localhost:8000/docs)
   - Health check: [http://localhost:8000/api/health](http://localhost:8000/api/health)

## 🎯 Usage

1. **Upload Image**: Drag and drop or click to select an image with a face
2. **Enter Text**: Type or paste the text you want the image to speak
3. **Choose Options**: Select camera motion and enable head nodding if desired
4. **Generate**: Click "Generate Video" and wait for processing
5. **Download**: Download your talking video when complete

## 🏗️ Architecture

### Frontend
- **Modern HTML5/CSS3/JavaScript**: Responsive design with smooth animations
- **Drag & Drop Upload**: Intuitive file selection interface
- **Real-time Feedback**: Progress indicators and status messages
- **Mobile-First Design**: Optimized for all screen sizes

### Backend
- **FastAPI**: High-performance Python web framework
- **SQLite Database**: Local data storage and session management
- **Multiple TTS Engines**: pyttsx3, espeak-ng, gTTS with automatic fallback
- **MediaPipe**: Advanced facial landmark detection
- **MoviePy**: Professional video processing and effects

### Services
- **TTS Service**: Text-to-speech conversion with multiple engines
- **Face Detection**: Automatic mouth region detection
- **Video Generation**: Lip sync animation and video composition
- **Database Service**: Session tracking and file management
- **Media Utils**: Audio/video processing and normalization

## 📁 Project Structure

```
dist/
├── server/
│   ├── main.py                 # FastAPI application
│   └── services/
│       ├── tts_service.py      # Text-to-speech service
│       ├── face_landmarks_service.py  # Face detection
│       ├── synthetic_talker_service.py  # Video generation
│       ├── media_utils.py      # Media processing
│       ├── postprocess_service.py  # Video effects
│       └── database_service.py # Database management
├── templates/
│   └── index.html             # Main UI template
├── static/
│   └── outputs/              # Generated videos storage
├── requirements.txt          # Python dependencies
├── start_server.py          # Startup script
└── README.md               # This file
```

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the project root:

```env
# Optional: Custom database path
DATABASE_PATH=sessions.db

# Optional: Custom output directory
OUTPUT_DIR=static/outputs

# Optional: Maximum file size (bytes)
MAX_FILE_SIZE=10485760

# Optional: Maximum text length
MAX_TEXT_LENGTH=1000
```

### TTS Engine Priority
The application tries TTS engines in this order:
1. **pyttsx3** (offline, recommended)
2. **espeak-ng** (offline, system command)
3. **gTTS** (online, requires internet)

## 📊 API Endpoints

### Core Endpoints
- `POST /api/generate` - Generate talking video
- `GET /api/session/{session_id}` - Get session details
- `GET /api/sessions/recent` - Get recent sessions
- `GET /api/stats` - Get application statistics
- `GET /api/health` - Health check

### Parameters for `/api/generate`
- `image`: Image file (required)
- `text`: Text to speak (required)
- `motion`: Camera motion type (optional)
- `nod`: Enable head nodding (optional)

## 🛠️ Development

### Running in Development Mode
```bash
# Start with auto-reload
uvicorn server.main:app --host 0.0.0.0 --port 8000 --reload

# Or use the startup script
python start_server.py
```

### Database Management
```python
from server.services.database_service import db_service

# Get statistics
stats = db_service.get_statistics()

# Clean up old sessions
deleted = db_service.cleanup_old_sessions(days_old=7)
```

### Adding New TTS Engines
1. Create a new function in `tts_service.py`
2. Add it to the `offline_methods` list
3. Follow the existing pattern for error handling

## 🔍 Troubleshooting

### Common Issues

**"No TTS engine available"**
- Install pyttsx3: `pip install pyttsx3`
- Install espeak-ng: `sudo apt install espeak-ng` (Ubuntu/Debian)
- Check internet connection for gTTS

**"FFmpeg not found"**
- Install FFmpeg: `sudo apt install ffmpeg` (Ubuntu/Debian)
- Add FFmpeg to your system PATH

**"Face detection failed"**
- Ensure the image contains a clear face
- Try a different image with better lighting
- Check that MediaPipe is installed: `pip install mediapipe`

**"Video generation failed"**
- Check available disk space
- Ensure MoviePy is installed: `pip install moviepy`
- Check logs for specific error messages

### Logs
- Application logs: `logs/app.log`
- Console output shows real-time processing status
- Database: `sessions.db` (SQLite file)

## 🚀 Deployment

### Production Setup
1. **Use a production ASGI server:**
   ```bash
   pip install gunicorn
   gunicorn server.main:app -w 4 -k uvicorn.workers.UvicornWorker
   ```

2. **Set up reverse proxy (Nginx):**
   ```nginx
   server {
       listen 80;
       server_name your-domain.com;
       
       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
   }
   ```

3. **Configure logging:**
   - Set up log rotation
   - Monitor disk space for generated videos
   - Set up database backups

### Docker Deployment
```dockerfile
FROM python:3.9-slim

RUN apt-get update && apt-get install -y ffmpeg espeak-ng
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["python", "start_server.py"]
```

## 📈 Performance

### Optimization Tips
- Use SSD storage for faster video processing
- Increase available RAM for large video files
- Enable GPU acceleration for MediaPipe (if available)
- Regular cleanup of old sessions to free disk space

### System Requirements
- **Minimum**: 2GB RAM, 1GB free disk space
- **Recommended**: 4GB RAM, 5GB free disk space
- **CPU**: Multi-core processor for faster processing

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes
4. Add tests if applicable
5. Commit your changes: `git commit -m 'Add feature'`
6. Push to the branch: `git push origin feature-name`
7. Create a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **MediaPipe** for facial landmark detection
- **MoviePy** for video processing
- **FastAPI** for the web framework
- **pyttsx3** and **espeak-ng** for offline TTS

## 📞 Support

For issues and questions:
1. Check the troubleshooting section above
2. Review the logs for error details
3. Create an issue on GitHub
4. Check the API documentation at `/docs`

---

**Made with ❤️ for creating amazing talking videos**