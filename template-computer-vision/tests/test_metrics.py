"""Unit tests for metrics calculation."""
import torch
from src.utils.metrics import calculate_iou


def test_calculate_iou_exact_match():
    box1 = torch.tensor([0, 0, 10, 10])
    box2 = torch.tensor([0, 0, 10, 10])
    iou = calculate_iou(box1, box2)
    assert abs(iou - 1.0) < 1e-5, f"Expected 1.0, got {iou}"


def test_calculate_iou_no_overlap():
    box1 = torch.tensor([0, 0, 10, 10])
    box2 = torch.tensor([20, 20, 30, 30])
    iou = calculate_iou(box1, box2)
    assert iou == 0.0, f"Expected 0.0, got {iou}"
