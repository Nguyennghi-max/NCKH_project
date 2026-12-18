"""Face Detection and Recognition Engine using OpenCV YuNet and SFace models."""
import os
import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional, Any


class FaceEngine:
    """Wrapper for YuNet face detector and SFace face recognizer."""

    def __init__(
        self,
        detector_path: str = "models_cache/face_detection_yunet_2023mar.onnx",
        recognizer_path: str = "models_cache/face_recognition_sface_2021dec.onnx",
        input_size: Tuple[int, int] = (640, 480),
        conf_threshold: float = 0.6,
        nms_threshold: float = 0.3,
        cosine_threshold: float = 0.363,  # OpenCV SFace recommended cosine similarity threshold
    ):
        self.detector_path = detector_path
        self.recognizer_path = recognizer_path
        self.input_size = input_size
        self.conf_threshold = conf_threshold
        self.nms_threshold = nms_threshold
        self.cosine_threshold = cosine_threshold

        if not os.path.exists(detector_path):
            raise FileNotFoundError(f"Detector model not found: {detector_path}")
        if not os.path.exists(recognizer_path):
            raise FileNotFoundError(f"Recognizer model not found: {recognizer_path}")

        # Initialize YuNet Detector
        self.detector = cv2.FaceDetectorYN.create(
            model=self.detector_path,
            config="",
            input_size=self.input_size,
            score_threshold=self.conf_threshold,
            nms_threshold=self.nms_threshold,
            top_k=5000,
        )

        # Initialize SFace Recognizer
        self.recognizer = cv2.FaceRecognizerSF.create(
            model=self.recognizer_path,
            config="",
        )

    def set_input_size(self, width: int, height: int):
        """Update detector input resolution if frame dimensions change."""
        if self.input_size != (width, height):
            self.input_size = (width, height)
            self.detector.setInputSize((width, height))

    def detect_faces(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect faces in a BGR image.
        Returns a list of dicts with:
          - 'bbox': [x, y, w, h]
          - 'landmarks': 5 keypoints (right_eye, left_eye, nose, right_mouth, left_mouth)
          - 'score': confidence score
          - 'raw': raw 15-dim face array for SFace
        """
        h, w = image.shape[:2]
        self.set_input_size(w, h)

        _, faces = self.detector.detect(image)
        if faces is None:
            return []

        results = []
        for face in faces:
            # YuNet face format:
            # [x, y, w, h, x_re, y_re, x_le, y_le, x_nt, y_nt, x_rc, y_rc, x_lc, y_lc, score]
            x, y, fw, fh = face[0:4].astype(int)
            score = float(face[14])
            landmarks = face[4:14].reshape((5, 2)).astype(int).tolist()

            # Ensure coordinates stay within frame bounds
            x = max(0, x)
            y = max(0, y)
            fw = min(w - x, max(1, fw))
            fh = min(h - y, max(1, fh))

            results.append({
                "bbox": [int(x), int(y), int(fw), int(fh)],
                "center": (int(x + fw // 2), int(y + fh // 2)),
                "area": int(fw * fh),
                "landmarks": landmarks,
                "score": round(score, 4),
                "raw": face,
            })
        return results

    def extract_embedding(self, image: np.ndarray, raw_face: np.ndarray) -> np.ndarray:
        """Align face crop and extract a 128-dimensional embedding vector."""
        aligned_face = self.recognizer.alignCrop(image, raw_face)
        feature = self.recognizer.feature(aligned_face)
        # Normalize feature vector
        norm_feature = feature / (np.linalg.norm(feature) + 1e-10)
        return norm_feature.flatten()

    def compute_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Compute cosine similarity score between two normalized embeddings."""
        v1 = embedding1.flatten()
        v2 = embedding2.flatten()
        dot_product = np.dot(v1, v2)
        norm_product = (np.linalg.norm(v1) * np.linalg.norm(v2)) + 1e-10
        cosine_sim = float(dot_product / norm_product)
        return cosine_sim

    def match_face(
        self,
        query_embedding: np.ndarray,
        known_database: List[Dict[str, Any]],
    ) -> Tuple[Optional[Dict[str, Any]], float]:
        """
        Compare query embedding against registered faces in database.
        Returns (best_match_dict, similarity_score).
        If score < cosine_threshold, returns (None, score).
        """
        if not known_database:
            return None, 0.0

        best_score = -1.0
        best_match = None

        for person in known_database:
            known_emb = person.get("embedding")
            if known_emb is None:
                continue
            if not isinstance(known_emb, np.ndarray):
                known_emb = np.array(known_emb, dtype=np.float32)

            score = self.compute_similarity(query_embedding, known_emb)
            if score > best_score:
                best_score = score
                best_match = person

        if best_score >= self.cosine_threshold:
            return best_match, round(best_score, 4)
        return None, round(max(0.0, best_score), 4)
