import os
import numpy as np
from typing import Tuple, Optional
from moviepy.editor import ImageClip, AudioFileClip, VideoClip, CompositeVideoClip, vfx


def _ken_burns_with_head_motion(image_path: str, duration_seconds: int) -> ImageClip:
	base = ImageClip(image_path).set_duration(duration_seconds)
	# Resize over time (zoom) and small rotation to simulate head motion
	T = duration_seconds
	zoom_clip = base.fx(vfx.resize, lambda t: 1.05 + 0.05 * (t / max(T, 1e-6)))
	rot_clip = zoom_clip.fx(vfx.rotate, lambda t: 2.0 * np.sin(2 * np.pi * t / T))
	# Small pan movement (left→right)
	W, H = rot_clip.size
	def pos(t):
		return ("center", "center")
	return rot_clip.set_position(pos)


def _static_with_optional_nod(image_path: str, duration_seconds: int, audio: AudioFileClip, nod: bool) -> ImageClip:
	base = ImageClip(image_path).set_duration(duration_seconds)
	if not nod:
		return base
	T = duration_seconds
	# Rotate a little based on audio amplitude envelope
	def angle(t: float):
		sam = audio.get_frame(max(0.0, min(t, audio.duration - 1e-3)))
		amp = float(np.mean(np.abs(sam))) if sam is not None else 0.0
		amp_norm = np.clip(amp * 10.0, 0.0, 1.0)
		return (amp_norm * 3.0) * np.sin(2 * np.pi * t / max(T, 1e-6))
	return base.fx(vfx.rotate, angle)


def _mouth_overlay(audio: AudioFileClip, canvas_size: Tuple[int, int], duration_seconds: int, bbox: Optional[Tuple[int,int,int,int]]) -> VideoClip:
	W, H = canvas_size
	if bbox is not None:
		x1, y1, x2, y2 = bbox
		mouth_width = max(2, x2 - x1)
		mouth_max_height = max(2, int(0.8 * (y2 - y1)))
		mouth_center_x = (x1 + x2) // 2
		mouth_center_y = (y1 + y2) // 2
	else:
		mouth_width = int(W * 0.18)
		mouth_max_height = int(H * 0.09)
		mouth_center_y = int(H * 0.70)
		mouth_center_x = int(W * 0.50)

	def make_frame(t: float):
		# RGB frame
		frame = np.zeros((H, W, 3), dtype=np.uint8)
		# Get audio sample at time t
		sam = audio.get_frame(max(0.0, min(t, audio.duration - 1e-3)))
		if sam is not None:
			# Calculate RMS amplitude for better audio analysis
			amp = float(np.sqrt(np.mean(sam**2)))
			# Apply smoothing and normalization
			amp_norm = np.clip(amp * 15.0, 0.0, 1.0)
		else:
			amp_norm = 0.0
		
		# Create more realistic mouth shape based on amplitude
		h = max(2, int(amp_norm * mouth_max_height))
		w = mouth_width
		
		# Add slight width variation based on amplitude
		width_variation = int(amp_norm * mouth_width * 0.2)
		w = max(mouth_width // 2, w + width_variation)
		
		x1 = max(0, mouth_center_x - w // 2)
		y1 = max(0, mouth_center_y - h // 2)
		x2 = min(W, x1 + w)
		y2 = min(H, y1 + h)
		
		# Create more realistic mouth shape (oval instead of rectangle)
		center_x, center_y = (x1 + x2) // 2, (y1 + y2) // 2
		radius_x, radius_y = w // 2, h // 2
		
		# Draw oval mouth area
		for dy in range(-radius_y, radius_y + 1):
			for dx in range(-radius_x, radius_x + 1):
				if (dx * dx) / (radius_x * radius_x) + (dy * dy) / (radius_y * radius_y) <= 1:
					px, py = center_x + dx, center_y + dy
					if 0 <= px < W and 0 <= py < H:
						# Use more natural mouth colors
						intensity = int(220 * amp_norm)
						frame[py, px, 0] = min(255, intensity + 20)  # R
						frame[py, px, 1] = max(0, intensity - 40)    # G
						frame[py, px, 2] = max(0, intensity - 40)    # B
		
		return frame

	def make_mask(t: float):
		mask = np.zeros((H, W), dtype=float)
		sam = audio.get_frame(max(0.0, min(t, audio.duration - 1e-3)))
		if sam is not None:
			amp = float(np.sqrt(np.mean(sam**2)))
			amp_norm = float(np.clip(amp * 15.0, 0.0, 1.0))
		else:
			amp_norm = 0.0
		
		h = max(2, int(amp_norm * mouth_max_height))
		w = mouth_width
		
		# Add width variation
		width_variation = int(amp_norm * mouth_width * 0.2)
		w = max(mouth_width // 2, w + width_variation)
		
		x1 = max(0, mouth_center_x - w // 2)
		y1 = max(0, mouth_center_y - h // 2)
		x2 = min(W, x1 + w)
		y2 = min(H, y1 + h)
		
		# Create oval mask
		center_x, center_y = (x1 + x2) // 2, (y1 + y2) // 2
		radius_x, radius_y = w // 2, h // 2
		
		for dy in range(-radius_y, radius_y + 1):
			for dx in range(-radius_x, radius_x + 1):
				if (dx * dx) / (radius_x * radius_x) + (dy * dy) / (radius_y * radius_y) <= 1:
					px, py = center_x + dx, center_y + dy
					if 0 <= px < W and 0 <= py < H:
						# Gradual mask intensity based on distance from center
						distance = np.sqrt((dx * dx) / (radius_x * radius_x) + (dy * dy) / (radius_y * radius_y))
						intensity = (1.0 - distance) * amp_norm * 0.8
						mask[py, px] = max(0.0, min(1.0, intensity))
		
		return mask

	overlay = VideoClip(make_frame=make_frame, duration=duration_seconds)
	mask_clip = VideoClip(make_frame=make_mask, ismask=True, duration=duration_seconds)
	overlay = overlay.set_mask(mask_clip)
	return overlay


def generate_synthetic_talking_video(image_path: str, audio_path: str, output_path: str, duration_seconds: int = 5) -> None:
	audio = AudioFileClip(audio_path).set_duration(duration_seconds)
	base = _ken_burns_with_head_motion(image_path, duration_seconds)
	W, H = base.size
	mouth = _mouth_overlay(audio, (W, H), duration_seconds)
	comp = CompositeVideoClip([base, mouth]).set_audio(audio)
	comp.write_videofile(
		output_path,
		fps=25,
		codec="libx264",
		audio_codec="aac",
		preset="ultrafast",
	)


def generate_synthetic_static_talking_video(image_path: str, audio_path: str, output_path: str, duration_seconds: int = 5, nod: bool = False, mouth_bbox: Optional[Tuple[int,int,int,int]] = None) -> None:
	audio = AudioFileClip(audio_path).set_duration(duration_seconds)
	base = _static_with_optional_nod(image_path, duration_seconds, audio, nod)
	W, H = base.size
	mouth = _mouth_overlay(audio, (W, H), duration_seconds, mouth_bbox)
	comp = CompositeVideoClip([base, mouth]).set_audio(audio)
	comp.write_videofile(
		output_path,
		fps=25,
		codec="libx264",
		audio_codec="aac",
		preset="ultrafast",
	)
