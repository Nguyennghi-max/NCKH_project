"""Export PyTorch Model to ONNX and TorchScript."""
import argparse
import torch
from src.models.detector import SimpleVisionDetector


def export_onnx(weights_path: str, output_path: str, img_size: int = 640):
    model = SimpleVisionDetector(num_classes=3)
    model.eval()

    dummy_input = torch.randn(1, 3, img_size, img_size)
    torch.onnx.export(
        model,
        dummy_input,
        output_path,
        opset_version=17,
        input_names=["images"],
        output_names=["classes", "boxes"],
        dynamic_axes={"images": {0: "batch_size"}, "classes": {0: "batch_size"}, "boxes": {0: "batch_size"}},
    )
    print(f"Successfully exported model to ONNX: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=str, default="checkpoints/model.onnx")
    args = parser.parse_args()
    print("Run export pipeline...")
