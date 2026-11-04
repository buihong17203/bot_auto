"""
Module ADB Controller & Device Manager.
Tuong thich tai lieu: TOOLS_LIBS_FUNCTIONS.md (Phan 4)
"""

import os
import subprocess
import cv2
import numpy as np
from ppadb.client import Client as AdbClient
from .config import ADB_EXE, SCRCPY_SERVER_JAR

class ADBManager:
    def __init__(self, host: str = "127.0.0.1", port: int = 5037, auto_start_server: bool = True):
        self.host = host
        self.port = port
        self.adb_path = ADB_EXE
        
        if auto_start_server:
            self.ensure_server_running()

        self.client = AdbClient(host=self.host, port=self.port)

    def ensure_server_running(self):
        """Khoi dong ADB Server ngam bang binary noi bo neu chua chay"""
        try:
            if os.path.exists(self.adb_path):
                subprocess.run([self.adb_path, "start-server"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

    def get_devices(self):
        """Tra ve danh sach cac thiet bi Android dang ket noi"""
        try:
            return self.client.devices()
        except Exception:
            return []

    def get_device(self, serial: str):
        """Lay mot thiet bi theo serial/ip:port"""
        try:
            return self.client.device(serial)
        except Exception:
            return None

    def connect_remote(self, host: str, port: int = 5555) -> bool:
        """Ket noi Wireless ADB qua IP mang noi bo hoac IP Tailscale"""
        try:
            result = self.client.remote_connect(host, port)
            return bool(result)
        except Exception:
            return False

    def tap(self, device, x: int, y: int):
        """Gui thao tac cham (Touch/Click) vao toa do (X, Y)"""
        device.input_tap(int(x), int(y))

    def swipe(self, device, x1: int, y1: int, x2: int, y2: int, duration: int = 300):
        """Vuot man hinh tu (X1, Y1) toi (X2, Y2) trong khoang duration (ms)"""
        device.input_swipe(int(x1), int(y1), int(x2), int(y2), int(duration))

    def keyevent(self, device, keycode: int):
        """Nhan phim cung hoac phim he thong (Home: 3, Back: 4, Power: 26)"""
        device.input_keyevent(int(keycode))

    def back(self, device):
        """Bam nut Back he thong"""
        self.keyevent(device, 4)

    def home(self, device):
        """Bam nut Home he thong"""
        self.keyevent(device, 3)

    def shell(self, device, command: str) -> str:
        """Thuc thi lenh Linux Shell truc tiep tren thiet bi"""
        return device.shell(command)

    def take_screenshot(self, device) -> np.ndarray:
        """Chup anh man hinh nhanh qua ADB Screencap va giai ma ra OpenCV image"""
        raw = device.screencap()
        image_np = np.frombuffer(raw, dtype=np.uint8)
        image = cv2.imdecode(image_np, cv2.IMREAD_COLOR)
        return image

    def push_scrcpy_server(self, device, remote_path: str = "/data/local/tmp/scrcpy-server.jar") -> bool:
        """Day file scrcpy-server len thiet bi de chuan bi khoi chay stream"""
        if os.path.exists(SCRCPY_SERVER_JAR):
            device.push(SCRCPY_SERVER_JAR, remote_path)
            return True
        return False
