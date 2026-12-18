"""Modular Object Detection / Feature Extraction Architecture."""
import torch
import torch.nn as nn


class SimpleVisionDetector(nn.Module):
    """Modular Vision Backbone and Detection Head."""

    def __init__(self, num_classes: int = 3, in_channels: int = 3):
        super().__init__()
        self.num_classes = num_classes

        # Feature Extractor Backbone
        self.backbone = nn.Sequential(
            nn.Conv2d(in_channels, 32, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.Conv2d(32, 64, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.Conv2d(64, 128, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((1, 1)),
        )

        # Classification & Bounding Box regression heads
        self.cls_head = nn.Linear(128, num_classes)
        self.bbox_head = nn.Linear(128, 4)

    def forward(self, x: torch.Tensor):
        features = self.backbone(x)
        features = torch.flatten(features, 1)
        classes = self.cls_head(features)
        boxes = self.bbox_head(features)
        return {"classes": classes, "boxes": boxes}
