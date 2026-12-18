# Hướng Dẫn Triển Khai (Deployment Guide)

## 1. Phần Cứng Mục Tiêu (Target Hardware)
- **Môi trường Server**: NVIDIA Tensor Core GPUs (T4, A10, RTX 3090/4090).
- **Môi trường Edge (nếu có)**: NVIDIA Jetson Orin Nano / AGX Orin.

## 2. Runtime & Frameworks
- **Inference Engine**: TensorRT 10.x hoặc ONNX Runtime GPU 1.18+.
- **Containerization**: Docker với base image `nvcr.io/nvidia/tensorrt:24.05-py3`.

## 3. Quy Trình Export Mô Hình
```bash
# Xuất từ PyTorch sang ONNX
python src/pipelines/export.py --weights checkpoints/best.pt --format onnx --imgsz 640 --half

# Build TensorRT engine (ví dụ trên máy target)
trtexec --onnx=checkpoints/best.onnx --saveEngine=checkpoints/best.engine --fp16
```

## 4. API Specification
- Endpoint: `POST /v1/vision/detect`
- Request: `multipart/form-data` chứa file ảnh hoặc JSON Base64.
- Response:
```json
{
  "detections": [
    {
      "class_id": 0,
      "class_name": "person",
      "confidence": 0.942,
      "bbox": [120.5, 84.0, 310.2, 450.8]
    }
  ],
  "inference_time_ms": 14.8
}
```
