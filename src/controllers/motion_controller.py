"""Motion and Direction Controller for Face Tracking and Manual Robot/Camera Navigation."""
import math
import time
from typing import Dict, Any, Tuple, Optional
import cv2
import numpy as np


class MotionController:
    """Computes directional steering commands from face tracking coordinates and handles manual inputs."""

    DIRECTION_STOP = "DỪNG"
    DIRECTION_FORWARD = "TIẾN"
    DIRECTION_BACKWARD = "LÙI"
    DIRECTION_LEFT = "RẼ TRÁI"
    DIRECTION_RIGHT = "RẼ PHẢI"
    DIRECTION_UP = "HƯỚNG LÊN"
    DIRECTION_DOWN = "HƯỚNG XUỐNG"
    DIRECTION_CENTERED = "CHÍNH GIỮA (ĐÃ KHÓA)"

    def __init__(
        self,
        frame_width: int = 640,
        frame_height: int = 480,
        deadband_x: float = 0.16,   # Tolerance zone ratio around center X (-0.16 to 0.16)
        deadband_y: float = 0.18,   # Tolerance zone ratio around center Y (-0.18 to 0.18)
        min_area_ratio: float = 0.035, # Face too far -> Move Forward
        max_area_ratio: float = 0.22,  # Face too close -> Move Backward
    ):
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.center_x = frame_width // 2
        self.center_y = frame_height // 2
        self.deadband_x = deadband_x
        self.deadband_y = deadband_y
        self.min_area_ratio = min_area_ratio
        self.max_area_ratio = max_area_ratio

        # State
        self.mode = "AUTO"  # "AUTO" or "MANUAL"
        self.current_direction = self.DIRECTION_STOP
        self.manual_direction = self.DIRECTION_STOP
        self.speed = 50     # 0 to 100%
        self.offset_x = 0.0 # -1.0 to 1.0
        self.offset_y = 0.0 # -1.0 to 1.0
        self.angle_deg = 0.0
        self.distance_estimate = "VỪA PHẢI"
        self.last_command_time = time.time()
        self.target_locked = False

    def update_frame_size(self, width: int, height: int):
        """Update dimensions when camera stream resolution changes."""
        self.frame_width = width
        self.frame_height = height
        self.center_x = width // 2
        self.center_y = height // 2

    def set_mode(self, mode: str):
        """Switch between AUTO tracking and MANUAL direction control."""
        if mode.upper() in ["AUTO", "MANUAL"]:
            self.mode = mode.upper()

    def set_manual_command(self, command: str, speed: Optional[int] = None):
        """Receive direction command from user interface (Up, Down, Left, Right, Stop)."""
        cmd_map = {
            "FORWARD": self.DIRECTION_FORWARD,
            "UP": self.DIRECTION_FORWARD,
            "BACKWARD": self.DIRECTION_BACKWARD,
            "DOWN": self.DIRECTION_BACKWARD,
            "LEFT": self.DIRECTION_LEFT,
            "RIGHT": self.DIRECTION_RIGHT,
            "STOP": self.DIRECTION_STOP,
        }
        clean_cmd = command.strip().upper()
        self.manual_direction = cmd_map.get(clean_cmd, self.DIRECTION_STOP)
        if self.mode == "MANUAL":
            self.current_direction = self.manual_direction
        if speed is not None:
            self.speed = max(0, min(100, speed))
        self.last_command_time = time.time()

    def compute_tracking(self, face_bbox: Optional[list] = None) -> Dict[str, Any]:
        """
        Analyze face position and calculate directional control guidance.
        face_bbox: [x, y, w, h]
        """
        if self.mode == "MANUAL":
            # In manual mode, manual commands take precedence
            self.current_direction = self.manual_direction
            return self.get_telemetry()

        # In AUTO mode:
        if face_bbox is None:
            self.current_direction = self.DIRECTION_STOP
            self.offset_x = 0.0
            self.offset_y = 0.0
            self.angle_deg = 0.0
            self.distance_estimate = "KHÔNG CÓ MỤC TIÊU"
            self.target_locked = False
            return self.get_telemetry()

        x, y, fw, fh = face_bbox
        face_cx = x + fw / 2.0
        face_cy = y + fh / 2.0
        face_area = fw * fh
        total_frame_area = max(1, self.frame_width * self.frame_height)
        area_ratio = face_area / total_frame_area

        # Calculate normalized offsets from frame center [-1.0, 1.0]
        dx = (face_cx - self.center_x) / (self.frame_width / 2.0)
        dy = (face_cy - self.center_y) / (self.frame_height / 2.0)
        self.offset_x = round(float(dx), 3)
        self.offset_y = round(float(dy), 3)

        # Calculate polar angle in degrees
        angle = math.degrees(math.atan2(dy, dx))
        self.angle_deg = round(angle, 1)

        # Distance estimation
        if area_ratio < self.min_area_ratio:
            self.distance_estimate = "Ở XA"
        elif area_ratio > self.max_area_ratio:
            self.distance_estimate = "Ở GẦN"
        else:
            self.distance_estimate = "TỐI ƯU"

        # Steering decision logic with deadband prioritization
        if abs(dx) > self.deadband_x:
            self.target_locked = False
            if dx < 0:
                self.current_direction = self.DIRECTION_LEFT
            else:
                self.current_direction = self.DIRECTION_RIGHT
        elif area_ratio < self.min_area_ratio:
            self.target_locked = False
            self.current_direction = self.DIRECTION_FORWARD
        elif area_ratio > self.max_area_ratio:
            self.target_locked = False
            self.current_direction = self.DIRECTION_BACKWARD
        elif abs(dy) > self.deadband_y:
            self.target_locked = False
            if dy < 0:
                self.current_direction = self.DIRECTION_UP
            else:
                self.current_direction = self.DIRECTION_DOWN
        else:
            # Face is well within the center deadband and at a good distance
            self.target_locked = True
            self.current_direction = self.DIRECTION_CENTERED

        return self.get_telemetry()

    def get_telemetry(self) -> Dict[str, Any]:
        """Return structured telemetry for API and UI consumers."""
        direction_icons = {
            self.DIRECTION_FORWARD: "⬆️",
            self.DIRECTION_BACKWARD: "⬇️",
            self.DIRECTION_LEFT: "⬅️",
            self.DIRECTION_RIGHT: "➡️",
            self.DIRECTION_UP: "⏫",
            self.DIRECTION_DOWN: "⏬",
            self.DIRECTION_CENTERED: "🎯",
            self.DIRECTION_STOP: "⏹️",
        }
        icon = direction_icons.get(self.current_direction, "📍")
        return {
            "mode": self.mode,
            "direction": self.current_direction,
            "icon": icon,
            "target_locked": self.target_locked,
            "offset_x": self.offset_x,
            "offset_y": self.offset_y,
            "angle_deg": self.angle_deg,
            "distance_estimate": self.distance_estimate,
            "speed": self.speed,
            "timestamp": time.time(),
        }

    def render_hud(self, frame: np.ndarray, face_bbox: Optional[list] = None) -> np.ndarray:
        """Draw intuitive guidance HUD, deadband target reticle, and vector arrow on the frame."""
        h, w = frame.shape[:2]
        cx, cy = w // 2, h // 2

        # Draw Center Target Deadband (Green/Cyan rectangular reticle)
        db_w = int(w * self.deadband_x)
        db_h = int(h * self.deadband_y)
        cv2.rectangle(
            frame,
            (cx - db_w, cy - db_h),
            (cx + db_w, cy + db_h),
            (0, 220, 220),
            1,
            lineType=cv2.LINE_AA,
        )

        # Center Crosshair
        cv2.drawMarker(
            frame,
            (cx, cy),
            (0, 255, 255),
            markerType=cv2.MARKER_CROSS,
            markerSize=20,
            thickness=1,
            line_type=cv2.LINE_AA,
        )

        if face_bbox is not None:
            fx, fy, fw, fh = face_bbox
            fcx = int(fx + fw // 2)
            fcy = int(fy + fh // 2)

            # Draw directional vector line from frame center to target face
            arrow_color = (0, 255, 0) if self.target_locked else (0, 140, 255)
            cv2.arrowedLine(
                frame,
                (cx, cy),
                (fcx, fcy),
                arrow_color,
                2,
                tipLength=0.15,
                line_type=cv2.LINE_AA,
            )

            # Target lock ring
            cv2.circle(frame, (fcx, fcy), 6, arrow_color, -1, lineType=cv2.LINE_AA)

        # Top Direction Badge Overlay
        badge_text = f"HUONG: {self.current_direction} [{self.mode}]"
        cv2.putText(
            frame,
            badge_text,
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 0),
            4,
            cv2.LINE_AA,
        )
        badge_color = (50, 255, 50) if self.target_locked else (0, 220, 255)
        cv2.putText(
            frame,
            badge_text,
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            badge_color,
            2,
            cv2.LINE_AA,
        )

        # Offsets
        offset_text = f"dx: {self.offset_x:+.2f} | dy: {self.offset_y:+.2f} | Dist: {self.distance_estimate}"
        cv2.putText(
            frame,
            offset_text,
            (20, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (220, 220, 220),
            1,
            cv2.LINE_AA,
        )

        return frame
