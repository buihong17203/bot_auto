"""
Module RAM Tracker & UI Registry: Quan ly toa do vi tri, ma nut va noi dung theo RAM thoi gian thuc.
Vi tri: games/dc3q/app/ram_tracker.py
Luu tru: games/dc3q/data/accounts/ram_elements.csv
"""

import os
import csv
import time
import datetime
import logging
import threading
import cv2
import numpy as np

LOGGER = logging.getLogger("DC3Q_RAMTracker")

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.abspath(os.path.join(CURRENT_DIR, "..", "data", "accounts", "ram_elements.csv"))
TEMPLATES_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, "..", "data", "img", "templates"))

CSV_HEADERS = [
    'element_id',
    'screen',
    'element_type',
    'x',
    'y',
    'width',
    'height',
    'confidence',
    'template_name',
    'source',
    'last_updated',
    'description'
]


class RAMElementTracker:
    """
    Theo doi, cap nhat va truy van vi tri cac nut / noi dung truc tiep tu RAM Framebuffer (50 FPS).
    Dong bo lien tuc theo thoi gian thuc voi file ram_elements.csv.
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, csv_path: str = CSV_PATH):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(RAMElementTracker, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self, csv_path: str = CSV_PATH):
        if getattr(self, '_initialized', False):
            return
        self.csv_path = csv_path
        self.elements = {}
        self.file_lock = threading.Lock()
        self.template_cache = {}
        self._load_from_csv()
        self._load_templates()
        self._initialized = True
        LOGGER.info(f"[RAMTracker] Khoi tao thanh cong voi {len(self.elements)} elements tu {self.csv_path}")

    def _load_from_csv(self):
        """Doc du lieu tu ram_elements.csv vao RAM registry"""
        if not os.path.exists(self.csv_path):
            LOGGER.warning(f"[RAMTracker] File CSV chua ton tai: {self.csv_path}")
            return

        with self.file_lock:
            try:
                with open(self.csv_path, 'r', encoding='utf-8-sig') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        eid = row.get('element_id', '').strip()
                        if eid:
                            try:
                                row['x'] = int(float(row.get('x', 0)))
                                row['y'] = int(float(row.get('y', 0)))
                                row['width'] = int(float(row.get('width', 0)))
                                row['height'] = int(float(row.get('height', 0)))
                                row['confidence'] = float(row.get('confidence', 0.0))
                            except (ValueError, TypeError):
                                pass
                            self.elements[eid] = row
            except Exception as e:
                LOGGER.error(f"[RAMTracker] Loi doc file CSV: {e}")

    def _save_to_csv(self):
        """Ghi nguoc du lieu moi nhat tu RAM registry ra file CSV"""
        with self.file_lock:
            try:
                os.makedirs(os.path.dirname(self.csv_path), exist_ok=True)
                with open(self.csv_path, 'w', encoding='utf-8-sig', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
                    writer.writeheader()
                    for item in self.elements.values():
                        row = {h: item.get(h, '') for h in CSV_HEADERS}
                        writer.writerow(row)
            except Exception as e:
                LOGGER.error(f"[RAMTracker] Loi luu file CSV: {e}")

    def _load_templates(self):
        """Tu dong quet va nap toan bo template anh de san sang so khop RAM"""
        if not os.path.exists(TEMPLATES_ROOT):
            return
        for root, _, files in os.walk(TEMPLATES_ROOT):
            for f in files:
                if f.lower().endswith(".png") and not f.startswith("full-screen") and f != "image.png":
                    p = os.path.join(root, f)
                    try:
                        t_img = cv2.imread(p)
                        if t_img is not None:
                            self.template_cache[f] = (t_img, p)
                            base_key = os.path.splitext(f)[0].lower()
                            self.template_cache[base_key] = (t_img, p)
                    except Exception:
                        pass

    def get_element(self, element_id: str) -> dict | None:
        """Lay thong tin vi tri hien tai cua element theo ma nut"""
        return self.elements.get(element_id)

    def get_coords(self, element_id: str) -> tuple[int, int] | None:
        """Lay toa do tam (x, y) cua element"""
        el = self.get_element(element_id)
        if el and 'x' in el and 'y' in el:
            return (int(el['x']), int(el['y']))
        return None

    def update_element(self, element_id: str, x: int, y: int, confidence: float = 1.0,
                       width: int = None, height: int = None, screen: str = None, source: str = "RAM_DC_50FPS") -> dict:
        """
        Cap nhat vi tri moi nhat cua phan tu tu RAM theo thoi gian thuc va ghi ra CSV.
        """
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        el = self.elements.get(element_id, {})
        el['element_id'] = element_id
        el['x'] = int(x)
        el['y'] = int(y)
        el['confidence'] = round(float(confidence), 3)
        el['last_updated'] = now_str
        el['source'] = source

        if width is not None:
            el['width'] = int(width)
        if height is not None:
            el['height'] = int(height)
        if screen is not None:
            el['screen'] = screen

        self.elements[element_id] = el
        self._save_to_csv()
        LOGGER.info(f"[RAMTracker] >>> CAP NHAT VI TRI REAL-TIME: {element_id} -> ({x}, {y}) [Conf: {el['confidence']}] luc {now_str}")
        return el

    def scan_and_update_from_ram(self, actions, screen_hint: str = None, frame: np.ndarray = None, threshold: float = 0.65) -> dict:
        """
        Doc truc tiep Framebuffer tu RAM, so khop toan bo template va cap nhat toa do thoi gian thuc vao CSV.
        :param actions: instance GameActions
        :param screen_hint: Loc quet theo man hinh (HOME, THONG_TIN_CUA_TOI, TUY_CHON, etc.)
        :param frame: Khung hinh RAM truyen vao (neu None, se tu doc qua get_ram_screenshot)
        :param threshold: Nguong tin cay template matching
        :return: Dict cac element phat hien va cap nhat duoc
        """
        if frame is None:
            frame = actions.get_ram_screenshot()
        if frame is None:
            return {}

        detected = {}
        for eid, item in list(self.elements.items()):
            if screen_hint and item.get('screen') != screen_hint:
                continue

            tpl_name = item.get('template_name', '').strip()
            if not tpl_name:
                continue

            tpl_data = self.template_cache.get(tpl_name) or self.template_cache.get(os.path.splitext(tpl_name)[0].lower())
            if not tpl_data:
                continue

            tpl_img, _ = tpl_data
            if tpl_img.shape[0] > frame.shape[0] or tpl_img.shape[1] > frame.shape[1]:
                continue

            try:
                res = cv2.matchTemplate(frame, tpl_img, cv2.TM_CCOEFF_NORMED)
                _, max_val, _, max_loc = cv2.minMaxLoc(res)
                if max_val >= threshold:
                    h, w = tpl_img.shape[:2]
                    cx = max_loc[0] + w // 2
                    cy = max_loc[1] + h // 2

                    self.update_element(
                        element_id=eid,
                        x=cx,
                        y=cy,
                        confidence=max_val,
                        width=w,
                        height=h,
                        source="RAM_DC_50FPS"
                    )
                    detected[eid] = (cx, cy, max_val)
            except Exception as e:
                LOGGER.debug(f"[RAMTracker] Loi scan {eid}: {e}")

        return detected

    def click_element(self, actions, element_id: str, scan_first: bool = True, threshold: float = 0.65) -> bool:
        """
        Cham vat ly vao phan tu dua tren toa do thoi gian thuc trong RAM.
        Neu scan_first=True, he thong se quet truc tiep RAM Frame truoc de dam bao toa do moi nhat.
        """
        frame = actions.get_ram_screenshot() if scan_first else None
        coords = None

        if scan_first and frame is not None:
            el = self.elements.get(element_id)
            tpl_name = el.get('template_name', '') if el else ''
            if tpl_name and tpl_name in self.template_cache:
                tpl_img, _ = self.template_cache[tpl_name]
                try:
                    res = cv2.matchTemplate(frame, tpl_img, cv2.TM_CCOEFF_NORMED)
                    _, max_val, _, max_loc = cv2.minMaxLoc(res)
                    if max_val >= threshold:
                        h, w = tpl_img.shape[:2]
                        cx = max_loc[0] + w // 2
                        cy = max_loc[1] + h // 2
                        self.update_element(element_id, cx, cy, confidence=max_val, width=w, height=h)
                        coords = (cx, cy)
                except Exception:
                    pass

        if not coords:
            coords = self.get_coords(element_id)

        if coords:
            LOGGER.info(f"[RAMTracker] Chạm vật lý vào '{element_id}' tại tọa độ RAM: {coords}")
            actions.human_tap(*coords)
            return True
        else:
            LOGGER.warning(f"[RAMTracker] Khong tim thay toa do RAM cho element '{element_id}'")
            return False

    def wait_and_click(self, actions, element_id: str, timeout: float = 6.0, interval: float = 0.25, threshold: float = 0.65) -> bool:
        """
        Vong lap theo doi RAM lien tuc theo thoi gian thuc (Real-time RAM Polling).
        Vua thay phan tu xuat hien trong RAM la cap nhat vi tri va cham ngay lap tuc!
        """
        start = time.time()
        while time.time() - start < timeout:
            frame = actions.get_ram_screenshot()
            if frame is not None:
                el = self.elements.get(element_id)
                tpl_name = el.get('template_name', '') if el else ''
                if tpl_name and tpl_name in self.template_cache:
                    tpl_img, _ = self.template_cache[tpl_name]
                    try:
                        res = cv2.matchTemplate(frame, tpl_img, cv2.TM_CCOEFF_NORMED)
                        _, max_val, _, max_loc = cv2.minMaxLoc(res)
                        if max_val >= threshold:
                            h, w = tpl_img.shape[:2]
                            cx = max_loc[0] + w // 2
                            cy = max_loc[1] + h // 2
                            self.update_element(element_id, cx, cy, confidence=max_val, width=w, height=h)
                            LOGGER.info(f"[RAMTracker] >>> [VAO PHAT BAT NGAY] Da tim thay '{element_id}' tren RAM tai ({cx}, {cy}) sau {time.time()-start:.2f}s!")
                            actions.human_tap(cx, cy)
                            return True
                    except Exception:
                        pass
            time.sleep(interval)

        # Fallback neu timeout: su dung toa do RAM gan nhat trong CSV neu co
        coords = self.get_coords(element_id)
        if coords:
            LOGGER.info(f"[RAMTracker] Timeout wait_and_click, su dung fallback toa do gan nhat tu CSV: {coords}")
            actions.human_tap(*coords)
            return True

        return False


# Singleton instance tien dung
tracker = RAMElementTracker()
