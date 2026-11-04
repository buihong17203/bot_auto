"""
Module Scrcpy Stream: Nhan luong video Frame rate cao (30-60 FPS) qua Socket.
Tuong thich tai lieu: TOOLS_LIBS_FUNCTIONS.md (Phan 4)
"""

import socket
import struct
import threading
import time
import cv2
import numpy as np

class ScrcpyStream:
    def __init__(self, ip: str = "127.0.0.1", port: int = 12345):
        self.ip = ip
        self.port = port
        self.sock = None
        self.running = False
        self.current_frame = None
        self.lock = threading.Lock()
        self._thread = None

    def connect(self, timeout: float = 5.0) -> bool:
        """Ket noi vao Port forward cua scrcpy-server"""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(timeout)
            self.sock.connect((self.ip, self.port))
            self.running = True
            return True
        except Exception:
            self.sock = None
            return False

    def start_receiving(self):
        """Khoi chay luong doc khung hinh ngam"""
        if self.sock and not self.running:
            self.running = True
        self._thread = threading.Thread(target=self._recv_loop, daemon=True)
        self._thread.start()

    def _recv_loop(self):
        while self.running and self.sock:
            try:
                # Doc kich thuoc goi tin
                header = self.sock.recv(4)
                if not header or len(header) < 4:
                    break
                size = struct.unpack(">I", header)[0]
                data = bytearray()
                while len(data) < size:
                    packet = self.sock.recv(size - len(data))
                    if not packet:
                        break
                    data.extend(packet)

                if len(data) == size:
                    img_np = np.frombuffer(data, dtype=np.uint8)
                    frame = cv2.imdecode(img_np, cv2.IMREAD_COLOR)
                    if frame is not None:
                        with self.lock:
                            self.current_frame = frame
            except Exception:
                break
        self.running = False

    def get_latest_frame(self) -> np.ndarray:
        """Lay khung hinh moi nhat khong bi delay"""
        with self.lock:
            if self.current_frame is not None:
                return self.current_frame.copy()
            return None

    def close(self):
        self.running = False
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None
