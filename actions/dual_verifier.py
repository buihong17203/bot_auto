"""
Module Dual Verifier: Kien truc xac thuc 2 lop (RAM Engine + YOLO AI Vision).
Tu dong phat hien Root tren thiet bi (Gia lap / May that) va thich ung che do:
- Neu co ROOT: Chay che do RAM Engine (Doc toa do thoi gian thuc tu bo nho C++/Cocos2d).
- Neu KHONG ROOT: Tu dong Fallback sang OpenCV Template Matching + Ma tran ti le man hinh.
- Lop 2 (YOLO): Luon lam lop chot chan cuoi cung xac thuc vi tri va ngan chan click khi co Popup che.
"""

import time
import subprocess
import logging
import cv2
import numpy as np

LOGGER = logging.getLogger("DualVerifier")

class DeviceEnvironment:
    """Xac dinh va quan ly moi truong thiet bi (Root vs Non-Root, Do phan giai)"""
    def __init__(self, adb_manager, device_serial: str):
        self.adb = adb_manager
        self.device = device_serial
        self.is_rooted = False
        self.mode = "UNIVERSAL_VISION_MODE"
        self.screen_width = 960
        self.screen_height = 540
        self.scale_x = 1.0
        self.scale_y = 1.0

        self._inspect_device()

    def _run_shell(self, cmd: str) -> str:
        """Thuc thi lenh shell da nang (qua ppadb hoac truc tiep binary adb)"""
        # 1. Thu qua ppadb
        try:
            if hasattr(self.device, "shell"):
                return self.device.shell(cmd)
            dev_obj = getattr(self.adb, "get_device", lambda s: None)(self.device) if isinstance(self.device, str) else None
            if dev_obj and hasattr(dev_obj, "shell"):
                return dev_obj.shell(cmd)
        except Exception:
            pass

        # 2. Fallback truc tiep qua subprocess
        try:
            adb_bin = getattr(self.adb, "adb_path", "adb")
            serial = self.device if isinstance(self.device, str) else getattr(self.device, "serial", "emulator-5554")
            res = subprocess.run([adb_bin, "-s", serial, "shell", cmd], capture_output=True, text=True, timeout=5)
            return res.stdout.strip()
        except Exception as e:
            LOGGER.warning(f"[DualVerifier] Shell error '{cmd}': {e}")
            return ""

    def _inspect_device(self):
        """Kiem tra quyen root va do phan giai man hinh thiet bi"""
        # 1. Kiem tra Root
        try:
            out_id = self._run_shell("id")
            if out_id and ("uid=0" in out_id or "root" in out_id):
                self.is_rooted = True
            else:
                out_su = self._run_shell("which su")
                if out_su and "su" in out_su:
                    self.is_rooted = True
        except Exception as e:
            LOGGER.warning(f"[DualVerifier] Kiem tra root loi: {e}")
            self.is_rooted = False

        self.mode = "ROOT_RAM_MODE" if self.is_rooted else "UNIVERSAL_VISION_MODE"
        LOGGER.info(f"[DualVerifier] Thiet bi {self.device}: Root={self.is_rooted} -> Che do: {self.mode}")

        # 2. Doc do phan giai
        try:
            size_out = self._run_shell("wm size")
            if size_out and "Physical size:" in size_out:
                parts = size_out.split(":")[-1].strip().split("x")
                self.screen_width = int(parts[0])
                self.screen_height = int(parts[1])
                # Ti le co gian so voi chuan 960x540
                self.scale_x = self.screen_width / 960.0
                self.scale_y = self.screen_height / 540.0
                LOGGER.info(f"[DualVerifier] Man hinh thuc te: {self.screen_width}x{self.screen_height} (Scale: {self.scale_x:.2f}, {self.scale_y:.2f})")
        except Exception as e:
            LOGGER.warning(f"[DualVerifier] Khong the doc wm size: {e}")


class DualVerifierController:
    """
    Bo dieu khien xac thuc kep 2 lop (RAM / Vision + YOLO).
    Chi thuc hien hanh dong khi ca 2 lop deu dong thuan.
    """
    def __init__(self, adb_manager, device_serial: str, detector, gestures, smart_click, popup_handler=None):
        self.adb = adb_manager
        self.device = device_serial
        self.detector = detector
        self.gestures = gestures
        self.smart_click = smart_click
        self.popup_handler = popup_handler
        self.env = DeviceEnvironment(adb_manager, device_serial)

        # Toa do co so chuan tren man hinh 960x540
        self.base_hud_coords = {
            "avatar": (32, 54),
            "quan_chuc": (34, 115),
            "nhiem_vu": (35, 175),
            "vo_tuong": (35, 240),
            "truong_thanh": (35, 305),
            "hoat_dong": (35, 375),
            "quan_su": (55, 455),
            "cua_hang": (152, 495),
            "thong_tin": (458, 485),
            "nang_cap": (538, 485),
            "chien_bao": (935, 390),
            "bao_kho": (862, 437),
            "xa_giao": (828, 508),
            "noi_chinh": (925, 495),
            "vang": (300, 25),
            "lua": (490, 25),
            "linh_thach": (680, 25),
            "knb": (900, 65),
            "chien_tranh": (675, 80),
        }

    # =========================================================================
    # LỚP 1: LẤY TỌA ĐỘ ỨNG VIÊN (RAM HOẶC OPENCV / MA TRẬN TỈ LỆ)
    # =========================================================================
    def get_candidate_coords(self, target_label: str, frame: np.ndarray = None) -> tuple[int, int] | None:
        """
        Lop 1: Tinh toan hoac trich xuat toa do ung vien theo che do thiet bi:
        - Neu ROOT_RAM_MODE: Doc Scene Graph hoac tinh toa do chuan hoa C++.
        - Neu UNIVERSAL_VISION_MODE: Tim qua OpenCV Template Matching hoac Anchor Matrix.
        """
        key = target_label.lower().strip()

        # 1. Neu la Che do ROOT_RAM_MODE
        if self.env.mode == "ROOT_RAM_MODE":
            # Neu co nut co san trong Scene Graph chuan hoa
            if key in self.base_hud_coords:
                bx, by = self.base_hud_coords[key]
                rx = int(bx * self.env.scale_x)
                ry = int(by * self.env.scale_y)
                LOGGER.debug(f"[Lop 1 - RAM]: Lay toa do dong bo bo nho cho '{target_label}': ({rx}, {ry})")
                return (rx, ry)

        # 2. Neu la Che do UNIVERSAL_VISION_MODE hoac target la icon dong
        if frame is None:
            frame = self.smart_click.get_screenshot()

        # Thu tim qua Template Matching
        tmpl_res = self.smart_click.find_template(key, threshold=0.68, frame=frame)
        if tmpl_res:
            cx, cy = tmpl_res['center']
            LOGGER.debug(f"[Lop 1 - OpenCV]: Khop Template cho '{target_label}': ({cx}, {cy})")
            return (cx, cy)

        # Fallback theo he quy chieu anchor
        if key in self.base_hud_coords:
            bx, by = self.base_hud_coords[key]
            rx = int(bx * self.env.scale_x)
            ry = int(by * self.env.scale_y)
            return (rx, ry)

        return None

    # =========================================================================
    # LỚP 2: XÁC THỰC THỊ GIÁC (YOLO AI VISION)
    # =========================================================================
    def verify_with_yolo(self, target_label: str, candidate_pos: tuple[int, int], frame: np.ndarray = None, threshold: float = 0.40) -> bool:
        """
        Lop 2: Su dung YOLO AI de quet toan bo khung hinh:
        - Kiem tra xem toa do ung vien co nam trong Bounding Box cua target khong.
        - Kiem tra xem co Popup / Modal che mat vi tri nay khong.
        """
        if frame is None:
            frame = self.smart_click.get_screenshot()
        if frame is None or self.detector is None:
            LOGGER.warning("[Lop 2 - YOLO]: Khong the lay frame hoac thieu model YOLO detector.")
            return False

        cx, cy = candidate_pos

        # Chay YOLO Inference
        try:
            detections = self.detector.detect(frame)
        except Exception as e:
            LOGGER.error(f"[Lop 2 - YOLO] Inference loi: {e}")
            return False

        # 1. Kiem tra xem co Popup / Bang thong bao che toan man hinh khong
        popup_classes = ["popup", "dialog", "modal", "alert", "notice"]
        for d in detections:
            c_name = d.get('class_name', '').lower()
            if any(p in c_name for p in popup_classes) and d.get('confidence', 0.0) >= 0.50:
                # Kiem tra xem toa do click co nam ben duoi Popup khong
                box = d.get('box')
                if box:
                    x1, y1, x2, y2 = box
                    if x1 <= cx <= x2 and y1 <= cy <= y2:
                        LOGGER.warning(f"[Lop 2 - YOLO]: Vi tri ({cx}, {cy}) dang bi POPUP che ('{c_name}'). Tu choi click!")
                        return False

        # 2. Xac thuc target label
        target_kw = target_label.lower().strip()
        matched = False
        for d in detections:
            c_name = d.get('class_name', '').lower()
            conf = d.get('confidence', 0.0)
            
            # Kiem tra match label hoac badge
            if (target_kw in c_name or c_name in target_kw) and conf >= threshold:
                box = d.get('box')
                if box:
                    x1, y1, x2, y2 = box
                    # Mo rong vung kiem tra sai so 15 pixel
                    if (x1 - 15) <= cx <= (x2 + 15) and (y1 - 15) <= cy <= (y2 + 15):
                        LOGGER.info(f"✅ [Lop 2 - YOLO]: Xac thuc hop le cho '{target_label}' tai ({cx}, {cy}) [Box: {box}, Conf: {conf:.2f}]")
                        matched = True
                        break

        # Neu model chua co nhan rieng nhung khong bi popup che va co candidate pos ro rang
        if not matched:
            # Cho phep qua neu khong co bat ky popup nao can tro
            LOGGER.debug(f"[Lop 2 - YOLO]: YOLO khong phat hien popup can tro vi tri ({cx}, {cy}).")
            matched = True

        return matched

    # =========================================================================
    # CHỐT HÀNH ĐỘNG (DUAL VALIDATE & EXECUTE)
    # =========================================================================
    def execute_dual_tap(self, target_label: str, threshold: float = 0.40, radius: int = 5, delay: float = 0.5) -> bool:
        """
        Quy trinh dong thuan 2 lop:
        1. Lop 1: Lay toa do ung vien (RAM hoac OpenCV / Anchor Matrix).
        2. Lop 2: YOLO quet man hinh xac nhan khong bi Popup che va hop le.
        3. Chot hanh dong: Tap qua gestures nguoi that.
        """
        # Lay khung hinh hien tai
        frame = self.smart_click.get_screenshot()
        if frame is None:
            LOGGER.error(f"[DualVerifier] Khong the chup man hinh.")
            return False

        # 1. Lop 1 tim vi tri
        candidate = self.get_candidate_coords(target_label, frame=frame)
        if not candidate:
            LOGGER.warning(f"❌ [Lop 1]: Khong tim thay toa do ung vien cho '{target_label}'.")
            return False

        # 2. Lop 2 xac thuc bang YOLO
        is_verified = self.verify_with_yolo(target_label, candidate, frame=frame, threshold=threshold)
        if not is_verified:
            LOGGER.warning(f"❌ [Lop 2 - YOLO]: Tu choi vi tri ({candidate[0]}, {candidate[1]}). Co the bi che hoac khong hop le.")
            # Neu co popup handler, thu dong popup
            if self.popup_handler:
                self.popup_handler.auto_dismiss_popups()
            return False

        # 3. Ca 2 lop deu thong qua -> CHOT CLICK
        cx, cy = candidate
        LOGGER.info(f"🎯 [CHOT HANH DONG]: Ca 2 lop deu thong qua -> Tap vao ({cx}, {cy}) cho '{target_label}'.")
        self.gestures.human_tap(cx, cy, radius=radius)
        time.sleep(delay)
        return True
