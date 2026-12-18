"""CLI Script to batch import frontal face photos into the NCKH SMART HUB dataset.
Usage:
    python tools/import_dataset.py [--dir dataset]

Naming convention for photos in dataset folder:
    - [employee_code]_[full_name].jpg  (e.g., NV-202601_NguyenVanNghi.jpg)
    - [employee_code].jpg              (e.g., NV-202601.jpg)
    - [full_name].jpg                  (e.g., NguyenVanNghi.jpg)
"""
import os
import sys
import argparse

# Add project root to sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.models.face_engine import FaceEngine
from src.services.user_service import UserService

# Force UTF-8 on Windows terminal
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def main():
    parser = argparse.ArgumentParser(description="Batch import frontal face photos into NCKH Vision AI Dataset")
    parser.add_argument("--dir", default=os.path.join(BASE_DIR, "dataset"), help="Path to photos directory")
    args = parser.parse_args()

    dataset_path = os.path.abspath(args.dir)
    print(f"\n============================================================")
    print(f"  NCKH SMART HUB - IMPORT BỘ DỮ LIỆU ẢNH CHỤP CHÍNH DIỆN")
    print(f"============================================================")
    print(f"[*] Đang quét thư mục: {dataset_path}")

    if not os.path.exists(dataset_path):
        os.makedirs(dataset_path, exist_ok=True)
        print(f"[!] Thư mục chưa có dữ liệu. Đã tự động tạo: {dataset_path}")
        print(f"    Hãy đặt các tệp ảnh chân dung (.jpg, .png) vào thư mục này rồi chạy lại lệnh.")
        return

    print("[*] Đang khởi tạo AI Face Engine (OpenCV YuNet + SFace)...")
    engine = FaceEngine(
        detector_path=os.path.join(BASE_DIR, "models_cache", "face_detection_yunet_2023mar.onnx"),
        recognizer_path=os.path.join(BASE_DIR, "models_cache", "face_recognition_sface_2021dec.onnx"),
    )

    print("[*] Đang xử lý các tệp ảnh...")
    results = UserService.batch_import_dataset_folder(dataset_path, engine)

    print(f"\n------------------- KẾT QUẢ IMPORT -------------------")
    print(f"Tổng số tệp ảnh tìm thấy : {results['total_files']}")
    print(f"Đăng ký thành công       : {results['enrolled']}")
    print(f"Lỗi / Thất bại           : {results['failed']}")

    for item in results.get("details", []):
        if item.get("status") == "success":
            print(f"  [✓] {item['file']} -> {item['full_name']} ({item['employee_code']}) | Độ tin cậy: {item.get('confidence')}%")
        else:
            print(f"  [✗] {item['file']} -> Lỗi: {item.get('error')}")

    print(f"============================================================\n")


if __name__ == "__main__":
    main()
