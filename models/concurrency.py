"""
Module Concurrency: Da tien trinh (Multiprocessing), Quan ly luong va bat dong bo (Asyncio).
Tuong thich tai lieu: TOOLS_LIBS_FUNCTIONS.md (Phan 6)
"""

import asyncio
import multiprocessing
import threading
import time

class ProcessSafeQueue:
    """Hang doi an toan truyen du lieu giua cac Worker va giao dien GUI"""
    def __init__(self):
        self.queue = multiprocessing.Queue()

    def put(self, item):
        self.queue.put(item)

    def get(self, block: bool = False, timeout: float = None):
        try:
            return self.queue.get(block=block, timeout=timeout)
        except Exception:
            return None

    def empty(self) -> bool:
        return self.queue.empty()


class BaseDeviceWorker(multiprocessing.Process):
    """
    Tien trinh worker chay doc lap cho tung thiet bi (May ao 1, May ao 2, Dien thoai that).
    Giai phong GIL cua Python, tan dung toi da tat ca CPU core.
    """
    def __init__(self, device_id: str, log_queue: ProcessSafeQueue = None):
        super().__init__()
        self.device_id = device_id
        self.log_queue = log_queue
        self._stop_event = multiprocessing.Event()

    def stop(self):
        self._stop_event.set()

    def is_stopped(self) -> bool:
        return self._stop_event.is_set()

    def log(self, message: str):
        if self.log_queue:
            self.log_queue.put({"device_id": self.device_id, "log": message, "timestamp": time.time()})
        else:
            print(f"[{self.device_id}] {message}")

    def run(self):
        """Override ham nay de thuc hien vong lap bot tren thiet bi"""
        self.log(f"Worker khoi dong tren thiet bi {self.device_id}")
        while not self.is_stopped():
            time.sleep(1)


async def async_sleep(delay: float):
    """Tam dung bat dong bo khong block event loop cua app"""
    await asyncio.sleep(delay)
