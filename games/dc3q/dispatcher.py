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
import datetime
import shutil
import argparse
import threading

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from models import ADBManager
from games.base_game import BaseGame
from actions.account_manager import Account, AccountManager
try:
    from .app import dang_nhap, dang_xuat, mo_game, su_kien_ngau_nhien, tam_quoc_lenh
except (ImportError, ValueError):
    from games.dc3q.app import dang_nhap, dang_xuat, mo_game, su_kien_ngau_nhien, tam_quoc_lenh

GAME_NAME = "Dai Chien Tam Quoc"
GAME_CODE = "dc3q"
PACKAGE_NAME = "com.daichien.mobile"
PACKAGE_ALIASES = ["com.daichien.mobile", "com.vplay.dc3q"]


class DC3QDispatcher(BaseGame):
    def __init__(self, device=None, config: dict = None):
        cfg = dict(config) if config else {}
        cfg_file = os.path.join(CURRENT_DIR, "config.yaml")
        if os.path.exists(cfg_file):
            try:
                import yaml
                with open(cfg_file, "r", encoding="utf-8") as f:
                    file_cfg = yaml.safe_load(f) or {}
                for k, v in file_cfg.items():
                    if k not in cfg:
                        cfg[k] = v
            except Exception:
                pass
        cfg.setdefault('name', GAME_NAME)
        cfg.setdefault('package_name', PACKAGE_NAME)
        dev = device if device is not None else self._detect_device()
        super().__init__(device=dev, config=cfg)
        self.log(f"--- [DUAL-VERIFIER] Che do thiet bi: {self.actions.get_device_mode()} ---")

        # Luong giam sat su kien ngau nhien chay ngam doc lap (Background Daemon Thread)
        self.action_lock = threading.Lock()
        self.event_watcher = su_kien_ngau_nhien.RandomEventWatcher(
            self.actions,
            check_interval=1.5,
            action_lock=self.action_lock
        )

    def _detect_device(self):
        adb = ADBManager()
        devices = adb.get_devices()
        if not devices:
            print("[CANH BAO] Khong tim thay thiet bi Android nao dang ket noi!")
            return None
        return devices[0]

    def is_game_open(self) -> bool:
        """Dau nao con goi module app/mo_game de kiem tra"""
        return mo_game.is_open(self.actions, PACKAGE_ALIASES)

    def open_game_if_needed(self) -> bool:
        """Dau nao con goi module app/mo_game de mo game neu chua mo"""
        return mo_game.run(self.actions, self.package_name, PACKAGE_ALIASES)

    def login(self, account: Account) -> bool:
        """
        Goi logic dang nhap rieng cua game DC3Q trong games/dc3q/app/dang_nhap.py
        Ket hop: AI YOLO Vision + Kiem tra RAM + Nhap lieu vat ly that
        """
        self.log(f"--- [APP/DANG_NHAP] Dang nhap tai khoan: {account.username} ---")
        if hasattr(self, 'event_watcher') and self.event_watcher:
            self.event_watcher.pause()
        try:
            return dang_nhap.run(self.actions, account, self.package_name)
        finally:
            if hasattr(self, 'event_watcher') and self.event_watcher:
                self.event_watcher.resume()

    def logout(self, account=None) -> bool:
        """
        Goi logic dang xuat rieng cua game DC3Q trong games/dc3q/app/dang_xuat.py
        Ket hop: AI YOLO Vision + Giam sat RAM + Cham vat ly that
        """
        self.log("--- [APP/DANG_XUAT] Tien hanh dang xuat khoi game ---")
        if hasattr(self, 'event_watcher') and self.event_watcher:
            self.event_watcher.pause()
        try:
            return dang_xuat.run(self.actions, self.package_name, account=account)
        finally:
            if hasattr(self, 'event_watcher') and self.event_watcher:
                self.event_watcher.resume()

    def handle_random_events(self, frame=None) -> bool:
        """
        Dau nao con goi module app/su_kien_ngau_nhien de xu ly cac pop-up va su kien bat ngo
        (nhu 'Chua Cong con do chu', 'Dich quan tap kich', mat mang, bao li xi...)
        """
        return su_kien_ngau_nhien.run(self.actions, frame=frame)

    def handle_profile_update_popup(self):
        self.actions.click_text("đóng")
        self.actions.click_text("thoát")
        self.actions.auto_dismiss_popups()

    def is_at_home(self) -> bool:
        # 1. Kiem tra focus: Neu dang o form dang nhap AuthenActivity thi tuyet doi KHONG phai HOME
        try:
            focus = self.adb.shell(self.device, "dumpsys window | grep -E 'mCurrentFocus'").strip()
            if "AuthenActivity" in focus:
                return False
        except Exception:
            pass

        # 2. Kiem tra qua RAM Frame matching cac bieu tuong dac trung cua sanh chinh (HOME)
        frame = self.actions.get_ram_screenshot()
        if frame is None:
            return False

        # Su dung cac template dac trung nhat voi nguong tin cay chuan (>= 0.72)
        home_indicators = [
            "screen_quan-su_01",
            "screen_quan-su_02",
            "screen_hoat-dong_01",
            "screen_hoat-dong_02",
            "screen_tam-quoc-lenh_01",
            "screen_tam-quoc-lenh_02",
            "screen_avatar_home"
        ]

        for tpl_key in home_indicators:
            target = self.actions.find_target(tpl_key, threshold=0.72, frame=frame)
            if target is not None:
                try:
                    from .app.ram_tracker import tracker
                    cx, cy = target.get('center', (0, 0))
                    conf = target.get('confidence', 0.9)
                    tracker.update_element(tpl_key, cx, cy, confidence=conf, screen="HOME")
                except Exception:
                    pass
                return True

        return False

    def execute_task(self, task_name: str) -> bool:
        """Thuc thi mot nhiem vu theo ten task tu config.yaml hoac tham so CLI"""
        t_key = task_name.strip().lower()
        self.log(f"--- [TASK] Bat dau thuc thi: {t_key.upper()} ---")
        self.handle_random_events()
        res = False
        try:
            if t_key in ("tam_quoc_lenh", "tql"):
                res = self.task_tam_quoc_lenh()
            elif t_key in ("hoat_dong", "hd"):
                res = self.task_hoat_dong()
            elif t_key in ("xa_giao", "xg"):
                res = self.task_xa_giao()
            elif t_key in ("nhiem_vu", "nv"):
                res = self.task_nhiem_vu()
            elif t_key in ("quoc_chien", "qc"):
                res = self.task_quoc_chien()
            else:
                self.log(f"[TASK] [CANH BAO] Khong ho tro nhiem vu: '{task_name}'")
                return False
        except Exception as e:
            self.log(f"[TASK] Loi ngoai le khi thuc thi nhiem vu '{task_name}': {e}")
            res = False
        finally:
            self.handle_random_events()
            self.actions.auto_dismiss_popups()
        return res

    def task_tam_quoc_lenh(self) -> bool:
        """
        Nghiep vu Tam Quoc Lenh rieng biet (games/dc3q/app/tam_quoc_lenh.py):
        LUON LUON doc va cap nhat toa do thoi gian thuc tu RAM Frame.
        """
        self.log("--- THUC HIEN: TAM QUOC LENH (REAL-TIME RAM MATCHING) ---")
        return tam_quoc_lenh.run(self.actions, action_lock=self.action_lock)

    def task_hoat_dong(self) -> bool:
        self.log("--- THUC HIEN: HOAT DONG & DIEM DANH (THAO TAC VAT LY THAT) ---")
        # Mo Hoat Dong: Uu tien template thuc te / dual_click / text click
        opened = self.actions.dual_click("hoat_dong")
        if not opened:
            opened = self.actions.click_if_found("screen_hoat-dong_01") or self.actions.click_if_found("screen_hoat-dong_02")
        if not opened:
            opened = self.actions.click_text("hoạt động")
        if not opened:
            self.actions.human_tap(40, 305)
        time.sleep(2.5)

        self.log("Diem danh va nhan qua...")
        self.actions.click_text("điểm danh")
        time.sleep(1)
        self.actions.click_text("nhận")
        self.actions.human_tap(750, 250)
        self.actions.auto_dismiss_popups()

        self.log("Nhan qua soi noi...")
        self.actions.click_text("sôi nổi")
        time.sleep(1)
        self.actions.click_text("nhận tất cả")
        self.actions.human_tap(820, 480)
        self.actions.auto_dismiss_popups()

        # Thoat Hoat Dong: Uu tien bam nut Dong / X tren UI thay vi phim Back/Esc
        if not self.actions.click_text("đóng"):
            self.actions.human_tap(900, 50)
        time.sleep(1.5)
        return True

    def task_xa_giao(self) -> bool:
        self.log("--- THUC HIEN: XA GIAO (THE LUC BAN BE - THAO TAC VAT LY THAT) ---")
        # Mo Xa Giao: Uu tien template thuc te / dual_click / text click
        opened = self.actions.dual_click("xa_giao")
        if not opened:
            opened = self.actions.click_if_found("screen_xa-giao_01") or self.actions.click_if_found("screen_xa-giao_02")
        if not opened:
            opened = self.actions.click_text("xã giao")
        if not opened:
            self.actions.human_tap(845, 500)
        time.sleep(2.5)

        self.log("Nhan va tang the luc ban be...")
        if not self.actions.click_text("nhận nhanh"):
            self.actions.human_tap(350, 480)
        time.sleep(1)
        if not self.actions.click_text("tặng nhanh"):
            self.actions.human_tap(600, 480)
        time.sleep(1)
        self.actions.auto_dismiss_popups()

        # Thoat Xa Giao: Uu tien bam nut Dong / X tren UI thay vi phim Back/Esc
        if not self.actions.click_text("đóng"):
            self.actions.human_tap(880, 60)
        time.sleep(1.5)
        return True

    def task_nhiem_vu(self) -> bool:
        self.log("--- THUC HIEN: NHIEM VU NGAY (THAO TAC VAT LY THAT) ---")
        # Mo Nhiem Vu: Uu tien template thuc te / dual_click / text click
        opened = self.actions.dual_click("nhiem_vu")
        if not opened:
            opened = self.actions.click_if_found("screen_nhiem-vu_01")
        if not opened:
            opened = self.actions.click_text("nhiệm vụ")
        if not opened:
            self.actions.human_tap(40, 150)
        time.sleep(2.5)

        self.log("Nhan tat ca nhiem vu...")
        if not self.actions.click_text("nhận tất cả"):
            self.actions.human_tap(820, 480)
        time.sleep(1)

        self.log("Nhan ruong tien do ngay...")
        chest_coords = [(280, 90), (390, 90), (500, 90), (610, 90), (720, 90)]
        for cx, cy in chest_coords:
            self.actions.human_tap(cx, cy)
            time.sleep(0.5)
            self.actions.auto_dismiss_popups()

        # Thoat Nhiem Vu: Uu tien bam nut Dong / X tren UI thay vi phim Back/Esc
        if not self.actions.click_text("đóng"):
            self.actions.human_tap(900, 50)
        time.sleep(1.5)
        return True

    def task_quoc_chien(self) -> bool:
        self.log("--- THUC HIEN: QUOC CHIEN & BAI MIEN CHIEN (THAO TAC VAT LY THAT) ---")
        # Mo Quoc Chien
        if not (self.actions.click_if_found("screen_quoc-chien_01") or self.actions.click_text("quốc chiến")):
            self.actions.human_tap(900, 210)
        time.sleep(1.5)
        if self.actions.click_text("bái") or self.actions.click_text("miễn chiến"):
            time.sleep(1.5)
            self.actions.auto_dismiss_popups()

        if self.actions.click_text("bổng lộc"):
            time.sleep(1)
            self.actions.click_text("nhận")
            self.actions.auto_dismiss_popups()

        # Thoat Quoc Chien: Bam dong / tro ve
        if not (self.actions.click_text("đóng") or self.actions.click_text("trở về")):
            self.actions.human_tap(930, 30)
        time.sleep(1.5)
        return True

    def run_daily_tasks(self, account=None) -> bool:
        self.log("========== BAT DAU TOAN BO NHIEM VU DC3Q (THAO TAC VAT LY THAT) ==========")
        # Kiem tra xac dinh chac chan da o man HOME truoc khi bat dau
        if not self.is_at_home():
            self.log("[DC3Q] Kiem tra lai man hinh HOME truoc khi chay chuoi nhiem vu...")
            for _ in range(5):
                self.handle_random_events()
                if self.is_at_home():
                    break
                time.sleep(1.5)

        if not self.is_at_home():
            self.log("[DC3Q] [CANH BAO] Khong the xac dinh man hinh HOME! Huy chuoi nhiem vu de dam bao an toan.")
            return False

        tasks_to_run = self.config.get('daily_tasks') or ["tam_quoc_lenh", "hoat_dong", "xa_giao", "nhiem_vu", "quoc_chien"]
        for t in tasks_to_run:
            self.execute_task(t)
        self.log("========== HOAN TAT TOAN BO NHIEM VU DC3Q ==========")
        return True

    def check_and_recover_out_game(self) -> bool:
        """
        Xu ly su co, Crash Recovery:
        Nhan dien man hinh out-game (vang app ra launcher) de khoi dong lai game.
        """
        if not self.is_game_open():
            self.log("[CRASH RECOVERY] >>> Phat hien game bi OUT ra ngoai (Launcher/Crash)!")
            self.log("[CRASH RECOVERY] Tien hanh khoi dong lai game Dai Chien Tam Quoc...")
            self.open_game_if_needed()
            time.sleep(6.0)
            self.handle_random_events()
            # Neu sau khi khoi dong lai thay da vao game cu, tien hanh dang xuat
            self.ensure_clean_logged_out_state()
            return True
        return False

    def ensure_clean_logged_out_state(self, wait_timeout: int = 15) -> bool:
        """
        Kiem tra trang thai khoi chay:
        Neu vao game thay DA DANG NHAP tai khoan truoc do (o sanh chinh hoac trong game),
        bat buoc tien hanh DANG XUAT truoc khi chay de dua game ve form AuthenActivity sach se.
        """
        self.log("\n=======================================================")
        self.log("[KHOI DONG] KIEM TRA TRANG THAI DANG NHAP BAN DAU CUA GAME...")
        self.log("=======================================================")

        # Cho game on dinh va xu ly cac pop-up ngau nhien (cap nhat thong tin, ban moi, popup...)
        self.handle_random_events()
        time.sleep(1.0)

        # Vong lap cho man hinh game on dinh (cho form AuthenActivity hoac vao han trong game)
        start_wait = time.time()
        while time.time() - start_wait < wait_timeout:
            focus = ""
            try:
                focus = self.adb.shell(self.device, "dumpsys window | grep -E 'mCurrentFocus'").strip()
            except Exception:
                pass

            # Truong hop 1: Da o san man hinh AuthenActivity (Form Dang Nhap)
            if "AuthenActivity" in focus:
                self.log("[KHOI DONG] >>> Game dang o SAN man hinh Dang Nhap (AuthenActivity). San sang chay!")
                return True

            # Truong hop 2: Kiem tra xem da vao sanh chinh HOME chua
            if self.is_at_home():
                self.log("[KHOI DONG] >>> Phat hien game dang o SANH CHINH (HOME) cua tai khoan cu!")
                break

            time.sleep(1.5)

        # Neu khong o AuthenActivity ma game dang chay -> DA DANG NHAP TAI KHOAN CU
        self.log(f"[KHOI DONG] >>> Phat hien game DA DANG NHAP TAI KHOAN CU truoc do (Focus: {focus})!")
        self.log("[KHOI DONG] >>> YEU CAU BAT BUOC: Tien hanh DANG XUAT truoc khi chay de lam sach moi truong...")

        # Thuc hien tien trinh dang xuat 5 buoc chuan
        logout_ok = self.logout()
        if logout_ok:
            self.log("[KHOI DONG] >>> DANG XUAT THANH CONG! Game da ve form AuthenActivity. San sang nap tai khoan dau tien.\n")
            time.sleep(2.0)
            return True

        # Neu lan 1 chua thanh cong, dong pop-up qua UI va thu lai lan 2
        self.log("[KHOI DONG] [CANH BAO] Dang xuat lan 1 chua hoan tat. Dang kiem tra popup va thu lai lan 2...")
        self.handle_random_events()
        self.actions.auto_dismiss_popups()
        time.sleep(1.5)
        logout_ok = self.logout()
        if logout_ok:
            self.log("[KHOI DONG] >>> Dang xuat lan 2 THANH CONG! San sang nap tai khoan.\n")
            time.sleep(2.0)
            return True

        self.log("[KHOI DONG] [CANH BAO] Chua xac nhan duoc AuthenActivity. Van tiep tuc vao chu ky dang nhap...")
        return False

    def is_curfew_cutoff_time(self) -> bool:
        """
        Co che cutoff luc 22:59 truoc gio chot ngay/bao tri:
        Neu thoi gian roi vao 22:59, bot tam dung nhan tai khoan moi de tranh loi chot ngay.
        """
        now = datetime.datetime.now()
        if now.hour == 22 and now.minute >= 59:
            self.log(f"[GIOI NGHIEM] >>> DANG TRONG GIO GIOI NGHIEM ({now.strftime('%H:%M:%S')})! Tam dung truoc moc 23:00.")
            return True
        return False

    def cleanup_monthly_logs(self, max_days: int = 30):
        """
        Tu dong don dep log hang thang:
        Xoa hoac don dep cac file backup/log cu hon 30 ngay tai docs/accounts_backup/.
        """
        backup_dir = os.path.join(PROJECT_ROOT, "docs", "accounts_backup")
        if not os.path.exists(backup_dir):
            return

        now_ts = time.time()
        cutoff_sec = max_days * 86400
        cleaned_count = 0

        for f in os.listdir(backup_dir):
            file_path = os.path.join(backup_dir, f)
            if os.path.isfile(file_path):
                file_age = now_ts - os.path.getmtime(file_path)
                if file_age > cutoff_sec:
                    try:
                        os.remove(file_path)
                        cleaned_count += 1
                    except Exception:
                        pass

        if cleaned_count > 0:
            self.log(f"[DON DEP LOG] Da don dep {cleaned_count} file log/backup cu hon {max_days} ngay.")

    @staticmethod
    def reset_runtime_accounts(runtime_file: str = None, backup_prefix: str = "accounts_runtime_backup") -> str | None:
        """
        Sao luu file accounts_runtime.csv sang docs/accounts_backup/ va reset ve trang thai trong ban dau.
        Tra ve duong dan file backup (neu co sao luu) hoac chuoi rong neu chi reset file.
        """
        if not runtime_file:
            runtime_file = os.path.join(CURRENT_DIR, "data", "accounts", "accounts_runtime.csv")

        backup_dir = os.path.join(PROJECT_ROOT, "docs", "accounts_backup")
        os.makedirs(backup_dir, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(backup_dir, f"{backup_prefix}_{stamp}.csv")

        saved_backup = ""
        if os.path.exists(runtime_file):
            try:
                shutil.copy(runtime_file, backup_path)
                saved_backup = backup_path
            except Exception as e:
                print(f"[CANH BAO] Khong the sao luu runtime: {e}", flush=True)

        os.makedirs(os.path.dirname(runtime_file), exist_ok=True)
        with open(runtime_file, "w", encoding="utf-8-sig", newline="") as f:
            f.write("id,status,attempts,last_task,timestamp,note\n")
        return saved_backup

    def check_and_reset_daily_accounts(self, acc_mgr, runtime_file: str, reset_hour: int = 23) -> bool:
        """
        Quan ly Runtime & Chu ky ngay moi (Rollover):
        - Tu dong sao luu lich su chay moi ngay sang docs/accounts_backup/
        - Cap nhat accounts.csv, reset trang thai task luc 23:00 (hoac moc gio cau hinh).
        - Don dep log cu.
        """
        now = datetime.datetime.now()
        today_str = now.strftime("%Y-%m-%d")
        marker_file = os.path.join(CURRENT_DIR, "data", "accounts", f".last_daily_reset_{reset_hour}h")

        last_reset_date = ""
        if os.path.exists(marker_file):
            try:
                with open(marker_file, "r", encoding="utf-8") as f:
                    last_reset_date = f.read().strip()
            except Exception:
                pass

        # Kiem tra dieu kien: Da toi hoac qua gio reset va ngay hom nay chua reset
        if now.hour >= reset_hour and last_reset_date != today_str:
            self.log(f"\n=======================================================")
            self.log(f"[ROLLOVER] >>> CHU KY NGAY MOI: MOC {reset_hour}:00 ({today_str})! <<<")
            self.log(f"[ROLLOVER] Tu dong sao luu lich su chay va reset runtime accounts...")
            self.log(f"=======================================================")

            try:
                backup_path = self.reset_runtime_accounts(
                    runtime_file,
                    backup_prefix=f"runtime_backup_{today_str}_{reset_hour}h"
                )
                if backup_path:
                    self.log(f"[ROLLOVER] Da sao luu lich su chay sang: {backup_path}")
                self.log("[ROLLOVER] >>> DA LAM MOI ACCOUNTS_RUNTIME.CSV THANH CONG!")
            except Exception as e:
                self.log(f"[LOI] Khong the lam moi file runtime: {e}")
                return False

            # 3. Ghi lai moc ngay hom nay da reset
            try:
                with open(marker_file, "w", encoding="utf-8") as f:
                    f.write(today_str)
            except Exception:
                pass

            # 4. Don dep log hang thang
            self.cleanup_monthly_logs(max_days=30)

            # 5. Nap lai danh sach tai khoan trong AccountManager
            acc_mgr.load_accounts()
            return True

        return False

    def run(self, max_accounts: int = None, continuous: bool = False, tasks: list = None):
        """
        Diem bat dau dieu phoi: Luong kiem tra tuan hoan tai khoan (Dang Nhap -> Tasks -> Dang Xuat -> Xoay vong).
        Ho tro chay linh hoat danh sach tasks theo cau hinh config.yaml hoac tham so CLI.
        """
        print(f"\n[{GAME_NAME}] Bat dau kiem tra tuan hoan tren thiet bi: {getattr(self.device, 'serial', 'Unknown')}")

        # Xac dinh danh sach nhiem vu can chay cho moi tai khoan
        if tasks is not None and len(tasks) > 0:
            active_tasks = tasks
        elif self.config.get('daily_tasks'):
            active_tasks = list(self.config['daily_tasks'])
        else:
            active_tasks = ["tam_quoc_lenh"]
        self.log(f">>> [DC3Q] Danh sach tasks duoc kich hoat: {active_tasks}")

        # 1. Dau nao con goi module app/mo_game de dam bao game da mo tren man hinh
        if not self.is_game_open():
            self.log(">>> [DC3Q] Game CHUA MO tren man hinh. Goi app/mo_game de khoi dong...")
            self.open_game_if_needed()
            time.sleep(4.0)
        else:
            self.log(">>> [DC3Q] Game DA MO SAN tren man hinh. San sang vao luong tuan hoan...")

        # 2. KIEM TRA KHOI CHAY: Neu vao thay da dang nhap roi thi tien hanh dang xuat truoc khi chay
        self.ensure_clean_logged_out_state()

        # 3. Doc danh sach tai khoan tu accounts.csv
        acc_file = os.path.join(CURRENT_DIR, "data", "accounts", "accounts.csv")
        if not os.path.exists(acc_file):
            self.log(f"Khong tim thay file tai khoan tai: {acc_file}")
            return

        acc_mgr = AccountManager(acc_file)
        count = 0

        # Kiem tra moc reset chu ky ngay moi (mac dinh moc 23:00)
        reset_hour = self.config.get('daily_reset_hour', 23)
        self.check_and_reset_daily_accounts(acc_mgr, acc_mgr.runtime_file, reset_hour=reset_hour)

        # 4. KHOI DONG LUONG SU KIEN NGAU NHIEN (CHAY NGAM DOC LAP)
        self.log(">>> [DC3Q] KHOI DONG LUONG SU KIEN NGAU NHIEN (BACKGROUND WATCHER)...")
        self.event_watcher.start()

        try:
            while True:
                # 1. Kiem tra gio gioi nghiem (Cutoff 22:59 truoc gio chot ngay/bao tri)
                if self.is_curfew_cutoff_time():
                    self.log("[GIOI NGHIEM] Dang trong khung gio 22:59. Tam dung 30s de cho moc 23:00 Rollover...")
                    time.sleep(30.0)
                    continue

                # 2. Kiem tra Crash Recovery: Phuc hoi neu game bi vang ra ngoai launcher
                self.check_and_recover_out_game()

                # 3. Kiem tra moc reset hang ngay de Rollover chu ky ngay moi
                if self.check_and_reset_daily_accounts(acc_mgr, acc_mgr.runtime_file, reset_hour=reset_hour):
                    count = 0  # Reset lai so luong tai khoan da chay khi qua ngay moi

                if max_accounts and count >= max_accounts:
                    self.log(f"Da dat so luong gioi han {max_accounts} tai khoan.")
                    break

                account = acc_mgr.get_next_available_account(worker_tag=getattr(self.device, 'serial', 'DEV'))
                if not account:
                    self.log(">>> [TUAN HOAN] Tat ca tai khoan trong danh sach da hoan thanh cho chu ky hien tai!")
                    now = datetime.datetime.now()
                    self.log(f"[TUAN HOAN] Thoi gian hien tai: {now.strftime('%H:%M:%S %d/%m/%Y')}.")
                    if continuous:
                        self.log("[TUAN HOAN] Che do continuous dang bat: Nghi 60s va tiep tuc chu ky...")
                        time.sleep(60.0)
                        continue
                    else:
                        break

                self.log(f"\n=======================================================")
                self.log(f"[TUAN HOAN] TAI KHOAN #{account.id}: {account.username}")
                self.log(f"=======================================================")
                acc_mgr.update_account_status(account.id, "RUNNING", last_task="START")

                # =============================================================
                # BUOC 1: DANG NHAP TAI KHOAN
                # =============================================================
                login_ok = self.login(account)

                if not login_ok:
                    self.log(f"[TUAN HOAN] Dang nhap THAT BAI cho tai khoan {account.username}! Khong the tiep tuc chu ky nay.")
                    acc_mgr.update_account_status(account.id, "ERROR", last_task="LOGIN_FAILED")
                    time.sleep(3.0)
                    # Thu dang xuat / dua ve form AuthenActivity truoc khi thu acc tiep
                    self.logout(account=account)
                    continue

                self.log(f"[TUAN HOAN] >>> Dang nhap thanh cong va da vao SANH CHINH (HOME): {account.username}!")
                acc_mgr.update_account_status(account.id, "RUNNING", last_task="LOGIN_OK")

                # =============================================================
                # BUOC 2: THUC HIEN CAC NHIEM VU (TASKS) THEO CAU HINH
                # =============================================================
                self.log(f"[TUAN HOAN] >>> BAT DAU CHUOI NHIEM VU: {active_tasks}...")
                for t_name in active_tasks:
                    t_clean = t_name.strip()
                    t_ok = self.execute_task(t_clean)
                    if t_ok:
                        self.log(f"[TUAN HOAN] >>> Nhiem vu '{t_clean}' HOAN TAT!")
                        acc_mgr.update_account_status(account.id, "RUNNING", last_task=f"{t_clean.upper()}_DONE")
                    else:
                        self.log(f"[TUAN HOAN] [CANH BAO] Nhiem vu '{t_clean}' chua hoan tat day du.")
                        acc_mgr.update_account_status(account.id, "RUNNING", last_task=f"{t_clean.upper()}_PARTIAL")
                    time.sleep(1.0)

                time.sleep(1.5)

                # =============================================================
                # BUOC 3: DANG XUAT TAI KHOAN (HO TRO RETRY TU DONG NEU MANG LAG)
                # =============================================================
                self.log(f"[TUAN HOAN] Tien hanh dang xuat de hoan tat chu ky tai khoan...")
                logout_ok = False
                for logout_try in range(3):
                    logout_ok = self.logout(account=account)
                    if logout_ok:
                        break

                    self.log(f"[TUAN HOAN] [CANH BAO] Dang xuat lan {logout_try + 1} chua ve form Login (do lag mang/miss cham). Dang kiem tra va thu lai...")
                    time.sleep(2.5)
                    try:
                        focus = self.adb.shell(self.device, "dumpsys window | grep -E 'mCurrentFocus'").strip()
                    except Exception:
                        focus = ""
                    if "AuthenActivity" in focus:
                        self.log("[TUAN HOAN] >>> Game da cap nhat ve AuthenActivity! Xac nhan dang xuat thanh cong.")
                        logout_ok = True
                        break

                    # Neu van con o trong game / Sanh chinh: Giai phong popup & tieu diem roi thu lai
                    self.handle_random_events()
                    self.actions.human_tap(200, 200)
                    time.sleep(1.0)

                if not logout_ok:
                    # Neu sau 3 lan van chua thoat duoc: Thu khoi dong lai game de kiem tra lai trang thai sach
                    self.log("[TUAN HOAN] [CUU HO] Thu khoi dong lai app game de dua ve trang thai dang nhap sach...")
                    try:
                        self.adb.shell(self.device, f"am force-stop {self.package_name}")
                        time.sleep(2.0)
                        self.open_game_if_needed()
                        time.sleep(5.0)
                        logout_ok = self.ensure_clean_logged_out_state()
                    except Exception as e:
                        self.log(f"[TUAN HOAN] Cuu ho khoi dong lai that bai: {e}")

                if logout_ok:
                    self.log(f"[TUAN HOAN] >>> Dang xuat thanh cong!")
                    acc_mgr.update_account_status(account.id, "DONE", last_task="LOGOUT_DONE")
                else:
                    self.log(f"[TUAN HOAN] [NGHIEM TRONG] Dang xuat THAT BAI sau tat ca cac nỗ luc! Game van chua quay ve man hinh Dang Nhap.")
                    acc_mgr.update_account_status(account.id, "ERROR", last_task="LOGOUT_FAILED")
                    # Khong chuyen acc khi chua thoat duoc acc cu de tranh ket
                    self.log(f"[TUAN HOAN] Dung chu ky de tranh tinh trang ket tai khoan cu!")
                    break

                count += 1
                self.log(f"[TUAN HOAN] Hoan tat chu ky #{count} (Dang nhap -> Tasks -> Dang xuat). Chuyen sang tai khoan tiep theo...\n")
                time.sleep(2.0)

        finally:
            self.event_watcher.stop()

        print(f"\n[{GAME_NAME}] Hoan tat toan bo chuoi kiem tra tuan hoan ({count} tai khoan) tren thiet bi!\n")


DC3QGame = DC3QDispatcher


def main():
    parser = argparse.ArgumentParser(description=f"Tram dieu phoi game {GAME_NAME}")
    parser.add_argument("--device", type=str, default=None, help="Serial thiet bi cu the")
    parser.add_argument("--max-accounts", type=int, default=None, help="So luong tai khoan can chay (mac dinh chay het)")
    parser.add_argument("--continuous", action="store_true", help="Chay lien tuc, tu dong cho den gio reset hang ngay lam moi danh sach va chay tiep")
    parser.add_argument("--tasks", type=str, default=None, help="Danh sach tasks (cach nhau boi dau phay, vd: tam_quoc_lenh,hoat_dong hoac 'all')")
    parser.add_argument("--reset", action="store_true", help="Sao luu va reset trang thai accounts_runtime.csv ve ban dau")
    args = parser.parse_args()

    if args.reset:
        backup_path = DC3QDispatcher.reset_runtime_accounts()
        print(f"[*] Da reset trang thai tai khoan (accounts_runtime.csv) ve trong!", flush=True)
        if backup_path:
            print(f"[*] Da sao luu ban cu sang: {backup_path}", flush=True)
        if not args.tasks and not args.continuous and args.max_accounts is None:
            return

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

    task_filter = None
    if args.tasks:
        if args.tasks.strip().lower() == "all":
            task_filter = ["tam_quoc_lenh", "hoat_dong", "xa_giao", "nhiem_vu", "quoc_chien"]
        else:
            task_filter = [t.strip() for t in args.tasks.split(",") if t.strip()]

    dispatcher = DC3QDispatcher(device=selected_device)
    dispatcher.run(max_accounts=args.max_accounts, continuous=args.continuous, tasks=task_filter)


if __name__ == "__main__":
    main()
