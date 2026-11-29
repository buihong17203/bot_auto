"""
Unified models package for AutoBot MultiDevice.
Chua day du tat ca cong cu, thu vien va ham tu tai lieu TOOLS_LIBS_FUNCTIONS.md.

Khi dung chi can goi:
    import models
    # hoac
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
        async_sleep,
        ModernApp,
        DeviceScrollableFrame,
        ADB_EXE,
        SCRCPY_SERVER_JAR,
        DEFAULT_ONNX_MODEL
    )
"""

from .config import (
    BASE_DIR,
    ADB_DIR,
    ADB_EXE,
    SCRCPY_DIR,
    SCRCPY_SERVER_JAR,
    SCRCPY_EXE,
    DEFAULT_ONNX_MODEL,
    CLASSES_YAML
)

from .memory import (
    MemoryManager,
    PROCESS_ALL_ACCESS,
    MEM_COMMIT,
    PAGE_READWRITE,
    PAGE_EXECUTE_READWRITE
)

from .vision import YOLODetector
from .hybrid_controller import HybridEngine, MemoryFrameCapture, MemoryStateWatcher
from .adb import ADBManager
from .stream import ScrcpyStream
from .network import (
    RemoteWebSocketServer,
    RemoteWebSocketClient,
    HTTPClient
)
from .concurrency import (
    BaseDeviceWorker,
    ProcessSafeQueue,
    async_sleep
)
from .gui import (
    ModernApp,
    DeviceScrollableFrame
)

# Convenience factory functions
def get_detector(model_path: str = None, conf_threshold: float = 0.4) -> YOLODetector:
    """Khoi tao nhanh bo nhan dien YOLO ONNX"""
    return YOLODetector(model_path=model_path, conf_threshold=conf_threshold)

def get_adb(host: str = "127.0.0.1", port: int = 5037) -> ADBManager:
    """Khoi tao nhanh quan ly ADB su dung binary noi bo"""
    return ADBManager(host=host, port=port)

def get_memory(process_name: str = None, pid: int = None) -> MemoryManager:
    """Khoi tao nhanh bo can thiep RAM"""
    return MemoryManager(process_name=process_name, pid=pid)

def get_stream(ip: str = "127.0.0.1", port: int = 12345) -> ScrcpyStream:
    """Khoi tao nhanh luong video Scrcpy"""
    return ScrcpyStream(ip=ip, port=port)

__all__ = [
    "BASE_DIR",
    "ADB_DIR",
    "ADB_EXE",
    "SCRCPY_DIR",
    "SCRCPY_SERVER_JAR",
    "SCRCPY_EXE",
    "DEFAULT_ONNX_MODEL",
    "CLASSES_YAML",
    "MemoryManager",
    "YOLODetector",
    "ADBManager",
    "ScrcpyStream",
    "RemoteWebSocketServer",
    "RemoteWebSocketClient",
    "HTTPClient",
    "BaseDeviceWorker",
    "ProcessSafeQueue",
    "async_sleep",
    "ModernApp",
    "DeviceScrollableFrame",
    "get_detector",
    "get_adb",
    "get_memory",
    "get_stream"
]
