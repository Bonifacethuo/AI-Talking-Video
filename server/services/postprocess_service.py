from moviepy.editor import VideoFileClip, vfx, ImageClip, concatenate_videoclips
import os


def apply_camera_motion(input_video: str, output_video: str, motion: str = "zoom_in") -> None:
	clip = VideoFileClip(input_video)
	m = (motion or "").lower()
	if m in ("zoom", "zoom_in"):
		# Gentle zoom-in
		fx_clip = clip.fx(vfx.resize, lambda t: 1.0 + 0.06 * (t / max(clip.duration, 0.001)))
	elif m == "zoom_out":
		# Gentle zoom-out
		fx_clip = clip.fx(vfx.resize, lambda t: 1.06 - 0.06 * (t / max(clip.duration, 0.001)))
	elif m in ("pan", "pan_right"):
		# Pan right
		w, h = clip.size
		crop_w = int(w * 0.92)
		fx_clip = clip.fx(vfx.crop, width=crop_w, height=h, x_center=lambda t: crop_w/2 + (w - crop_w) * (t / max(clip.duration, 0.001)))
	elif m == "pan_left":
		# Pan left
		w, h = clip.size
		crop_w = int(w * 0.92)
		fx_clip = clip.fx(vfx.crop, width=crop_w, height=h, x_center=lambda t: w - crop_w/2 - (w - crop_w) * (t / max(clip.duration, 0.001)))
	elif m == "shake":
		# Subtle shake via crop and periodic offset
		import math
		w, h = clip.size
		pad = int(min(w, h) * 0.02)
		def x_center(t):
			return w/2 + pad * math.sin(8 * t)
		def y_center(t):
			return h/2 + pad * math.cos(10 * t)
		fx_clip = clip.fx(vfx.crop, width=w - 2*pad, height=h - 2*pad, x_center=x_center, y_center=y_center)
	else:
		fx_clip = clip
	fx_clip.write_videofile(output_video, fps=25, codec="libx264", audio_codec="aac")


def ensure_video_five_seconds(input_video: str, output_video: str) -> None:
	clip = VideoFileClip(input_video)
	target = 5.0
	if clip.duration > target:
		final = clip.subclip(0, target)
	else:
		remaining = max(0.0, target - (clip.duration or 0))
		if remaining > 0:
			freeze = clip.to_ImageClip(duration=remaining)
			freeze = freeze.set_audio(None)
			final = concatenate_videoclips([clip, freeze], method="compose")
		else:
			final = clip
	final.write_videofile(output_video, fps=25, codec="libx264", audio_codec="aac")
