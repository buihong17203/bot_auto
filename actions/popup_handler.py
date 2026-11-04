"""
Module Popup Handler: Tu dong quet va dong sach tat ca popup, bang thong bao, nut [X].
Dung chung cho moi game khi vua dang nhap hoac sau khi nhan thuong.
"""

import time

class PopupHandler:
    def __init__(self, smart_click, gestures, adb_manager, device):
        self.smart_click = smart_click
        self.gestures = gestures
        self.adb = adb_manager
        self.device = device

    def auto_dismiss_popups(self, popup_labels: list = None, max_attempts: int = 5, delay: float = 0.8) -> int:
        """
        Quet va bam dong cac popup quang cao/thong bao cho den khi man hinh sach se.
        Tra ve so luong popup da dong duoc.
        """
        if popup_labels is None:
            popup_labels = ["popup_close", "btn_close", "close", "button_x"]

        dismissed_count = 0
        for _ in range(max_attempts):
            closed = False
            for label in popup_labels:
                if self.smart_click.click_if_found(label, threshold=0.40):
                    dismissed_count += 1
                    closed = True
                    time.sleep(delay)
                    break  # Tim thay va dong 1 popup -> quet lai khung hinh tiep theo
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
