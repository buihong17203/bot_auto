"""
Unified Actions Package for AutoBot MultiDevice.
Bo thao tac nghiep vu dung chung cho tat ca cac loai game (Click thong minh, Vuot, Tat popup, Quan ly app, Tai khoan, Chong ban).
"""

from .gestures import GestureController
from .smart_click import SmartClickController
from .popup_handler import PopupHandler
from .app_controller import AppController
from .account_manager import AccountManager, Account
from .dual_verifier import DualVerifierController
from .random_events import UniversalRandomEventHandler
from .login_controller import (
    PhysicalInputManager,
    PhysicalTouchDriver,
    PhysicalKeyboardDriver,
    YOLOLoginDetector,
    LoginFormElements,
    YOLOLogoutDetector,
    LogoutFormElements,
    MemoryLoginMonitor,
    PhysicalYoloRamLoginFlow,
    PhysicalYoloRamLogoutFlow
)

class GameActions:
    """
    Lop thao tac nghiep vu tong hop da nang.
    Tich hop toan bo cu chi nguoi that, thi giac AI, XML text click, quan ly app va tai khoan.
    Bo sung: Thao tac phan cung vat ly that, Vision Login/Logout va Giam sat bo nho RAM.
    """
    def __init__(self, device, detector, adb_manager):
        self.device = device
        self.detector = detector
        self.adb = adb_manager

        # Khoi tao cac controller con
        self.gestures = GestureController(self.adb, self.device)
        self.app = AppController(self.adb, self.device, gestures=self.gestures)
        self.smart_click = SmartClickController(self.adb, self.detector, self.gestures, self.device, self.app)
        self.popups = PopupHandler(self.smart_click, self.gestures, self.adb, self.device)
        if hasattr(self.smart_click, "dual_verifier") and self.smart_click.dual_verifier:
            self.smart_click.dual_verifier.popup_handler = self.popups
        
        # Thao tac vat ly va AI/RAM (Login & Logout)
        self.physical_input = PhysicalInputManager(self.adb, self.device)
        self.login_detector = YOLOLoginDetector(self.detector)
        self.logout_detector = YOLOLogoutDetector(self.detector)
        self.memory_monitor = MemoryLoginMonitor(process_name="dnplayer.exe", adb_manager=self.adb, device=self.device)

    # --- Thao tac Cu chi (Gestures) ---
    def human_tap(self, x: int, y: int, radius: int = 6, delay_range: tuple = (0.25, 0.65)):
        return self.gestures.human_tap(x, y, radius, delay_range)

    def human_swipe(self, x1: int, y1: int, x2: int, y2: int, duration: int = None):
        return self.gestures.human_swipe(x1, y1, x2, y2, duration)

    def swipe_up(self, distance: int = 400):
        return self.gestures.swipe_up(distance)

    def swipe_down(self, distance: int = 400):
        return self.gestures.swipe_down(distance)

    def swipe_left(self, distance: int = 500):
        return self.gestures.swipe_left(distance)

    def swipe_right(self, distance: int = 500):
        return self.gestures.swipe_right(distance)

    # --- Thao tac AI & XML Smart Click (Ket hop RAM + YOLO) ---
    def get_screenshot(self, force_adb: bool = False):
        return self.smart_click.get_screenshot(force_adb=force_adb)

    def get_ram_screenshot(self, force_adb: bool = False):
        """Doc Framebuffer truc tiep tu RAM Device Context (50ms)"""
        return self.smart_click.get_screenshot(force_adb=force_adb)

    def detect_yolo_ram(self, frame=None):
        """Nhan dien doi tuong bang YOLO truc tiep tren frame doc tu RAM"""
        return self.smart_click.detect_yolo_ram(frame=frame)

    def is_ram_active(self) -> bool:
        """Kiem tra tien trinh gia lap co dang ket noi RAM hay khong"""
        return self.smart_click.is_ram_active()

    def find_target(self, target_label: str, threshold: float = 0.45, frame=None):
        return self.smart_click.find_target(target_label, threshold, frame=frame)

    def find_all_targets(self, target_label: str, threshold: float = 0.45, frame=None):
        return self.smart_click.find_all_targets(target_label, threshold, frame=frame)

    def find_template(self, template_name: str, threshold: float = 0.65, frame=None):
        return self.smart_click.find_template(template_name, threshold=threshold, frame=frame)

    def match_template(self, template_img, threshold: float = 0.8, frame=None):
        return self.smart_click.match_template(template_img, threshold=threshold, frame=frame)

    def click_if_found(self, target_label: str, threshold: float = 0.45, radius: int = 6, frame=None) -> bool:
        return self.smart_click.click_if_found(target_label, threshold, radius, frame=frame)

    def wait_and_click(self, target_label: str, timeout: int = 15, threshold: float = 0.45, poll_interval: float = 1.0) -> bool:
        return self.smart_click.wait_and_click(target_label, timeout, threshold, poll_interval)

    def click_until_disappear(self, target_label: str, max_clicks: int = 5, delay: float = 1.0) -> bool:
        return self.smart_click.click_until_disappear(target_label, max_clicks, delay)

    def click_text(self, text_keyword: str) -> bool:
        """Click truc tiep nut co chu tren man hinh thong qua UI XML"""
        return self.smart_click.click_text(text_keyword)

    def wait_and_click_text(self, text_keyword: str, timeout: int = 15, poll_interval: float = 1.0) -> bool:
        return self.smart_click.wait_and_click_text(text_keyword, timeout, poll_interval)

    # --- Thao tac Xac thuc Kep 2 Lop (RAM / Vision + YOLO AI) ---
    def dual_click(self, target_label: str, threshold: float = 0.40, radius: int = 5) -> bool:
        """
        Click xac thuc dong thuan 2 lop:
        Lop 1: RAM Engine (neu co Root) hoac OpenCV Template Matching.
        Lop 2: YOLO AI kiem tra hop le va dam bao khong bi Popup che.
        """
        return self.smart_click.dual_click(target_label, threshold=threshold, radius=radius)

    def get_device_mode(self) -> str:
        """Kiem tra xem thiet bi dang chay ROOT_RAM_MODE hay UNIVERSAL_VISION_MODE"""
        return self.smart_click.get_device_mode()

    # --- Thao tac Pop-up & Thoat ---
    def auto_dismiss_popups(self, popup_labels: list = None, max_attempts: int = 5, delay: float = 0.8, use_ocr: bool = False, **kwargs) -> int:
        return self.popups.auto_dismiss_popups(popup_labels, max_attempts, delay, use_ocr=use_ocr)

    def handle_random_events(self, frame=None) -> bool:
        """Kiem tra va xu ly cac su kien ngau nhien (Loi mang tai file that bai config.json, mat ket noi...)"""
        return self.popups.handle_random_events(frame=frame)

    def dismiss_by_back_key(self, wait_seconds: float = 1.0):
        return self.popups.dismiss_by_back_key(wait_seconds)

    # --- Thao tac Ung dung & Text Input ---
    def open_game(self, package_name: str, activity: str = None) -> bool:
        return self.app.open_game(package_name, activity)

    def physical_open_game(self, package_name: str, app_name: str = "Đại Chiến", activity: str = None) -> bool:
        """Mo game bang thao tac vat ly that (Kernel touch driver)"""
        return self.app.physical_open_game(package_name, app_name, activity)

    def is_game_open(self, package_names) -> bool:
        """Kiem tra xem game da mo va dang active tren man hinh hay chua"""
        return self.app.is_game_open_and_active(package_names)

    def force_stop_game(self, package_name: str) -> bool:
        return self.app.force_stop_game(package_name)

    def restart_game(self, package_name: str, wait_before_open: float = 3.0) -> bool:
        return self.app.restart_game(package_name, wait_before_open)

    def is_game_running(self, package_name: str) -> bool:
        return self.app.is_game_running(package_name)

    def input_text(self, text: str) -> bool:
        return self.app.input_text(text)

    def clear_focused_text(self, max_chars: int = 40):
        return self.app.clear_focused_text(max_chars)

    def recover_anr(self, package_name: str = None) -> bool:
        return self.app.recover_anr(package_name)

    # --- Thao tac Nhap Vat Ly That, YOLO & RAM ---
    def physical_tap_screen(self, x: int, y: int, radius: int = 5):
        """Cham vat ly that vao driver cam ung /dev/input/event*"""
        return self.physical_input.physical_tap_on_screen(x, y, radius=radius)

    def physical_type(self, text: str):
        """Go van ban bang nhip go vat ly cua nguoi that"""
        return self.physical_input.physical_type_text(text)

    def physical_clear_and_type(self, text: str, tap_x: int = None, tap_y: int = None):
        """Cham o input, xoa sach va go text vat ly"""
        return self.physical_input.physical_clear_and_type(text, tap_x=tap_x, tap_y=tap_y)

    def detect_login_form(self, frame=None):
        """Chay YOLO nhan dien cac thanh phan form dang nhap"""
        if frame is None:
            frame = self.get_screenshot()
        return self.login_detector.detect_login_screen(frame)

    def verify_ram_data(self, target_str: str) -> bool:
        """Kiem tra chuoi tai khoan ton tai trong RAM"""
        return self.memory_monitor.verify_string_in_ram(target_str)

    # --- Thao tac Luong Dang Xuat (Logout Flow) ---
    def detect_logout_menu(self, frame=None):
        """Chay YOLO nhan dien nut Avatar hoac Cai Dat tren man hinh sanh"""
        if frame is None:
            frame = self.get_screenshot()
        return self.logout_detector.detect_in_game_menu(frame)

    def detect_logout_dialog(self, frame=None):
        """Chay YOLO nhan dien nut Dang Xuat va nut Xac Nhan trong dialog"""
        if frame is None:
            frame = self.get_screenshot()
        return self.logout_detector.detect_logout_dialog(frame)

    def physical_logout(self, package_name: str = None) -> bool:
        """Thuc thi toan bo luong dang xuat: YOLO + RAM + Thao tac vat ly"""
        pkg = package_name or "com.vplay.dc3q"
        flow = PhysicalYoloRamLogoutFlow(package_name=pkg, device_serial=getattr(self.device, 'serial', None))
        res = flow.execute_logout()
        flow.close()
        return res

__all__ = [
    "GameActions",
    "GestureController",
    "SmartClickController",
    "PopupHandler",
    "AppController",
    "AccountManager",
    "Account",
    "PhysicalInputManager",
    "PhysicalTouchDriver",
    "PhysicalKeyboardDriver",
    "YOLOLoginDetector",
    "LoginFormElements",
    "YOLOLogoutDetector",
    "LogoutFormElements",
    "MemoryLoginMonitor",
    "PhysicalYoloRamLoginFlow",
    "PhysicalYoloRamLogoutFlow"
]
