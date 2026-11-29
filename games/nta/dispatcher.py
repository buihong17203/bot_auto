"""
=============================================================================
TRAM DIEU PHOI: NTA GAME
Chay doc lap qua terminal:
    python games/nta/dispatcher.py
    python games/nta/dispatcher.py --device emulator-5554
=============================================================================
"""

import os
import sys
import time
import argparse

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from models import ADBManager
from games.base_game import BaseGame
from actions.account_manager import Account
from .app import mo_game

GAME_NAME = "NTA Game"
GAME_CODE = "nta"
PACKAGE_NAME = "com.nta.game"


class NTADispatcher(BaseGame):
    def __init__(self, device=None, config: dict = None):
        cfg = dict(config) if config else {}
        cfg.setdefault('name', GAME_NAME)
        cfg.setdefault('package_name', PACKAGE_NAME)
        dev = device if device is not None else self._detect_device()
        super().__init__(device=dev, config=cfg)

    def _detect_device(self):
        adb = ADBManager()
        devices = adb.get_devices()
        if not devices:
            print("[CANH BAO] Khong tim thay thiet bi Android nao dang ket noi!")
            return None
        return devices[0]

    def login(self, account: Account) -> bool:
        self.log(f"Dang dang nhap tai khoan: {account.username}")
        self.start()
        time.sleep(5)

        if self.is_at_lobby():
            self.log("Da o sanh chinh NTA.")
            return True

        self.actions.auto_dismiss_popups()

        if not (self.actions.click_text("tài khoản") or self.actions.click_text("đăng nhập")):
            self.actions.human_tap(640, 280)
        time.sleep(0.5)
        self.actions.clear_focused_text()
        self.actions.input_text(account.username)

        if not self.actions.click_text("mật khẩu"):
            self.actions.human_tap(640, 350)
        time.sleep(0.5)
        self.actions.clear_focused_text()
        self.actions.input_text(account.password)

        self.actions.click_text("đăng nhập")
        self.actions.click_text("vào game")
        time.sleep(6)

        self.actions.auto_dismiss_popups(max_attempts=6)
        return self.is_at_lobby()

    def is_at_lobby(self) -> bool:
        xml = self.actions.app.dump_ui_xml()
        xml_lower = xml.casefold() if xml else ""
        return any(kw in xml_lower for kw in ('phúc lợi', 'phụ bản', 'bang hội', 'nhiệm vụ', 'hành trang'))

    def task_phuc_loi(self) -> bool:
        self.log("--- THUC HIEN: PHUC LOI NTA ---")
        if not (self.actions.click_text("phúc lợi") or self.actions.click_if_found("icon_phuc_loi")):
            self.actions.human_tap(1150, 70)
        time.sleep(2)

        self.actions.click_text("điểm danh")
        time.sleep(1)
        self.actions.click_text("nhận")
        self.actions.auto_dismiss_popups()

        self.actions.click_text("online")
        time.sleep(1)
        self.actions.click_text("nhận tất cả")
        self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def task_phu_ban(self) -> bool:
        self.log("--- THUC HIEN: PHU BAN NTA ---")
        if not (self.actions.click_text("phụ bản") or self.actions.click_if_found("icon_phu_ban")):
            self.actions.human_tap(1050, 70)
        time.sleep(2)

        if self.actions.click_text("quét nhanh") or self.actions.click_text("quét"):
            time.sleep(1.5)
            self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def task_bang_hoi(self) -> bool:
        self.log("--- THUC HIEN: BANG HOI NTA ---")
        if not (self.actions.click_text("bang hội") or self.actions.click_if_found("icon_bang_hoi")):
            self.actions.human_tap(500, 660)
        time.sleep(2)

        if self.actions.click_text("điểm danh") or self.actions.click_text("bái tế"):
            time.sleep(1)
            self.actions.click_text("miễn phí")
            self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def task_nhiem_vu_ngay(self) -> bool:
        self.log("--- THUC HIEN: NHIEM VU NGAY NTA ---")
        if not (self.actions.click_text("nhiệm vụ") or self.actions.click_if_found("icon_nhiem_vu")):
            self.actions.human_tap(400, 660)
        time.sleep(2)

        self.actions.click_text("nhận tất cả")
        time.sleep(1)

        chest_coords = [(350, 150), (480, 150), (610, 150), (740, 150), (870, 150)]
        for cx, cy in chest_coords:
            self.actions.human_tap(cx, cy)
            time.sleep(0.5)
            self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def task_thu_tin(self) -> bool:
        self.log("--- THUC HIEN: THU TIN NTA ---")
        if not self.actions.click_text("thư"):
            self.actions.human_tap(60, 660)
        time.sleep(2)

        self.actions.click_text("nhận nhanh")
        self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def run_daily_tasks(self, account=None) -> bool:
        self.log("========== BAT DAU QUY TRINH NTA ==========")
        if account:
            if not self.login(account):
                self.log("Dang nhap that bai, bo qua tai khoan nay.")
                return False
        else:
            self.start()

        try:
            self.task_phuc_loi()
            self.task_phu_ban()
            self.task_bang_hoi()
            self.task_nhiem_vu_ngay()
            self.task_thu_tin()
        except Exception as e:
            self.log(f"Loi thuc hien nhiem vu NTA: {e}")

        self.actions.auto_dismiss_popups()
        self.log("========== HOAN TAT QUY TRINH NTA ==========")
        return True

    def is_game_open(self) -> bool:
        """Dau nao con NTA: Goi module app/mo_game de kiem tra"""
        return mo_game.is_open(self.actions, self.package_name)

    def open_game_if_needed(self) -> bool:
        """Dau nao con NTA: Goi module app/mo_game de mo game neu chua mo"""
        return mo_game.run(self.actions, self.package_name)

    def run(self):
        """Diem bat dau dieu phoi cac nhiem vu cua game NTA"""
        print(f"\n[{GAME_NAME}] Bat dau dieu phoi tren thiet bi: {getattr(self.device, 'serial', 'Unknown')}")
        if self.is_game_open():
            self.log(">>> [NTA] Game DA MO SAN tren man hinh! Chay tiep toan bo nhiem vu...")
        else:
            self.log(">>> [NTA] Game CHUA MO. Tien hanh mo game len...")
            self.open_game_if_needed()
        self.run_daily_tasks()
        print(f"[{GAME_NAME}] Hoan tat toan bo chuoi dieu phoi tren thiet bi!\n")


NTAGame = NTADispatcher


def main():
    parser = argparse.ArgumentParser(description=f"Tram dieu phoi game {GAME_NAME}")
    parser.add_argument("--device", type=str, default=None, help="Serial thiet bi cu the")
    args = parser.parse_args()

    adb = ADBManager()
    devices = adb.get_devices()
    selected_device = None
    if args.device:
        for d in devices:
            if d.serial == args.device:
                selected_device = d
                break
    elif devices:
        selected_device = devices[0]

    dispatcher = NTADispatcher(device=selected_device)
    dispatcher.run()


if __name__ == "__main__":
    main()
