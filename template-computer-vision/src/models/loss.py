"""Custom and Standard Loss Functions for Vision Tasks."""
import torch
import torch.nn as nn
import torch.nn.functional as F


class DetectionLoss(nn.Module):
    """Combined Classification and BBox Regression Loss."""

    def __init__(self, cls_weight: float = 1.0, box_weight: float = 2.0):
        super().__init__()
        self.cls_weight = cls_weight
        self.box_weight = box_weight
        self.cls_loss_fn = nn.CrossEntropyLoss()
        self.box_loss_fn = nn.SmoothL1Loss()

    def forward(self, preds: dict, targets: dict) -> torch.Tensor:
        loss_cls = self.cls_loss_fn(preds["classes"], targets["classes"])
        loss_box = self.box_loss_fn(preds["boxes"], targets["boxes"])
        return self.cls_weight * loss_cls + self.box_weight * loss_box
