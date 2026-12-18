"""Custom Dataset Loader for Computer Vision."""
import os
import cv2
import torch
from torch.utils.data import Dataset


class VisionDataset(Dataset):
    """Generic Computer Vision Dataset supporting Image-Label pairs."""

    def __init__(self, image_dir: str, annotation_file: str = None, transform=None):
        self.image_dir = image_dir
        self.transform = transform
        self.image_files = [
            f for f in os.listdir(image_dir) if f.lower().endswith((".jpg", ".jpeg", ".png"))
        ] if os.path.exists(image_dir) else []

    def __len__(self) -> int:
        return len(self.image_files)

    def __getitem__(self, idx: int):
        img_name = self.image_files[idx]
        img_path = os.path.join(self.image_dir, img_name)
        image = cv2.imread(img_path)
        if image is None:
            raise FileNotFoundError(f"Image not found at {img_path}")
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        if self.transform:
            augmented = self.transform(image=image)
            image = augmented["image"]

        # Dummy target representation for template purposes
        target = {"image_name": img_name}
        return image, target
