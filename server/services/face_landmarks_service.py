import cv2
import numpy as np
from typing import Optional, Tuple

try:
	import mediapipe as mp
	has_mediapipe = True
except Exception:
	has_mediapipe = False


# A subset of MediaPipe FaceMesh landmarks approximating the outer/inner lips region
MOUTH_LANDMARKS = [
	61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95,
]


def detect_mouth_bbox(image_path: str) -> Optional[Tuple[int, int, int, int]]:
	"""Return (x1, y1, x2, y2) for the mouth region, or None if not found or on error."""
	if not has_mediapipe:
		return None
	try:
		img = cv2.imread(image_path)
		if img is None:
			return None
		h, w = img.shape[:2]
		with mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1, refine_landmarks=True) as face_mesh:
			results = face_mesh.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
			if not results.multi_face_landmarks:
				return None
			landmarks = results.multi_face_landmarks[0].landmark
			pts = []
			for idx in MOUTH_LANDMARKS:
				lm = landmarks[idx]
				pts.append((int(lm.x * w), int(lm.y * h)))
			pts_np = np.array(pts)
			x1, y1 = pts_np.min(axis=0)
			x2, y2 = pts_np.max(axis=0)
			pad_x = int(0.06 * (x2 - x1 + 1))
			pad_y = int(0.08 * (y2 - y1 + 1))
			x1 = max(0, x1 - pad_x)
			y1 = max(0, y1 - pad_y)
			x2 = min(w, x2 + pad_x)
			y2 = min(h, y2 + pad_y)
			return (x1, y1, x2, y2)
	except Exception:
		return None
