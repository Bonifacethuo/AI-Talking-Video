import sqlite3
import os
import json
import logging
from datetime import datetime
from typing import Optional, Dict, List
from pathlib import Path

logger = logging.getLogger(__name__)

class DatabaseService:
    def __init__(self, db_path: str = "sessions.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the SQLite database with required tables"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create sessions table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sessions (
                        id TEXT PRIMARY KEY,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        status TEXT DEFAULT 'processing',
                        text_input TEXT,
                        image_filename TEXT,
                        video_filename TEXT,
                        video_url TEXT,
                        mouth_bbox TEXT,
                        motion_type TEXT,
                        nod_enabled BOOLEAN DEFAULT 0,
                        error_message TEXT,
                        processing_time REAL,
                        file_size INTEGER
                    )
                ''')
                
                # Create files table for tracking generated files
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS files (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT,
                        file_type TEXT,
                        file_path TEXT,
                        file_size INTEGER,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (session_id) REFERENCES sessions (id)
                    )
                ''')
                
                # Create indexes for better performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_created_at ON sessions(created_at)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_status ON sessions(status)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_files_session_id ON files(session_id)')
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    def create_session(self, session_id: str, text_input: str, image_filename: str, 
                      motion_type: str = "none", nod_enabled: bool = False) -> bool:
        """Create a new session record"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO sessions (id, text_input, image_filename, motion_type, nod_enabled)
                    VALUES (?, ?, ?, ?, ?)
                ''', (session_id, text_input, image_filename, motion_type, nod_enabled))
                conn.commit()
                logger.info(f"Created session: {session_id}")
                return True
        except Exception as e:
            logger.error(f"Failed to create session {session_id}: {e}")
            return False
    
    def update_session_success(self, session_id: str, video_filename: str, video_url: str,
                              mouth_bbox: Optional[Dict], processing_time: float, file_size: int) -> bool:
        """Update session with successful completion"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE sessions 
                    SET status = 'completed', 
                        video_filename = ?, 
                        video_url = ?, 
                        mouth_bbox = ?, 
                        processing_time = ?,
                        file_size = ?
                    WHERE id = ?
                ''', (video_filename, video_url, json.dumps(mouth_bbox), processing_time, file_size, session_id))
                conn.commit()
                logger.info(f"Updated session {session_id} with success")
                return True
        except Exception as e:
            logger.error(f"Failed to update session {session_id} with success: {e}")
            return False
    
    def update_session_error(self, session_id: str, error_message: str) -> bool:
        """Update session with error status"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE sessions 
                    SET status = 'error', 
                        error_message = ?
                    WHERE id = ?
                ''', (error_message, session_id))
                conn.commit()
                logger.info(f"Updated session {session_id} with error: {error_message}")
                return True
        except Exception as e:
            logger.error(f"Failed to update session {session_id} with error: {e}")
            return False
    
    def add_file_record(self, session_id: str, file_type: str, file_path: str, file_size: int) -> bool:
        """Add a file record to the database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO files (session_id, file_type, file_path, file_size)
                    VALUES (?, ?, ?, ?)
                ''', (session_id, file_type, file_path, file_size))
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"Failed to add file record for session {session_id}: {e}")
            return False
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session details by ID"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM sessions WHERE id = ?', (session_id,))
                row = cursor.fetchone()
                if row:
                    return dict(row)
                return None
        except Exception as e:
            logger.error(f"Failed to get session {session_id}: {e}")
            return None
    
    def get_recent_sessions(self, limit: int = 10) -> List[Dict]:
        """Get recent sessions"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT * FROM sessions 
                    ORDER BY created_at DESC 
                    LIMIT ?
                ''', (limit,))
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to get recent sessions: {e}")
            return []
    
    def get_session_files(self, session_id: str) -> List[Dict]:
        """Get all files for a session"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT * FROM files 
                    WHERE session_id = ? 
                    ORDER BY created_at ASC
                ''', (session_id,))
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to get files for session {session_id}: {e}")
            return []
    
    def cleanup_old_sessions(self, days_old: int = 7) -> int:
        """Clean up old sessions and their files"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get old sessions
                cursor.execute('''
                    SELECT id FROM sessions 
                    WHERE created_at < datetime('now', '-{} days')
                '''.format(days_old))
                old_sessions = cursor.fetchall()
                
                deleted_count = 0
                for (session_id,) in old_sessions:
                    # Get files for this session
                    cursor.execute('SELECT file_path FROM files WHERE session_id = ?', (session_id,))
                    files = cursor.fetchall()
                    
                    # Delete physical files
                    for (file_path,) in files:
                        try:
                            if os.path.exists(file_path):
                                os.remove(file_path)
                        except Exception as e:
                            logger.warning(f"Failed to delete file {file_path}: {e}")
                    
                    # Delete database records
                    cursor.execute('DELETE FROM files WHERE session_id = ?', (session_id,))
                    cursor.execute('DELETE FROM sessions WHERE id = ?', (session_id,))
                    deleted_count += 1
                
                conn.commit()
                logger.info(f"Cleaned up {deleted_count} old sessions")
                return deleted_count
                
        except Exception as e:
            logger.error(f"Failed to cleanup old sessions: {e}")
            return 0
    
    def get_statistics(self) -> Dict:
        """Get database statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Total sessions
                cursor.execute('SELECT COUNT(*) FROM sessions')
                total_sessions = cursor.fetchone()[0]
                
                # Completed sessions
                cursor.execute('SELECT COUNT(*) FROM sessions WHERE status = "completed"')
                completed_sessions = cursor.fetchone()[0]
                
                # Error sessions
                cursor.execute('SELECT COUNT(*) FROM sessions WHERE status = "error"')
                error_sessions = cursor.fetchone()[0]
                
                # Total file size
                cursor.execute('SELECT SUM(file_size) FROM files')
                total_size = cursor.fetchone()[0] or 0
                
                # Average processing time
                cursor.execute('SELECT AVG(processing_time) FROM sessions WHERE processing_time IS NOT NULL')
                avg_processing_time = cursor.fetchone()[0] or 0
                
                return {
                    'total_sessions': total_sessions,
                    'completed_sessions': completed_sessions,
                    'error_sessions': error_sessions,
                    'success_rate': (completed_sessions / total_sessions * 100) if total_sessions > 0 else 0,
                    'total_file_size': total_size,
                    'average_processing_time': avg_processing_time
                }
                
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return {}

# Global database instance
db_service = DatabaseService()

