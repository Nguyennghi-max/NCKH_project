"""Startup Script for NCKH Vision AI Local Web Application."""
import os
import sys
import time
import webbrowser
import threading
import uvicorn

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

def open_browser():
    """Wait for server to start, then open user's default browser."""
    time.sleep(1.8)
    print("\n[Browser] Dang tu dong mo trinh duyet tai http://localhost:8000 ...")
    webbrowser.open("http://localhost:8000")

def main():
    print("=" * 70)
    print("   HE THONG NHAN DIEN KHUON MAT & DIEU KHIEN HUONG (NCKH VISION AI)   ")
    print("=" * 70)
    print(f"[*] Thu muc lam viec: {BASE_DIR}")
    print("[*] May chu web: FastAPI + Uvicorn")
    print("[*] Mo hinh AI: OpenCV YuNet (Detection) + SFace (Recognition 128D)")
    print("[*] Dia chi truy cap: http://localhost:8000")
    print("=" * 70)

    # Launch browser in a background thread
    threading.Thread(target=open_browser, daemon=True).start()

    # Run Uvicorn server
    uvicorn.run(
        "src.server.app:app",
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=False,
    )

if __name__ == "__main__":
    main()
