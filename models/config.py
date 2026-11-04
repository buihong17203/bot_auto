import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Binaries & Tools Paths inside models/bin
ADB_DIR = os.path.join(BASE_DIR, "bin", "adb")
ADB_EXE = os.path.join(ADB_DIR, "adb.exe")

SCRCPY_DIR = os.path.join(BASE_DIR, "bin", "scrcpy")
SCRCPY_SERVER_JAR = os.path.join(SCRCPY_DIR, "scrcpy-server.jar")
if not os.path.exists(SCRCPY_SERVER_JAR):
    SCRCPY_SERVER_JAR = os.path.join(SCRCPY_DIR, "scrcpy-server")

SCRCPY_EXE = os.path.join(SCRCPY_DIR, "scrcpy.exe")

# AI & YOLO Model Paths inside models
DEFAULT_ONNX_MODEL = os.path.join(BASE_DIR, "yolo11n.onnx")

CLASSES_YAML = os.path.join(BASE_DIR, "classes.yaml")
