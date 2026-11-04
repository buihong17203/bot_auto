"""
Kiem tra goi truc tiep tat ca cong cu va thu vien tu package models.
"""

import os
import sys

# Dam bao thu muc goc cua project luon nam trong sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import tat ca moi thu truc tiep tu package models
from models import (
    YOLODetector,
    ADBManager,
    MemoryManager,
    ScrcpyStream,
    RemoteWebSocketServer,
    RemoteWebSocketClient,
    HTTPClient,
    BaseDeviceWorker,
    ProcessSafeQueue,
    ModernApp,
    DeviceScrollableFrame,
    ADB_EXE,
    SCRCPY_SERVER_JAR,
    DEFAULT_ONNX_MODEL,
    get_detector,
    get_adb,
    get_memory,
    get_stream
)

def test_models():
    print("=" * 65)
    print("KIEM TRA GOI TRUC TIEP TU PACKAGE 'models'")
    print("=" * 65)

    # 1. Kiem tra Binary Paths tu models
    print(f"[1] ADB Path noi bo: {ADB_EXE}")
    assert os.path.exists(ADB_EXE), "Khong tim thay ADB"
    print(f"[2] Scrcpy Server Path noi bo: {SCRCPY_SERVER_JAR}")
    assert os.path.exists(SCRCPY_SERVER_JAR), "Khong tim thay Scrcpy"
    print(f"[3] Model ONNX mac dinh: {DEFAULT_ONNX_MODEL}")
    assert os.path.exists(DEFAULT_ONNX_MODEL), "Khong tim thay Model ONNX"

    # 2. Goi YOLODetector truc tiep
    print("\n--- Khoi tao YOLODetector tu models ---")
    detector = get_detector()
    print(f"[OK] Detector khoi tao thanh cong voi model: {detector.model_path}")
    print(f"     So luong classes: {len(detector.classes)}")

    # 3. Goi ADBManager truc tiep
    print("\n--- Khoi tao ADBManager tu models ---")
    adb = get_adb()
    devices = adb.get_devices()
    print(f"[OK] ADBManager khoi tao thanh cong, danh sach thiet bi: {devices}")

    # 4. Goi MemoryManager truc tiep
    print("\n--- Khoi tao MemoryManager tu models ---")
    mem = get_memory()
    print(f"[OK] MemoryManager khoi tao san sang can thiep RAM")

    # 5. Goi ScrcpyStream truc tiep
    print("\n--- Khoi tao ScrcpyStream tu models ---")
    stream = get_stream()
    print(f"[OK] ScrcpyStream khoi tao san sang ket noi stream")

    # 6. Goi Network & Remote tu models
    print("\n--- Khoi tao Network / WebSocket tu models ---")
    ws_client = RemoteWebSocketClient("ws://127.0.0.1:8765")
    print(f"[OK] WebSocket Client khoi tao thanh cong: {ws_client.uri}")

    # 7. Goi Concurrency tu models
    print("\n--- Khoi tao Concurrency Worker tu models ---")
    queue = ProcessSafeQueue()
    worker = BaseDeviceWorker("test_device_01", log_queue=queue)
    print(f"[OK] BaseDeviceWorker khoi tao cho thiet bi: {worker.device_id}")

    # 8. Goi GUI tu models
    print("\n--- Khoi tao CustomTkinter GUI tu models ---")
    app = ModernApp(title="AutoBot Test")
    frame = DeviceScrollableFrame(app)
    card = frame.add_device_card("emulator-5554")
    app.update()  # test render khong gay crash
    app.destroy()
    print(f"[OK] CustomTkinter GUI khoi tao va render thanh cong")

    print("\n" + "=" * 65)
    print("HOAN TAT: TAT CA CONG CU & THU VIEN HOAT DONG HOAN HAO KHI GOI TU 'models'!")
    print("=" * 65)

if __name__ == "__main__":
    test_models()
