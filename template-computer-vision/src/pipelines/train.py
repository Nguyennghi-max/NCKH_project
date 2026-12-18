"""Training Pipeline Script."""
import argparse
import torch
from src.models.detector import SimpleVisionDetector
from src.models.loss import DetectionLoss


def train_one_epoch(model, dataloader, optimizer, criterion, device):
    model.train()
    total_loss = 0.0
    for images, targets in dataloader:
        images = images.to(device)
        targets = {k: v.to(device) for k, v in targets.items()}

        optimizer.zero_grad()
        preds = model(images)
        loss = criterion(preds, targets)
        loss.backward()
        optimizer.step()
        total_loss += loss.item()
    return total_loss / max(len(dataloader), 1)


def main():
    parser = argparse.ArgumentParser(description="Train Computer Vision Model")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=1e-3)
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Training on device: {device}")
    model = SimpleVisionDetector(num_classes=3).to(device)
    print("Model initialized successfully.")


if __name__ == "__main__":
    main()
