"""
Module Popup Handler: Tu dong quet va dong sach tat ca popup, bang thong bao, nut [X].
Dung chung cho moi game khi vua dang nhap hoac sau khi nhan thuong.
Toi uu hoa toc do xu ly bang cach tai su dung frame va quet YOLO/Template 1 lan duy nhat.
"""

import time

class PopupHandler:
    def __init__(self, smart_click, gestures, adb_manager, device):
        self.smart_click = smart_click
        self.gestures = gestures
        self.adb = adb_manager
        self.device = device

    def auto_dismiss_popups(self, popup_labels: list = None, max_attempts: int = 3, delay: float = 0.5, use_ocr: bool = False) -> int:
        """
        Quet va bam dong cac popup quang cao/thong bao cho den khi man hinh sach se.
        Tra ve so luong popup da dong duoc. Mac dinh use_ocr=False de tranh lam cham bot.
        """
        if popup_labels is None:
            popup_labels = [
                "popup_close", 
                "btn_close", 
                "close", 
                "button_x",
                "screen_dong_popup_chuacongcondochu",
                "screen_dong_popup_dichquantapkich",
                "screen_button_velanhdia"
            ]

        dismissed_count = 0
        for _ in range(max_attempts):
            frame = self.smart_click.get_screenshot()
            if frame is None:
                break

            closed = False

            # 1. Quet YOLO tren frame hien tai (chi chay inference 1 lan)
            if self.smart_click.detector:
                results = self.smart_click.detector.detect(frame)
                for res in results:
                    c_name = res.get('class_name', '').lower()
                    conf = res.get('confidence', 0.0)
                    if conf >= 0.40 and any(lbl.lower() in c_name for lbl in popup_labels):
                        cx, cy = res['center']
                        self.gestures.human_tap(cx, cy)
                        dismissed_count += 1
                        closed = True
                        time.sleep(delay)
                        break

            # 2. Neu YOLO khong thay, quet Template Matching tren cung frame do
            if not closed:
                for label in popup_labels:
                    t_res = self.smart_click.find_template(label, threshold=0.68, frame=frame)
                    if t_res:
                        cx, cy = t_res['center']
                        self.gestures.human_tap(cx, cy)
                        dismissed_count += 1
                        closed = True
                        time.sleep(delay)
                        break

            # 3. Kiem tra dong pop-up bang Text click (chi khi bat use_ocr=True)
            if not closed and use_ocr:
                for text_kw in ["về lãnh địa", "ve lanh dia", "đóng", "xác nhận"]:
                    if self.smart_click.click_text(text_kw):
                        dismissed_count += 1
                        closed = True
                        time.sleep(delay)
                        break

            if not closed:
                break

        return dismissed_count

    def dismiss_by_back_key(self, wait_seconds: float = 1.0):
        """Su dung phim Back he thong de thoat nhanh popup neu khong tim thay nut X"""
        self.adb.back(self.device)
        time.sleep(wait_seconds)

    def tap_outside(self, x: int = 100, y: int = 100):
        """Cham ra vung ria ngoai man hinh de dong cac pop-up cho phep thoat khi cham vung toi"""
        self.gestures.human_tap(x, y)

    def handle_random_events(self, frame=None) -> bool:
        """
        Kiem tra va xu ly cac su kien ngau nhien (Loi mang tai file that bai, mat ket noi, treo may...)
        """
        if not hasattr(self, "_random_event_handler") or self._random_event_handler is None:
            from .random_events import UniversalRandomEventHandler
            self._random_event_handler = UniversalRandomEventHandler(
                self.smart_click, self.gestures, self.adb, self.device, popup_handler=self
            )
        return self._random_event_handler.handle_all(frame=frame)
