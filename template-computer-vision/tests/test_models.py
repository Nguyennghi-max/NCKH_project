"""Unit tests for model forward pass and gradient flow."""
import torch
from src.models.detector import SimpleVisionDetector
from src.models.loss import DetectionLoss


def test_detector_forward():
    model = SimpleVisionDetector(num_classes=3)
    dummy_input = torch.randn(2, 3, 128, 128)
    outputs = model(dummy_input)

    assert "classes" in outputs
    assert "boxes" in outputs
    assert outputs["classes"].shape == (2, 3)
    assert outputs["boxes"].shape == (2, 4)


def test_detector_backward():
    model = SimpleVisionDetector(num_classes=3)
    criterion = DetectionLoss()
    dummy_input = torch.randn(2, 3, 128, 128)
    preds = model(dummy_input)

    targets = {
        "classes": torch.tensor([0, 2], dtype=torch.long),
        "boxes": torch.randn(2, 4),
    }

    loss = criterion(preds, targets)
    assert not torch.isnan(loss), "Loss cannot be NaN"
    loss.backward()
