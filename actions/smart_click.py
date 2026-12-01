"""
Module Smart Click: Nhan dien bang AI (YOLO) va UI Automator XML dump / Template Matching.
Tich hop doc Framebuffer truc tiep tu RAM Device Context (50ms) + RAM Process State Watcher.
"""

import time
import os
import logging
import cv2
import numpy as np

LOGGER = logging.getLogger("SmartClickController")

class SmartClickController:
    def __init__(self, adb_manager, detector, gesture_controller, device, app_controller=None):
        self.adb = adb_manager
        self.detector = detector
        self.gestures = gesture_controller
        self.device = device
        self.app = app_controller
        self._templates_cache = {}
        self._templates_loaded = False

        # Tich hop RAM Frame Capture & RAM State Watcher
        self.ram_capture = None
        self.ram_watcher = None
        self._init_ram_engine()

        # Tich hop Kien truc Xac thuc Kep 2 Lop (Dual Verifier)
        from .dual_verifier import DualVerifierController
        self.dual_verifier = DualVerifierController(
            adb_manager=self.adb,
            device_serial=self.device,
            detector=self.detector,
            gestures=self.gestures,
            smart_click=self,
            popup_handler=None
        )

    def _init_ram_engine(self):
        """Khoi tao module doc Framebuffer va trang thai qua RAM"""
        try:
            from models.hybrid_controller import MemoryFrameCapture, MemoryStateWatcher
            self.ram_capture = MemoryFrameCapture(target_title_keyword="LD")
            self.ram_watcher = MemoryStateWatcher(process_name="dnplayer.exe")
            LOGGER.info("[SmartClick] Da khoi tao thanh cong RAM Frame Capture + RAM Watcher!")
        except Exception as e:
            LOGGER.warning(f"[SmartClick] Khoi tao RAM controller that bai: {e}. Se su dung ADB fallback.")
            self.ram_capture = None
            self.ram_watcher = None

    def _init_templates_cache(self):
        if self._templates_loaded:
            return
        current_dir = os.path.dirname(os.path.abspath(__file__))
        games_dir = os.path.abspath(os.path.join(current_dir, "..", "games"))
        if os.path.exists(games_dir):
            for root, _, files in os.walk(games_dir):
                for f in files:
                    if f.lower().endswith(".png") and not f.startswith("full-screen") and f != "image.png":
                        name_key = os.path.splitext(f)[0].lower()
                        self._templates_cache[name_key] = os.path.join(root, f)
        self._templates_loaded = True

    def find_template(self, keyword: str, threshold: float = 0.70, frame: np.ndarray = None):
        """Tim template anh co ten chua tu khoa keyword"""
        self._init_templates_cache()
        if frame is None:
            frame = self.get_screenshot()
        if frame is None:
            return None

        kw = keyword.lower()
        matched_paths = [p for k, p in self._templates_cache.items() if kw in k]
        for p in matched_paths:
            try:
                t_img = cv2.imread(p)
                if t_img is not None:
                    pt = self.match_template(t_img, threshold=threshold, frame=frame)
                    if pt:
                        return {'class_name': keyword, 'confidence': threshold, 'center': pt}
            except Exception:
                continue
        return None

    def get_screenshot(self, force_adb: bool = False) -> np.ndarray:
        """
        Lay khung hinh hien tai tu thiet bi:
        Uu tien doc truc tiep tu RAM Device Context (50ms).
        Neu gap su co, tu dong fallback sang ADB screencap.
        """
        if not force_adb and self.ram_capture:
            try:
                frame = self.ram_capture.capture_frame()
                if frame is not None and frame.mean() > 5.0:
                    return frame
            except Exception as e:
                LOGGER.debug(f"[SmartClick] RAM capture failed: {e}")

        # Fallback sang ADB screencap
        return self.adb.take_screenshot(self.device)

    def is_ram_active(self) -> bool:
        """Kiem tra xem tien trinh gia lap co dang ket noi bo nho RAM hay khong"""
        if self.ram_watcher:
            return self.ram_watcher.is_attached()
        return False

    def detect_yolo_ram(self, frame: np.ndarray = None) -> list:
        """
        Nhan dien toan bo doi tuong tren man hinh bang YOLO su dung frame doc tu RAM.
        """
        if frame is None:
            frame = self.get_screenshot()
        if frame is None or self.detector is None:
            return []
        return self.detector.detect(frame)

    def find_target(self, target_label: str, threshold: float = 0.45, frame: np.ndarray = None):
        """Tim doi tuong theo label qua model AI YOLO hoac Template Matching"""
        if frame is None:
            frame = self.get_screenshot()
        if frame is None:
            return None

        # 1. Thu tim qua model AI YOLO neu co
        if self.detector is not None:
            try:
                detections = self.detector.detect(frame)
                best_match = None
                highest_conf = 0.0
                for item in detections:
                    if item['class_name'] == target_label and item['confidence'] >= threshold:
                        if item['confidence'] > highest_conf:
                            highest_conf = item['confidence']
                            best_match = item
                if best_match:
                    return best_match
            except Exception:
                pass

        # 2. Thu tim qua Template Matching
        tmpl_thresh = threshold if threshold is not None else 0.65
        tmpl_res = self.find_template(target_label, threshold=tmpl_thresh, frame=frame)
        if tmpl_res:
            return tmpl_res

        return None

    def find_all_targets(self, target_label: str, threshold: float = 0.45, frame: np.ndarray = None):
        """Tim toan bo danh sach doi tuong co label tuong ung tren man hinh"""
        if frame is None:
            frame = self.get_screenshot()
        if frame is None or self.detector is None:
            return []

        detections = self.detector.detect(frame)
        return [d for d in detections if d['class_name'] == target_label and d['confidence'] >= threshold]

    def click_if_found(self, target_label: str, threshold: float = 0.45, radius: int = 6, frame: np.ndarray = None) -> bool:
        """Neu thay doi tuong qua AI thi click vao tam"""
        target = self.find_target(target_label, threshold=threshold, frame=frame)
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

    def dual_click(self, target_label: str, threshold: float = 0.40, radius: int = 5) -> bool:
        """
        Thao tac click thong minh qua Co che Dong thuan 2 Lop (RAM / Vision + YOLO AI).
        Tu dong phat hien Root / Non-root va chan click khi bi Popup che.
        """
        if self.dual_verifier:
            return self.dual_verifier.execute_dual_tap(target_label, threshold=threshold, radius=radius)
        return self.click_if_found(target_label, threshold=threshold, radius=radius)

    def get_device_mode(self) -> str:
        """Tra ve che do thiet bi hien tai: ROOT_RAM_MODE hoac UNIVERSAL_VISION_MODE"""
        if self.dual_verifier:
            return self.dual_verifier.env.mode
        return "UNKNOWN"
