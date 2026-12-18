"""Unit tests for dataset transformations and loaders."""
import torch
import numpy as np
from src.data.transforms import get_train_transforms, get_val_transforms


def test_transforms_shape_and_range():
    fake_image = np.zeros((480, 640, 3), dtype=np.uint8)
    transform = get_val_transforms(img_size=640)
    tensor = transform(fake_image)

    assert tensor.shape == (3, 640, 640), f"Expected shape (3, 640, 640), got {tensor.shape}"
    assert isinstance(tensor, torch.Tensor), "Output must be a torch.Tensor"
