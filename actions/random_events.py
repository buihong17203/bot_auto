"""
Module Random Events Handler (Luu tai actions/random_events.py).
Quan ly va xu ly cac su kien ngau nhien, bat ngo phat sinh trong qua trinh van hanh bot:
1. Su kien Loi mang / Tai file that bai (File: config.json... -> Bam 'Xac nhan' de thu lai).
2. Su kien Mat ket noi / Disconnect / Server bao tri -> Bam 'Xac nhan' / 'Thu lai'.
3. Su kien Treo may / Idle: "Chua cong con do chu?" -> Bam 'Ve lanh dia'.
4. Su kien Pop-up bat ngo Thoat game -> Chon 'Huy' de duy tri bot.
5. Su kien Cap nhat phien ban / Thong bao he thong.
"""

import os
import time
import logging
import cv2
import numpy as np

LOGGER = logging.getLogger("UniversalRandomEvents")

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(CURRENT_DIR, "templates", "random_events")

class UniversalRandomEventHandler:
    """Bo xu ly su kien ngau nhien dung chung cho toan he thong actions"""
    def __init__(self, smart_click, gestures, adb_manager, device, popup_handler=None):
        self.smart_click = smart_click
        self.gestures = gestures
        self.adb = adb_manager
        self.device = device
        self.popup_handler = popup_handler
        
        self._templates_cache = {}
        self._loaded = False
        self._load_templates()

    def _load_templates(self):
        """Nap toan bo template tu thu muc actions/templates/random_events"""
        if self._loaded:
            return

        if os.path.exists(TEMPLATES_DIR):
            for root, _, files in os.walk(TEMPLATES_DIR):
                for f in files:
                    if f.lower().endswith(".png"):
                        key = os.path.splitext(f)[0].lower()
                        full_path = os.path.join(root, f)
                        try:
                            tpl_img = cv2.imread(full_path)
                            if tpl_img is not None:
                                self._templates_cache[key] = (tpl_img, full_path)
                        except Exception:
                            pass

        self._loaded = True
        LOGGER.debug(f"[RandomEvents] Da nap {len(self._templates_cache)} templates su kien ngau nhien.")

    def handle_all(self, frame: np.ndarray = None) -> bool:
        """
        Quet va xu ly tat ca cac su kien ngau nhien co the xay ra tren man hinh.
        Tra ve True neu da xu ly thanh cong mot su kien, False neu man hinh binh thuong.
        """
        if frame is None:
            frame = self.smart_click.get_screenshot()
        if frame is None:
            return False

        # 1. Kiem tra su kien: Loi mang / Tai file that bai
        if self.handle_network_error(frame=frame):
            return True

        # 2. Kiem tra su kien: Mat ket noi / Dang nhap lai
        if self.handle_disconnect_event(frame=frame):
            return True

        # 3. Kiem tra su kien: Treo may / Idle (Chua cong con do chu)
        if self.handle_idle_event(frame=frame):
            return True

        # 4. Kiem tra su kien: Pop-up Thoat game bat ngo
        if self.handle_exit_confirm_event(frame=frame):
            return True

        return False

    # =========================================================================
    # 1. SỰ KIỆN: LỖI MẠNG / TẢI FILE THẤT BẠI (CONFIG.JSON)
    # =========================================================================
    def handle_network_error(self, frame: np.ndarray = None) -> bool:
        """
        Xu ly popup 'Lỗi mạng: Tải file thất bại(6), hãy kiểm tra lại mạng. File:config.json...':
        - Nhan dien qua template 'title_loi_mang', 'popup_loi_mang', 'btn_xac_nhan_loi_mang'.
        - Bam vao nut 'Xác nhận' de game thu tai lai file va ket noi lai.
        """
        if frame is None:
            frame = self.smart_click.get_screenshot()
        if frame is None:
            return False

        has_loi_mang = False

        # 1.1 Kiem tra qua Template Matching
        for trig in ["title_loi_mang", "popup_loi_mang"]:
            if trig in self._templates_cache:
                tpl, _ = self._templates_cache[trig]
                pt = self.smart_click.match_template(tpl, threshold=0.72, frame=frame)
                if pt:
                    has_loi_mang = True
                    LOGGER.info(f"[RandomEvents] >>> Phat hien popup 'Lỗi mạng' qua template '{trig}' tai {pt}")
                    break

        # 1.2 Kiem tra qua UI XML text (neu ho tro)
        if not has_loi_mang:
            has_loi_mang = self._has_text_on_screen(["lỗi mạng", "tải file thất bại", "hãy kiểm tra lại mạng", "config.json"])

        if not has_loi_mang:
            return False

        LOGGER.warning("[RandomEvents] >>> KICH HOAT XU LY: Popup 'Lỗi mạng / Tải file thất bại'!")

        # 1.3 Tim va bam nut 'Xac nhan'
        # A. Thu template nut Xac nhan rieng cua popup loi mang
        for btn_key in ["btn_xac_nhan_loi_mang", "text_xac_nhan"]:
            if btn_key in self._templates_cache:
                tpl, _ = self._templates_cache[btn_key]
                pt = self.smart_click.match_template(tpl, threshold=0.70, frame=frame)
                if pt:
                    LOGGER.info(f"[RandomEvents] Da tim thay nut 'Xác nhận' tai {pt}. Tien hanh click...")
                    self.gestures.human_tap(*pt)
                    time.sleep(2.0)
                    return True

        # B. Thu click bang text UI XML
        if self.smart_click.click_text("xác nhận") or self.smart_click.click_text("xac nhan"):
            LOGGER.info("[RandomEvents] Da click 'Xác nhận' qua Text.")
            time.sleep(2.0)
            return True

        # C. Fallback: Toa do tam nut 'Xac nhan' cua hop thoai giua man hinh (tam popup ~ 480, 310 tren 960x540)
        LOGGER.info("[RandomEvents] Cham vat ly toa do fallback nut 'Xác nhận' loi mang tai (480, 310)...")
        self.gestures.human_tap(480, 310)
        time.sleep(2.0)
        return True

    # =========================================================================
    # 2. SỰ KIỆN: MẤT KẾT NỐI / RECONNECT / MÁY CHỦ BẢO TRÌ
    # =========================================================================
    def handle_disconnect_event(self, frame: np.ndarray = None) -> bool:
        """Xu ly mat ket noi may chu, gián doan mang"""
        if self._has_text_on_screen(["mất kết nối", "kết nối gián đoạn", "đăng nhập lại", "máy chủ bảo trì", "kết nối lại"]):
            LOGGER.warning("[RandomEvents] >>> Phat hien su kien Mat ket noi / Disconnect!")
            for kw in ["xác nhận", "thử lại", "kết nối lại", "đồng ý"]:
                if self.smart_click.click_text(kw):
                    LOGGER.info(f"[RandomEvents] Da bam nut phuc hoi mang: '{kw}'")
                    time.sleep(2.5)
                    return True
        return False

    # =========================================================================
    # 3. SỰ KIỆN: TREO MÁY / IDLE (CHÚA CÔNG CÒN ĐÓ CHỨ)
    # =========================================================================
    def handle_idle_event(self, frame: np.ndarray = None) -> bool:
        """Xu ly popup 'Chua cong con do chu'"""
        if self._has_text_on_screen(["chúa công còn đó chứ", "chua cong con do chu"]):
            LOGGER.info("[RandomEvents] >>> Phat hien su kien Treo may: 'Chúa công còn đó chứ'")
            if self.smart_click.click_text("về lãnh địa") or self.smart_click.click_text("ve lanh dia"):
                LOGGER.info("[RandomEvents] Da bam 'Về lãnh địa'")
                time.sleep(1.5)
                return True
            self.gestures.human_tap(480, 360)
            time.sleep(1.5)
            return True
        return False

    # =========================================================================
    # 4. SỰ KIỆN: POPUP THOÁT GAME BẤT NGỜ
    # =========================================================================
    def handle_exit_confirm_event(self, frame: np.ndarray = None) -> bool:
        """Neu ngau nhien gap popup Thoat game -> Chon HUY de o lai tiep tuc chay"""
        if self._has_text_on_screen(["quốc gia còn chuyện đại sự", "thoát game"]):
            LOGGER.info("[RandomEvents] >>> Phat hien popup 'Thoát game' bat ngo -> Bam 'HỦY'...")
            if self.smart_click.click_text("hủy") or self.smart_click.click_text("huy"):
                LOGGER.info("[RandomEvents] Da bam 'Hủy' de duy tri bot.")
                time.sleep(1.5)
                return True
            self.gestures.human_tap(375, 360) # Toa do nut Huy
            time.sleep(1.5)
            return True
        return False

    def _has_text_on_screen(self, keywords: list) -> bool:
        """Kiem tra tu khoa tren man hinh qua UI XML"""
        try:
            if hasattr(self.smart_click, "app") and self.smart_click.app:
                xml = self.smart_click.app.dump_ui_xml()
                if xml:
                    xml_lower = xml.casefold()
                    return any(kw.casefold() in xml_lower for kw in keywords)
        except Exception:
            pass
        return False
