"""
Module Gestures: Cac thao tac cu chi ngón tay gia lap nguoi that (Anti-ban).
Tao do lech toa do (jitter) va do tre ngau nhien de tranh bi he thong phat hien bot.
"""

import random
import time

class GestureController:
    def __init__(self, adb_manager, device):
        self.adb = adb_manager
        self.device = device

    def human_tap(self, x: int, y: int, radius: int = 6, delay_range: tuple = (0.25, 0.65)):
        """
        Cham (tap) voi do lech ngau nhien xung quanh tam va do tre phan xa nguoi that.
        """
        offset_x = int(x + random.uniform(-radius, radius))
        offset_y = int(y + random.uniform(-radius, radius))
        self.adb.tap(self.device, offset_x, offset_y)
        
        # Delay ngau nhien sau moi lan cham
        delay = random.uniform(*delay_range)
        time.sleep(delay)
        return (offset_x, offset_y)

    def human_swipe(self, x1: int, y1: int, x2: int, y2: int, duration: int = None, jitter: int = 5):
        """
        Vuot man hinh voi thoi gian va diem den co bien thien ngau nhien nhe.
        """
        if duration is None:
            duration = random.randint(280, 480)
            
        x1_rand = int(x1 + random.uniform(-jitter, jitter))
        y1_rand = int(y1 + random.uniform(-jitter, jitter))
        x2_rand = int(x2 + random.uniform(-jitter, jitter))
        y2_rand = int(y2 + random.uniform(-jitter, jitter))
        
        self.adb.swipe(self.device, x1_rand, y1_rand, x2_rand, y2_rand, duration)
        time.sleep(random.uniform(0.3, 0.7))

    def swipe_up(self, distance: int = 400, x_center: int = 640, y_start: int = 800):
        """Vuot cuon trang len tren"""
        self.human_swipe(x_center, y_start, x_center, y_start - distance)

    def swipe_down(self, distance: int = 400, x_center: int = 640, y_start: int = 400):
        """Vuot cuon trang xuong duoi"""
        self.human_swipe(x_center, y_start, x_center, y_start + distance)

    def swipe_left(self, distance: int = 500, y_center: int = 360, x_start: int = 800):
        """Vuot man hinh sang trai (chuyen tab / di chuyen sảnh)"""
        self.human_swipe(x_start, y_center, x_start - distance, y_center)

    def swipe_right(self, distance: int = 500, y_center: int = 360, x_start: int = 300):
        """Vuot man hinh sang phai"""
        self.human_swipe(x_start, y_center, x_start + distance, y_center)
