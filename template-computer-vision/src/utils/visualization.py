"""Visualizing Bounding Boxes and Predictions."""
import cv2
import numpy as np


def draw_bounding_boxes(image: np.ndarray, boxes: list, labels: list, colors: list = None) -> np.ndarray:
    """Overlay bounding boxes and class labels onto an image."""
    img_out = image.copy()
    for box, label in zip(boxes, labels):
        x1, y1, x2, y2 = map(int, box)
        cv2.rectangle(img_out, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(img_out, str(label), (x1, max(y1 - 10, 15)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    return img_out
