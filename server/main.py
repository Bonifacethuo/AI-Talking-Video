from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
import os
import uuid
import traceback
import logging
import mimetypes
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

from .services.tts_service import generate_tts_if_needed
from .services.media_utils import ensure_five_seconds
from .services.face_landmarks_service import detect_mouth_bbox
from .services.synthetic_talker_service import generate_synthetic_static_talking_video
from .services.postprocess_service import ensure_video_five_seconds
from .services.database_service import db_service

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, "static")
OUTPUT_DIR = os.path.join(STATIC_DIR, "outputs")
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")

# Load env vars from .env in project root
load_dotenv(os.path.join(BASE_DIR, ".env"))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create necessary directories
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Initialize FastAPI app
app = FastAPI(
    title="AI Talking Video Generator",
    description="Transform images into talking videos with AI-powered lip sync",
    version="2.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files and templates
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATE_DIR)

# Configuration constants
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MAX_TEXT_LENGTH = 1000


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
	return templates.TemplateResponse("index.html", {"request": request})


def validate_image_file(file: UploadFile) -> None:
    """Validate uploaded image file"""
    if not file.content_type or file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid file type. Allowed types: {', '.join(ALLOWED_IMAGE_TYPES)}"
        )
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
        )

def validate_text_input(text: str) -> None:
    """Validate text input"""
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="Text is required")
    
    if len(text.strip()) > MAX_TEXT_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Text too long. Maximum length: {MAX_TEXT_LENGTH} characters"
        )

@app.post("/api/generate")
async def generate(
    request: Request,
    image: UploadFile = File(...),
    text: str = Form(...),
    motion: str = Form("none"),
    nod: bool = Form(False),
):
    session_id = None
    start_time = None
    try:
        start_time = datetime.now()
        logger.info(f"Starting video generation request")
        
        # Validate inputs
        validate_image_file(image)
        validate_text_input(text)
        
        # Validate motion parameter
        valid_motions = {"none", "zoom_in", "zoom_out", "pan_left", "pan_right", "shake"}
        if motion not in valid_motions:
            motion = "none"
        
        # Create session directory
        session_id = str(uuid.uuid4())
        session_dir = os.path.join(OUTPUT_DIR, session_id)
        os.makedirs(session_dir, exist_ok=True)
        logger.info(f"Created session directory: {session_id}")
        
        # Create database session record
        db_service.create_session(
            session_id=session_id,
            text_input=text,
            image_filename=image.filename or "uploaded_image.png",
            motion_type=motion,
            nod_enabled=nod
        )

        # Save uploaded image
        image_path = os.path.join(session_dir, "input_image.png")
        try:
            with open(image_path, "wb") as f:
                content = await image.read()
                f.write(content)
            logger.info(f"Saved image: {len(content)} bytes")
        except Exception as e:
            logger.error(f"Failed to save image: {e}")
            raise HTTPException(status_code=500, detail="Failed to save uploaded image")

        # Generate TTS audio
        logger.info("Generating TTS audio...")
        try:
            audio_path = await generate_tts_if_needed(session_dir, text)
            if not os.path.exists(audio_path):
                raise RuntimeError("TTS audio was not created")
            logger.info("TTS audio generated successfully")
        except Exception as e:
            logger.error(f"TTS generation failed: {e}")
            raise HTTPException(status_code=500, detail="Text-to-speech generation failed")

        # Normalize audio to 5 seconds
        logger.info("Normalizing audio duration...")
        try:
            target_audio_path = ensure_five_seconds(audio_path, session_dir)
            if not os.path.exists(target_audio_path):
                raise RuntimeError("Audio normalization to 5s failed")
            logger.info("Audio normalized successfully")
        except Exception as e:
            logger.error(f"Audio normalization failed: {e}")
            raise HTTPException(status_code=500, detail="Audio processing failed")

        # Detect face landmarks for mouth region
        logger.info("Detecting face landmarks...")
        try:
            mouth_bbox = detect_mouth_bbox(image_path)
            if mouth_bbox:
                logger.info(f"Face landmarks detected: {mouth_bbox}")
            else:
                logger.warning("No face landmarks detected, using default mouth position")
        except Exception as e:
            logger.warning(f"Face detection failed: {e}, using default mouth position")
            mouth_bbox = None

        # Generate talking video
        logger.info("Generating talking video...")
        try:
            animated_path = os.path.join(session_dir, "animated.mp4")
            generate_synthetic_static_talking_video(
                image_path=image_path,
                audio_path=target_audio_path,
                output_path=animated_path,
                duration_seconds=5,
                nod=nod,
                mouth_bbox=mouth_bbox,
            )
            if not os.path.exists(animated_path):
                raise RuntimeError("Video generation failed")
            logger.info("Talking video generated successfully")
        except Exception as e:
            logger.error(f"Video generation failed: {e}")
            raise HTTPException(status_code=500, detail="Video generation failed")

        # Apply camera motion if requested
        if motion != "none":
            logger.info(f"Applying camera motion: {motion}")
            try:
                from .services.postprocess_service import apply_camera_motion
                motion_path = os.path.join(session_dir, "motion.mp4")
                apply_camera_motion(animated_path, motion_path, motion)
                animated_path = motion_path
                logger.info("Camera motion applied successfully")
            except Exception as e:
                logger.warning(f"Camera motion failed: {e}, using original video")

        # Ensure video is exactly 5 seconds
        logger.info("Finalizing video duration...")
        try:
            final_output_path = os.path.join(session_dir, "output.mp4")
            ensure_video_five_seconds(animated_path, final_output_path)
            if not os.path.exists(final_output_path):
                raise RuntimeError("Finalizing 5s video failed")
            logger.info("Video finalized successfully")
        except Exception as e:
            logger.error(f"Video finalization failed: {e}")
            raise HTTPException(status_code=500, detail="Video finalization failed")

        # Generate download URL
        rel_path = os.path.relpath(final_output_path, STATIC_DIR)
        download_url = f"/static/{rel_path.replace(os.sep, '/')}"
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time).total_seconds()
        file_size = os.path.getsize(final_output_path)
        
        # Update database with success
        db_service.update_session_success(
            session_id=session_id,
            video_filename=os.path.basename(final_output_path),
            video_url=download_url,
            mouth_bbox=mouth_bbox,
            processing_time=processing_time,
            file_size=file_size
        )
        
        # Add file records
        db_service.add_file_record(session_id, "image", image_path, os.path.getsize(image_path))
        db_service.add_file_record(session_id, "audio", target_audio_path, os.path.getsize(target_audio_path))
        db_service.add_file_record(session_id, "video", final_output_path, file_size)
        
        logger.info(f"Video generation completed successfully: {download_url}")
        return {
            "video_url": download_url, 
            "mouth_bbox": mouth_bbox,
            "session_id": session_id,
            "status": "success",
            "processing_time": processing_time
        }
        
    except HTTPException as he:
        logger.error(f"HTTP error in session {session_id}: {he.detail}")
        if session_id:
            db_service.update_session_error(session_id, he.detail)
        raise
    except Exception as e:
        logger.error(f"Unexpected error in session {session_id}: {e}")
        logger.error(traceback.format_exc())
        if session_id:
            db_service.update_session_error(session_id, str(e))
        return JSONResponse(
            status_code=500, 
            content={
                "detail": "An unexpected error occurred during video generation",
                "session_id": session_id,
                "error": str(e)
            }
        )


@app.get("/api/session/{session_id}")
async def get_session(session_id: str):
    """Get session details by ID"""
    try:
        session = db_service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get files for this session
        files = db_service.get_session_files(session_id)
        session['files'] = files
        
        return session
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session {session_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve session")


@app.get("/api/sessions/recent")
async def get_recent_sessions(limit: int = 10):
    """Get recent sessions"""
    try:
        sessions = db_service.get_recent_sessions(limit)
        return {"sessions": sessions}
    except Exception as e:
        logger.error(f"Failed to get recent sessions: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve sessions")


@app.get("/api/stats")
async def get_statistics():
    """Get application statistics"""
    try:
        stats = db_service.get_statistics()
        return stats
    except Exception as e:
        logger.error(f"Failed to get statistics: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve statistics")


@app.post("/api/cleanup")
async def cleanup_old_sessions(days_old: int = 7):
    """Clean up old sessions and files"""
    try:
        deleted_count = db_service.cleanup_old_sessions(days_old)
        return {"message": f"Cleaned up {deleted_count} old sessions", "deleted_count": deleted_count}
    except Exception as e:
        logger.error(f"Failed to cleanup sessions: {e}")
        raise HTTPException(status_code=500, detail="Failed to cleanup sessions")


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check if database is accessible
        stats = db_service.get_statistics()
        return {
            "status": "healthy",
            "database": "connected",
            "timestamp": datetime.now().isoformat(),
            "stats": stats
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "database": "disconnected",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
        )
