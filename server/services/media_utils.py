from pydub import AudioSegment
import os
import subprocess


def _decode_audio_any(input_path: str) -> AudioSegment:
	try:
		return AudioSegment.from_file(input_path)
	except Exception:
		# Try ffmpeg explicit decode to wav temp
		tmp_wav = input_path + ".decode.wav"
		cmd = [
			"ffmpeg", "-y",
			"-i", input_path,
			"-ac", "1",
			"-ar", "16000",
			tmp_wav,
		]
		proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
		if proc.returncode != 0 or not os.path.exists(tmp_wav):
			raise RuntimeError(f"ffmpeg decode failed for {os.path.basename(input_path)}")
		return AudioSegment.from_wav(tmp_wav)


def ensure_five_seconds(audio_path: str, session_dir: str) -> str:
	"""Ensure audio is exactly 5 seconds by trimming or padding, output 16k mono WAV."""
	audio = _decode_audio_any(audio_path)
	# normalize to 16k mono
	audio = audio.set_frame_rate(16000).set_channels(1)
	target_ms = 5000
	if len(audio) > target_ms:
		audio = audio[:target_ms]
	elif len(audio) < target_ms:
		silence = AudioSegment.silent(duration=target_ms - len(audio))
		audio = audio + silence
	out_path = os.path.join(session_dir, "audio_5s.wav")
	audio.export(out_path, format="wav")
	return out_path
