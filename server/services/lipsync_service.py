import asyncio
import os
import subprocess
from moviepy.editor import ImageClip, AudioFileClip


async def _run_wav2lip(image_path: str, audio_path: str, output_path: str) -> bool:
	"""Attempt to run Wav2Lip via a CLI path in WAV2LIP_CLI, return True on success."""
	wav2lip_cli = os.environ.get("WAV2LIP_CLI")
	if not wav2lip_cli or not audio_path:
		return False
	cmd = [
		"python",
		wav2lip_cli,
		"--face",
		image_path,
		"--audio",
		audio_path,
		"--outfile",
		output_path,
	]
	try:
		proc = await asyncio.create_subprocess_exec(
			*cmd,
			stdout=asyncio.subprocess.PIPE,
			stderr=asyncio.subprocess.PIPE,
		)
		stdout, stderr = await proc.communicate()
		if proc.returncode != 0:
			return False
		return os.path.exists(output_path)
	except Exception:
		return False


def _ken_burns(image_path: str, duration_seconds: int):
	# Simple zoom-in effect
	clip = ImageClip(image_path).set_duration(duration_seconds)
	w, h = clip.size
	start_scale = 1.0
	end_scale = 1.08
	def zoom(t):
		s = start_scale + (end_scale - start_scale) * (t / duration_seconds)
		return (w*s, h*s)
	return clip.resize(lambda t: zoom(t))


async def generate_lipsynced_video(image_path: str, audio_path: str, output_path: str, duration_seconds: int = 5) -> None:
	# Try Wav2Lip if configured and audio provided
	if audio_path:
		used_wav2lip = await _run_wav2lip(image_path, audio_path, output_path)
		if used_wav2lip and os.path.exists(output_path):
			return

	# Fallback / no-audio: moving image with optional audio attached
	image_clip = _ken_burns(image_path, duration_seconds).resize(height=720)
	if audio_path:
		audio_clip = AudioFileClip(audio_path).set_duration(duration_seconds)
		video = image_clip.set_audio(audio_clip)
	else:
		video = image_clip
	loop = asyncio.get_event_loop()
	await loop.run_in_executor(None, lambda: video.write_videofile(
		output_path,
		fps=25,
		codec="libx264",
		audio_codec="aac" if audio_path else None,
		preset="ultrafast",
		temp_audiofile=os.path.join(os.path.dirname(output_path), "temp-audio.m4a") if audio_path else None,
		remove_temp=True,
	))
