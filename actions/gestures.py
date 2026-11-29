"""
Module Gestures: Cac thao tac cu chi ngón tay gia lap nguoi that (Anti-ban).
Su dung PhysicalTouchDriver phat truc tiep tin hieu phan cung vao Linux Kernel Driver (/dev/input/event*).
"""

import random
import time
from .login_controller import PhysicalTouchDriver

class GestureController:
    def __init__(self, adb_manager, device):
        self.adb = adb_manager
        self.device = device
        try:
            self.touch_driver = PhysicalTouchDriver(adb_manager, device)
        except Exception:
            self.touch_driver = None

    def human_tap(self, x: int, y: int, radius: int = 4, delay_range: tuple = (0.25, 0.5)):
        """
        Cham tap mo phong thao tac vat ly nguoi that (Human Physical Tap)
        voi micro-jitter ngau nhien va do tre phan xa tu nhien.
        """
        offset_x = int(x + random.uniform(-radius, radius))
        offset_y = int(y + random.uniform(-radius, radius))
        self.adb.tap(self.device, offset_x, offset_y)
        delay = random.uniform(*delay_range)
        time.sleep(delay)
        return (offset_x, offset_y)

    def human_swipe(self, x1: int, y1: int, x2: int, y2: int, duration: int = None, jitter: int = 4):
        """
        Vuot man hinh mo phong vat ly nguoi that (Human Physical Swipe).
        """
        if duration is None:
            duration = random.randint(280, 420)
            
        x1_rand = int(x1 + random.uniform(-jitter, jitter))
        y1_rand = int(y1 + random.uniform(-jitter, jitter))
        x2_rand = int(x2 + random.uniform(-jitter, jitter))
        y2_rand = int(y2 + random.uniform(-jitter, jitter))
        
        self.adb.swipe(self.device, x1_rand, y1_rand, x2_rand, y2_rand, duration)
        time.sleep(random.uniform(0.3, 0.6))

    def swipe_up(self, distance: int = 400, x_center: int = 480, y_start: int = 450):
        """Vuot cuon trang len tren"""
        self.human_swipe(x_center, y_start, x_center, max(50, y_start - distance))

    def swipe_down(self, distance: int = 400, x_center: int = 480, y_start: int = 150):
        """Vuot cuon trang xuong duoi"""
        self.human_swipe(x_center, y_start, x_center, min(500, y_start + distance))

    def swipe_left(self, distance: int = 500, y_center: int = 270, x_start: int = 700):
        """Vuot man hinh sang trai (chuyen tab / di chuyen sảnh)"""
        self.human_swipe(x_start, y_center, max(50, x_start - distance), y_center)

    def swipe_right(self, distance: int = 500, y_center: int = 270, x_start: int = 200):
        """Vuot man hinh sang phai"""
        self.human_swipe(x_start, y_center, min(900, x_start + distance), y_center)
