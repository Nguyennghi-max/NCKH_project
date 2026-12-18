"""Unit tests for export validity."""
import torch
from src.models.detector import SimpleVisionDetector


def test_torchscript_traceable():
    model = SimpleVisionDetector(num_classes=3)
    model.eval()
    dummy_input = torch.randn(1, 3, 64, 64)
    traced_model = torch.jit.trace(model, dummy_input)
    out1 = model(dummy_input)
    out2 = traced_model(dummy_input)

    assert torch.allclose(out1["classes"], out2["classes"], atol=1e-5)
    assert torch.allclose(out1["boxes"], out2["boxes"], atol=1e-5)
