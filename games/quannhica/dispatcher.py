"""
=============================================================================
TRAM DIEU PHOI: QUAN NHI CA
Chay doc lap qua terminal:
    python games/quannhica/dispatcher.py
    python games/quannhica/dispatcher.py --device emulator-5554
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

GAME_NAME = "Quan Nhi Ca"
GAME_CODE = "quannhica"
PACKAGE_NAME = "com.game.quannhica"


class QuanNhiCaDispatcher(BaseGame):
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
            self.log("Da o sanh chinh Quan Nhi Ca.")
            return True

        self.actions.auto_dismiss_popups()

        if not (self.actions.click_text("tài khoản") or self.actions.click_text("đăng nhập")):
            self.actions.human_tap(640, 300)
        time.sleep(0.5)
        self.actions.clear_focused_text()
        self.actions.input_text(account.username)

        if not self.actions.click_text("mật khẩu"):
            self.actions.human_tap(640, 360)
        time.sleep(0.5)
        self.actions.clear_focused_text()
        self.actions.input_text(account.password)

        self.actions.click_text("xác nhận")
        self.actions.click_text("đăng nhập")
        time.sleep(3)

        if getattr(account, "server", None):
            self.actions.click_text(f"s{account.server}")
        self.actions.click_text("vào game")
        self.actions.click_text("bắt đầu")
        time.sleep(6)

        self.actions.auto_dismiss_popups(max_attempts=6)
        return self.is_at_lobby()

    def is_at_lobby(self) -> bool:
        xml = self.actions.app.dump_ui_xml()
        xml_lower = xml.casefold() if xml else ""
        return any(kw in xml_lower for kw in ('chiêu mộ', 'phúc lợi', 'chinh chiến', 'thành chính', 'quân đoàn'))

    def task_phuc_loi(self) -> bool:
        self.log("--- THUC HIEN: PHUC LOI & DIEM DANH ---")
        if not (self.actions.click_text("phúc lợi") or self.actions.click_if_found("icon_phuc_loi")):
            self.actions.human_tap(1180, 80)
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

    def task_chieu_mo(self) -> bool:
        self.log("--- THUC HIEN: CHIEU MO TUONG MIEN PHI ---")
        if not (self.actions.click_text("chiêu mộ") or self.actions.click_if_found("icon_chieu_mo")):
            self.actions.human_tap(400, 650)
        time.sleep(2.5)

        if self.actions.click_text("miễn phí"):
            time.sleep(2)
            self.actions.auto_dismiss_popups()
            self.actions.dismiss_by_back_key()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def task_dau_truong(self) -> bool:
        self.log("--- THUC HIEN: DAU TRUONG / DIEN VO TRUONG ---")
        if not (self.actions.click_text("diễn võ") or self.actions.click_text("đấu trường")):
            self.actions.human_tap(850, 650)
        time.sleep(2.5)

        if self.actions.click_text("khiêu chiến"):
            time.sleep(2)
            self.actions.click_text("bỏ qua")
            self.actions.human_tap(640, 360)
            time.sleep(2)
            self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def task_quet_ai(self) -> bool:
        self.log("--- THUC HIEN: QUET AI CHINH CHIEN ---")
        if not (self.actions.click_text("chinh chiến") or self.actions.click_if_found("icon_chinh_chien")):
            self.actions.human_tap(1150, 650)
        time.sleep(2.5)

        if self.actions.click_text("quét nhanh") or self.actions.click_text("quét 10 lần"):
            time.sleep(2)
            self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def task_hop_thu(self) -> bool:
        self.log("--- THUC HIEN: HOP THU ---")
        if not (self.actions.click_text("thư") or self.actions.click_if_found("icon_mail")):
            self.actions.human_tap(80, 650)
        time.sleep(2)

        self.actions.click_text("nhận nhanh")
        self.actions.click_text("nhận tất cả")
        self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def run_daily_tasks(self, account=None) -> bool:
        self.log("========== BAT DAU QUY TRINH QUAN NHI CA ==========")
        if account:
            if not self.login(account):
                self.log("Dang nhap that bai, bo qua tai khoan nay.")
                return False
        else:
            self.start()

        try:
            self.task_phuc_loi()
            self.task_chieu_mo()
            self.task_dau_truong()
            self.task_quet_ai()
            self.task_hop_thu()
        except Exception as e:
            self.log(f"Loi thuc hien nhiem vu Quan Nhi Ca: {e}")

        self.actions.auto_dismiss_popups()
        self.log("========== HOAN TAT QUY TRINH QUAN NHI CA ==========")
        return True

    def is_game_open(self) -> bool:
        """Dau nao con Quan Nhi Ca: Goi module app/mo_game de kiem tra"""
        return mo_game.is_open(self.actions, self.package_name)

    def open_game_if_needed(self) -> bool:
        """Dau nao con Quan Nhi Ca: Goi module app/mo_game de mo game neu chua mo"""
        return mo_game.run(self.actions, self.package_name)

    def run(self):
        """Diem bat dau dieu phoi cac nhiem vu cua game Quan Nhi Ca"""
        print(f"\n[{GAME_NAME}] Bat dau dieu phoi tren thiet bi: {getattr(self.device, 'serial', 'Unknown')}")
        if self.is_game_open():
            self.log(">>> [Quan Nhi Ca] Game DA MO SAN tren man hinh! Chay tiep toan bo nhiem vu...")
        else:
            self.log(">>> [Quan Nhi Ca] Game CHUA MO. Tien hanh mo game len...")
            self.open_game_if_needed()
        self.run_daily_tasks()
        print(f"[{GAME_NAME}] Hoan tat toan bo chuoi dieu phoi tren thiet bi!\n")


QuanNhiCaGame = QuanNhiCaDispatcher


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

    dispatcher = QuanNhiCaDispatcher(device=selected_device)
    dispatcher.run()


if __name__ == "__main__":
    main()
