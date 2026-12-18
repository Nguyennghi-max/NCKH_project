"""Evaluation and Metrics Computation Pipeline."""
import torch


def evaluate_model(model, val_loader, device):
    model.eval()
    with torch.no_grad():
        for images, targets in val_loader:
            images = images.to(device)
            preds = model(images)
            # Evaluate metrics here
    print("Evaluation completed.")
