"""
=============================================================================
TRAM DIEU PHOI: DAI CHIEN TAM QUOC (DC3Q)
Chay doc lap qua terminal:
    python games/dc3q/dispatcher.py
    python games/dc3q/dispatcher.py --device emulator-5554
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

GAME_NAME = "Dai Chien Tam Quoc"
GAME_CODE = "dc3q"
PACKAGE_NAME = "com.vplay.dc3q"


class DC3QDispatcher(BaseGame):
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
        time.sleep(6)

        if self.is_at_home():
            self.log("Da o man hinh Home san sang.")
            return True

        self.actions.auto_dismiss_popups()

        self.log("Dang nhap ten tai khoan...")
        if not (self.actions.click_text("tài khoản") or self.actions.click_text("tên đăng nhập")):
            self.actions.human_tap(640, 260)
        time.sleep(0.5)
        self.actions.clear_focused_text()
        self.actions.input_text(account.username)
        time.sleep(0.8)

        self.log("Dang nhap mat khau...")
        if not self.actions.click_text("mật khẩu"):
            self.actions.human_tap(640, 320)
        time.sleep(0.5)
        self.actions.clear_focused_text()
        self.actions.input_text(account.password)
        time.sleep(0.8)

        self.log("Bam nut Dang Nhap...")
        if not (self.actions.click_text("đăng nhập") or self.actions.click_if_found("btn_login")):
            self.actions.human_tap(640, 390)
        time.sleep(4)

        self.handle_profile_update_popup()

        for _ in range(15):
            if self.is_at_home():
                self.log("Dang nhap thanh cong va da vao man hinh Home!")
                return True
            self.actions.auto_dismiss_popups()
            time.sleep(2)

        return self.is_at_home()

    def handle_profile_update_popup(self):
        self.actions.click_text("đóng")
        self.actions.click_text("thoát")
        self.actions.auto_dismiss_popups()

    def is_at_home(self) -> bool:
        if self.actions.find_target("icon_home") or self.actions.find_target("icon_diemdanh"):
            return True
        xml = self.actions.app.dump_ui_xml()
        xml_lower = xml.casefold() if xml else ""
        return "quốc chiến" in xml_lower or "hoạt động" in xml_lower or "thành chính" in xml_lower

    def task_tam_quoc_lenh(self) -> bool:
        self.log("--- THUC HIEN: TAM QUOC LENH ---")
        if not (self.actions.click_if_found("icon_tam_quoc_lenh") or self.actions.click_text("tam quốc lệnh")):
            self.actions.human_tap(1150, 60)
        time.sleep(2)

        self.log("Nhan que boi mien phi...")
        self.actions.click_text("quẻ bói")
        time.sleep(1)
        if self.actions.click_text("miễn phí") or self.actions.click_if_found("btn_free"):
            time.sleep(1.5)
            self.actions.auto_dismiss_popups()

        self.log("Nhan diem binh mien phi...")
        self.actions.click_text("điểm binh")
        time.sleep(1)
        if self.actions.click_text("miễn phí") or self.actions.click_if_found("btn_free"):
            time.sleep(1.5)
            self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def task_hoat_dong(self) -> bool:
        self.log("--- THUC HIEN: HOAT DONG & DIEM DANH ---")
        if not (self.actions.click_if_found("icon_hoat_dong") or self.actions.click_text("hoạt động")):
            self.actions.human_tap(1080, 60)
        time.sleep(2)

        self.actions.click_text("điểm danh")
        time.sleep(1)
        self.actions.click_text("nhận")
        self.actions.click_if_found("btn_claim")
        self.actions.auto_dismiss_popups()

        self.actions.click_text("sôi nổi")
        time.sleep(1)
        self.actions.click_text("nhận tất cả")
        self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def task_xa_giao(self) -> bool:
        self.log("--- THUC HIEN: XA GIAO (THE LUC BAN BE) ---")
        if not (self.actions.click_if_found("icon_xa_giao") or self.actions.click_text("xã giao")):
            self.actions.human_tap(250, 660)
        time.sleep(2)

        self.actions.click_text("nhận nhanh")
        time.sleep(1)
        self.actions.click_text("tặng nhanh")
        time.sleep(1)
        self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def task_nhiem_vu(self) -> bool:
        self.log("--- THUC HIEN: NHIEM VU NGAY ---")
        if not (self.actions.click_if_found("icon_nhiem_vu") or self.actions.click_text("nhiệm vụ")):
            self.actions.human_tap(350, 660)
        time.sleep(2)

        self.actions.click_text("nhận tất cả")
        time.sleep(1)

        chest_coords = [(380, 130), (520, 130), (660, 130), (800, 130)]
        for cx, cy in chest_coords:
            self.actions.human_tap(cx, cy)
            time.sleep(0.6)
            self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def task_quoc_chien(self) -> bool:
        self.log("--- THUC HIEN: QUOC CHIEN (BAI MIEN CHIEN) ---")
        if not (self.actions.click_if_found("icon_quoc_chien") or self.actions.click_text("quốc chiến")):
            self.actions.human_tap(800, 360)
        time.sleep(3)

        if self.actions.click_text("bái") or self.actions.click_text("miễn chiến"):
            time.sleep(1.5)
            self.actions.auto_dismiss_popups()

        if self.actions.click_text("bổng lộc"):
            time.sleep(1)
            self.actions.click_text("nhận")
            self.actions.auto_dismiss_popups()

        self.actions.dismiss_by_back_key()
        time.sleep(1.5)
        return True

    def run_daily_tasks(self, account=None) -> bool:
        self.log("========== BAT DAU QUY TRINH DC3Q ==========")
        if account:
            if not self.login(account):
                self.log("Dang nhap that bai, bo qua tai khoan nay.")
                return False
        else:
            self.start()

        try:
            self.task_tam_quoc_lenh()
            self.task_hoat_dong()
            self.task_xa_giao()
            self.task_nhiem_vu()
            self.task_quoc_chien()
        except Exception as e:
            self.log(f"Loi trong qua trinh thuc hien nhiem vu: {e}")

        self.actions.auto_dismiss_popups()
        self.log("========== HOAN TAT QUY TRINH DC3Q ==========")
        return True

    def run(self):
        """Diem bat dau dieu phoi cac nhiem vu cua game DC3Q"""
        print(f"[{GAME_NAME}] Bat dau dieu phoi tren thiet bi: {getattr(self.device, 'serial', 'Unknown')}")
        self.run_daily_tasks()
        print(f"[{GAME_NAME}] Hoan tat chuoi dieu phoi.")


DC3QGame = DC3QDispatcher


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

    dispatcher = DC3QDispatcher(device=selected_device)
    dispatcher.run()


if __name__ == "__main__":
    main()
