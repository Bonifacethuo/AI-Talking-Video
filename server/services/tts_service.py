import os
import subprocess
import logging
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)

def _tts_offline_pyttsx3(text: str, out_path: str) -> str:
	"""Generate TTS using pyttsx3 (offline, no internet required)"""
	try:
		import pyttsx3
		engine = pyttsx3.init()
		
		# Configure voice properties for better quality
		voices = engine.getProperty('voices')
		if voices:
			# Try to use a female voice if available
			for voice in voices:
				if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
					engine.setProperty('voice', voice.id)
					break
		
		engine.setProperty('rate', 180)  # Slightly faster speech rate
		engine.setProperty('volume', 0.9)  # High volume
		
		engine.save_to_file(text, out_path)
		engine.runAndWait()
		
		if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
			logger.info(f"pyttsx3 TTS generated successfully: {out_path}")
			return out_path
		else:
			raise RuntimeError("pyttsx3 generated empty file")
	except Exception as e:
		logger.warning(f"pyttsx3 TTS failed: {e}")
		raise


def _tts_espeak_cli(text: str, out_path: str) -> str:
	"""Generate TTS using espeak-ng CLI (offline, no internet required)"""
	try:
		cmd = [
			"espeak-ng",
			"-w", out_path,
			"-s", "180",  # Speech rate
			"-v", "en",   # Voice
			"-g", "10",   # Gap between words
			text,
		]
		
		proc = subprocess.run(
			cmd, 
			stdout=subprocess.PIPE, 
			stderr=subprocess.PIPE,
			timeout=30  # 30 second timeout
		)
		
		if proc.returncode != 0:
			raise RuntimeError(f"espeak-ng failed with code {proc.returncode}: {proc.stderr.decode()}")
		
		if not os.path.exists(out_path) or os.path.getsize(out_path) == 0:
			raise RuntimeError("espeak-ng generated empty file")
		
		logger.info(f"espeak-ng TTS generated successfully: {out_path}")
		return out_path
	except subprocess.TimeoutExpired:
		logger.warning("espeak-ng TTS timed out")
		raise RuntimeError("espeak-ng synthesis timed out")
	except Exception as e:
		logger.warning(f"espeak-ng TTS failed: {e}")
		raise


def _tts_festival_cli(text: str, out_path: str) -> str:
	"""Generate TTS using Festival CLI (offline, no internet required)"""
	try:
		# Create a temporary script file for Festival
		script_path = out_path + ".festival_script"
		with open(script_path, 'w') as f:
			f.write(f'(tts_text "{text}")\n')
		
		cmd = [
			"festival",
			"--tts",
			script_path
		]
		
		proc = subprocess.run(
			cmd,
			stdout=subprocess.PIPE,
			stderr=subprocess.PIPE,
			timeout=30
		)
		
		# Clean up script file
		try:
			os.remove(script_path)
		except:
			pass
		
		if proc.returncode != 0:
			raise RuntimeError(f"Festival failed with code {proc.returncode}")
		
		# Festival doesn't directly output to file, so we need to use a different approach
		# This is a simplified version - in practice, you'd need to pipe the output
		raise RuntimeError("Festival TTS not fully implemented")
		
	except subprocess.TimeoutExpired:
		logger.warning("Festival TTS timed out")
		raise RuntimeError("Festival synthesis timed out")
	except Exception as e:
		logger.warning(f"Festival TTS failed: {e}")
		raise


def _tts_gtts_offline(text: str, out_path: str) -> str:
	"""Generate TTS using gTTS (requires internet, but with better error handling)"""
	try:
		from gtts import gTTS
		
		# Create TTS object with specific language and slow=False for better quality
		tts = gTTS(text=text, lang='en', slow=False)
		tts.save(out_path)
		
		if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
			logger.info(f"gTTS generated successfully: {out_path}")
			return out_path
		else:
			raise RuntimeError("gTTS generated empty file")
	except ImportError:
		logger.warning("gTTS not available")
		raise RuntimeError("gTTS not installed")
	except Exception as e:
		logger.warning(f"gTTS failed: {e}")
		raise


async def generate_tts_if_needed(session_dir: str, text: Optional[str]) -> str:
	"""
	Generate TTS audio from text using available TTS engines.
	Prioritizes offline methods to avoid external dependencies.
	"""
	if text is None or text.strip() == "":
		raise ValueError("Text required for TTS generation")
	
	# Clean and validate text
	text = text.strip()
	if len(text) > 1000:  # Limit text length
		text = text[:1000]
		logger.warning("Text truncated to 1000 characters")
	
	logger.info(f"Generating TTS for text: '{text[:50]}...'")
	
	# Try offline methods first (no internet required)
	offline_methods = [
		("pyttsx3", _tts_offline_pyttsx3),
		("espeak-ng", _tts_espeak_cli),
		("festival", _tts_festival_cli),
	]
	
	for method_name, method_func in offline_methods:
		try:
			logger.info(f"Trying {method_name} TTS...")
			wav_path = os.path.join(session_dir, f"tts_audio_{method_name}.wav")
			result_path = method_func(text, wav_path)
			
			if os.path.exists(result_path) and os.path.getsize(result_path) > 0:
				logger.info(f"TTS generated successfully using {method_name}")
				return result_path
		except Exception as e:
			logger.warning(f"{method_name} TTS failed: {e}")
			continue
	
	# Try online method as last resort (requires internet)
	try:
		logger.info("Trying gTTS (online) TTS...")
		mp3_path = os.path.join(session_dir, "tts_audio_gtts.mp3")
		result_path = _tts_gtts_offline(text, mp3_path)
		
		if os.path.exists(result_path) and os.path.getsize(result_path) > 0:
			logger.info("TTS generated successfully using gTTS")
			return result_path
	except Exception as e:
		logger.warning(f"gTTS TTS failed: {e}")
	
	# If all methods fail, raise an error
	raise RuntimeError(
		"No TTS engine available. Please install one of: pyttsx3, espeak-ng, festival, or gtts. "
		"Check the logs for specific error details."
	)
