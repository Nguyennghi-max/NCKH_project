"""Face Database Management for Local User Profiles and Embeddings Storage."""
import os
import json
import uuid
import time
from typing import List, Dict, Any, Optional
import cv2
import numpy as np


class FaceDatabase:
    """Manages registered user profiles, embeddings, and avatar photos."""

    def __init__(
        self,
        db_path: str = "data/faces_db.json",
        avatars_dir: str = "data/avatars",
    ):
        self.db_path = db_path
        self.avatars_dir = avatars_dir
        self.users: List[Dict[str, Any]] = []

        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        os.makedirs(self.avatars_dir, exist_ok=True)
        self.load()

    def load(self):
        """Load registered profiles from JSON storage."""
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.users = data.get("users", [])
            except Exception as e:
                print(f"[FaceDatabase] Error loading {self.db_path}: {e}")
                self.users = []
        else:
            self.users = []
            self.save()

    def save(self):
        """Save registered profiles to JSON file."""
        try:
            with open(self.db_path, "w", encoding="utf-8") as f:
                json.dump({"users": self.users}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[FaceDatabase] Error saving {self.db_path}: {e}")

    def get_all(self) -> List[Dict[str, Any]]:
        """Return list of all registered users."""
        return self.users

    def get_matching_pool(self) -> List[Dict[str, Any]]:
        """Return list of users formatted for matching (numpy embeddings)."""
        pool = []
        for u in self.users:
            emb = u.get("embedding")
            if emb:
                pool.append({
                    "id": u["id"],
                    "name": u.get("name", "Unknown"),
                    "code": u.get("code", ""),
                    "role": u.get("role", "Thành viên"),
                    "department": u.get("department", "NCKH"),
                    "notes": u.get("notes", ""),
                    "avatar": u.get("avatar", ""),
                    "embedding": np.array(emb, dtype=np.float32),
                })
        return pool

    def register_user(
        self,
        name: str,
        code: str,
        role: str,
        department: str,
        embedding: np.ndarray,
        face_crop_image: Optional[np.ndarray] = None,
        notes: str = "",
    ) -> Dict[str, Any]:
        """Register a new user profile with face embedding and avatar snapshot."""
        user_id = f"USR-{uuid.uuid4().hex[:8].upper()}"
        avatar_rel_path = ""

        if face_crop_image is not None and face_crop_image.size > 0:
            avatar_filename = f"{user_id}.jpg"
            avatar_abs_path = os.path.join(self.avatars_dir, avatar_filename)
            cv2.imwrite(avatar_abs_path, face_crop_image)
            avatar_rel_path = f"/avatars/{avatar_filename}"

        user_entry = {
            "id": user_id,
            "name": name.strip(),
            "code": code.strip(),
            "role": role.strip() or "Thành viên NCKH",
            "department": department.strip() or "Bộ môn Kỹ thuật",
            "notes": notes.strip(),
            "avatar": avatar_rel_path,
            "embedding": embedding.tolist() if isinstance(embedding, np.ndarray) else list(embedding),
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }

        self.users.append(user_entry)
        self.save()
        return user_entry

    def auto_register(
        self,
        embedding: np.ndarray,
        face_crop_image: Optional[np.ndarray] = None,
        name: Optional[str] = None,
        code: Optional[str] = None,
        role: Optional[str] = None,
        department: Optional[str] = None,
        notes: str = "",
    ) -> Dict[str, Any]:
        """Auto register a newly detected unknown face with auto-generated metadata."""
        member_idx = len(self.users) + 1
        final_name = name.strip() if name and name.strip() else f"Thành viên #{member_idx:02d}"
        final_code = code.strip() if code and code.strip() else f"TV-{member_idx:03d}"
        final_role = role.strip() if role and role.strip() else "Thành viên NCKH"
        final_department = department.strip() if department and department.strip() else "NCKH Vision Lab"
        final_notes = notes.strip() if notes else f"Tự động ghi nhận lúc {time.strftime('%H:%M:%S %d/%m/%Y')}"

        return self.register_user(
            name=final_name,
            code=final_code,
            role=final_role,
            department=final_department,
            embedding=embedding,
            face_crop_image=face_crop_image,
            notes=final_notes,
        )

    def update_user(self, user_id: str, **kwargs) -> Optional[Dict[str, Any]]:
        """Update fields (name, code, role, department, notes) of an existing user."""
        for u in self.users:
            if u.get("id") == user_id:
                if "name" in kwargs and kwargs["name"] is not None:
                    u["name"] = str(kwargs["name"]).strip()
                if "code" in kwargs and kwargs["code"] is not None:
                    u["code"] = str(kwargs["code"]).strip()
                if "role" in kwargs and kwargs["role"] is not None:
                    u["role"] = str(kwargs["role"]).strip()
                if "department" in kwargs and kwargs["department"] is not None:
                    u["department"] = str(kwargs["department"]).strip()
                if "notes" in kwargs and kwargs["notes"] is not None:
                    u["notes"] = str(kwargs["notes"]).strip()
                u["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                self.save()
                return u
        return None

    def delete_user(self, user_id: str) -> bool:
        """Remove a user by ID and delete their avatar file."""
        user_to_remove = next((u for u in self.users if u.get("id") == user_id), None)

        if user_to_remove:
            avatar = user_to_remove.get("avatar", "")
            if avatar and avatar.startswith("/avatars/"):
                avatar_file = os.path.join(self.avatars_dir, os.path.basename(avatar))
                if os.path.exists(avatar_file):
                    try:
                        os.remove(avatar_file)
                    except OSError:
                        pass

            self.users = [u for u in self.users if u.get("id") != user_id]
            self.save()
            return True
        return False

    def delete_users(self, user_ids: List[str]) -> int:
        """Batch delete multiple users by ID list."""
        deleted_count = 0
        for uid in user_ids:
            if self.delete_user(uid):
                deleted_count += 1
        return deleted_count

    def clear_all(self) -> int:
        """Remove all users and clear all avatar files."""
        total_users = len(self.users)
        self.users = []
        self.save()

        # Clean avatar images
        if os.path.exists(self.avatars_dir):
            for fname in os.listdir(self.avatars_dir):
                if fname.lower().endswith((".jpg", ".jpeg", ".png")):
                    fpath = os.path.join(self.avatars_dir, fname)
                    try:
                        os.remove(fpath)
                    except OSError:
                        pass
        return total_users

    def cleanup_invalid(self) -> Dict[str, Any]:
        """Clean up invalid records, fix missing avatar paths, and remove corrupted embeddings."""
        cleaned_users = []
        removed_count = 0
        fixed_avatars = 0

        for u in self.users:
            emb = u.get("embedding")
            if not emb or not isinstance(emb, (list, np.ndarray)) or len(emb) != 128:
                removed_count += 1
                continue

            # Check avatar file existence
            avatar = u.get("avatar", "")
            if avatar and avatar.startswith("/avatars/"):
                avatar_file = os.path.join(self.avatars_dir, os.path.basename(avatar))
                if not os.path.exists(avatar_file):
                    # Avatar file doesn't exist, clear avatar link to avoid 404
                    u["avatar"] = ""
                    fixed_avatars += 1

            cleaned_users.append(u)

        self.users = cleaned_users
        self.save()
        return {
            "removed_count": removed_count,
            "fixed_avatars": fixed_avatars,
            "total_remaining": len(self.users),
        }
