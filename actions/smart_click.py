"""
Module Smart Click: Nhan dien bang AI (YOLO) va UI Automator XML dump / Template Matching.
"""

import time
import cv2
import numpy as np

class SmartClickController:
    def __init__(self, adb_manager, detector, gesture_controller, device, app_controller=None):
        self.adb = adb_manager
        self.detector = detector
        self.gestures = gesture_controller
        self.device = device
        self.app = app_controller

    def get_screenshot(self) -> np.ndarray:
        """Lay khung hinh hien tai tu thiet bi"""
        return self.adb.take_screenshot(self.device)

    def find_target(self, target_label: str, threshold: float = 0.45, frame: np.ndarray = None):
        """Tim doi tuong theo label qua model AI YOLO"""
        if frame is None:
            frame = self.get_screenshot()
        if frame is None or self.detector is None:
            return None

        detections = self.detector.detect(frame)
        best_match = None
        highest_conf = 0.0

        for item in detections:
            if item['class_name'] == target_label and item['confidence'] >= threshold:
                if item['confidence'] > highest_conf:
                    highest_conf = item['confidence']
                    best_match = item

        return best_match

    def find_all_targets(self, target_label: str, threshold: float = 0.45, frame: np.ndarray = None):
        """Tim toan bo danh sach doi tuong co label tuong ung tren man hinh"""
        if frame is None:
            frame = self.get_screenshot()
        if frame is None or self.detector is None:
            return []

        detections = self.detector.detect(frame)
        return [d for d in detections if d['class_name'] == target_label and d['confidence'] >= threshold]

    def click_if_found(self, target_label: str, threshold: float = 0.45, radius: int = 6) -> bool:
        """Neu thay doi tuong qua AI thi click vao tam"""
        target = self.find_target(target_label, threshold=threshold)
        if target:
            cx, cy = target['center']
            self.gestures.human_tap(cx, cy, radius=radius)
            return True
        return False

    def wait_and_click(self, target_label: str, timeout: int = 15, threshold: float = 0.45, poll_interval: float = 1.0) -> bool:
        """Cho doi den khi doi tuong xuat hien qua AI roi click"""
        start = time.time()
        while time.time() - start < timeout:
            if self.click_if_found(target_label, threshold=threshold):
                return True
            time.sleep(poll_interval)
        return False

    def click_until_disappear(self, target_label: str, max_clicks: int = 5, delay: float = 1.0) -> bool:
        """Bam lien tuc cho den khi doi tuong bien mat khoi man hinh"""
        clicks = 0
        while clicks < max_clicks:
            if not self.click_if_found(target_label):
                return True
            clicks += 1
            time.sleep(delay)
        return False

    def click_text(self, text_keyword: str) -> bool:
        """
        Tim nut bam theo chu text hien thi tren man hinh (thong qua UI Automator XML)
        Khong can train model AI ma van bam chinh xac 100% vao cac nut co chu!
        """
        if self.app:
            coords = self.app.find_node_by_text(text_keyword)
            if coords:
                self.gestures.human_tap(coords[0], coords[1])
                return True
        return False

    def wait_and_click_text(self, text_keyword: str, timeout: int = 15, poll_interval: float = 1.0) -> bool:
        """Cho chu xuat hien tren man hinh roi click"""
        start = time.time()
        while time.time() - start < timeout:
            if self.click_text(text_keyword):
                return True
            time.sleep(poll_interval)
        return False

    def match_template(self, template_img: np.ndarray, threshold: float = 0.8, frame: np.ndarray = None) -> tuple[int, int] | None:
        """Khop anh mau bang OpenCV Template Matching"""
        if frame is None:
            frame = self.get_screenshot()
        if frame is None or template_img is None:
            return None

        res = cv2.matchTemplate(frame, template_img, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
        if max_val >= threshold:
            h, w = template_img.shape[:2]
            cx = max_loc[0] + w // 2
            cy = max_loc[1] + h // 2
            return (cx, cy)
        return None
