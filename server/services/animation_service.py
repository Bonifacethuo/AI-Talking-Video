import asyncio
import os
from typing import Optional

# This module provides thin wrappers to call external CLIs for SadTalker and AnimateAnyone.
# Configure environment variables to enable them:
# - SADTALKER_CLI=/path/to/SadTalker/inference.py
# - ANIMATEANYONE_CLI=/path/to/AnimateAnyone/infer.py


async def _run_cli(cmd: list[str], cwd: Optional[str] = None) -> bool:
	try:
		proc = await asyncio.create_subprocess_exec(
			*cmd,
			stdout=asyncio.subprocess.PIPE,
			stderr=asyncio.subprocess.PIPE,
			cwd=cwd,
		)
		stdout, stderr = await proc.communicate()
		return proc.returncode == 0
	except Exception:
		return False


async def run_sadtalker(image_path: str, audio_path: Optional[str], output_path: str, duration_seconds: int) -> bool:
	sadtalker_cli = os.environ.get("SADTALKER_CLI")
	if not sadtalker_cli:
		return False
	repo_dir = os.path.dirname(sadtalker_cli)
	cmd = [
		"python", sadtalker_cli,
		"--source_image", image_path,
		"--outfile", output_path,
		"--duration", str(duration_seconds),
	]
	if audio_path:
		cmd += ["--driven_audio", audio_path]
	return await _run_cli(cmd, cwd=repo_dir)


async def run_animate_anyone(image_path: str, audio_path: Optional[str], output_path: str, duration_seconds: int) -> bool:
	animate_cli = os.environ.get("ANIMATEANYONE_CLI")
	if not animate_cli:
		return False
	repo_dir = os.path.dirname(animate_cli)
	cmd = [
		"python", animate_cli,
		"--source_image", image_path,
		"--outfile", output_path,
		"--duration", str(duration_seconds),
	]
	if audio_path:
		cmd += ["--audio", audio_path]
	return await _run_cli(cmd, cwd=repo_dir)


async def generate_animation(image_path: str, audio_path: Optional[str], output_path: str, duration_seconds: int, full_body: bool) -> None:
	# Prefer full-body via AnimateAnyone if requested and configured, otherwise fall back to SadTalker
	if full_body:
		if await run_animate_anyone(image_path, audio_path, output_path, duration_seconds):
			return
	# fallback to SadTalker
	if await run_sadtalker(image_path, audio_path, output_path, duration_seconds):
		return
	# If no models available, leave output_path unset; caller should handle fallback.
	raise RuntimeError("No animation backend available (set SADTALKER_CLI or ANIMATEANYONE_CLI)")
