"""
Unified Actions Package for AutoBot MultiDevice.
Bo thao tac nghiep vu dung chung cho tat ca cac loai game (Click thong minh, Vuot, Tat popup, Quan ly app, Tai khoan, Chong ban).
"""

from .gestures import GestureController
from .smart_click import SmartClickController
from .popup_handler import PopupHandler
from .app_controller import AppController
from .account_manager import AccountManager, Account

class GameActions:
    """
    Lop thao tac nghiep vu tong hop da nang.
    Tich hop toan bo cu chi nguoi that, thi giac AI, XML text click, quan ly app va tai khoan.
    """
    def __init__(self, device, detector, adb_manager):
        self.device = device
        self.detector = detector
        self.adb = adb_manager

        # Khoi tao cac controller con
        self.gestures = GestureController(self.adb, self.device)
        self.app = AppController(self.adb, self.device)
        self.smart_click = SmartClickController(self.adb, self.detector, self.gestures, self.device, self.app)
        self.popups = PopupHandler(self.smart_click, self.gestures, self.adb, self.device)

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

    # --- Thao tac AI & XML Smart Click ---
    def get_screenshot(self):
        return self.smart_click.get_screenshot()

    def find_target(self, target_label: str, threshold: float = 0.45):
        return self.smart_click.find_target(target_label, threshold)

    def find_all_targets(self, target_label: str, threshold: float = 0.45):
        return self.smart_click.find_all_targets(target_label, threshold)

    def click_if_found(self, target_label: str, threshold: float = 0.45, radius: int = 6) -> bool:
        return self.smart_click.click_if_found(target_label, threshold, radius)

    def wait_and_click(self, target_label: str, timeout: int = 15, threshold: float = 0.45, poll_interval: float = 1.0) -> bool:
        return self.smart_click.wait_and_click(target_label, timeout, threshold, poll_interval)

    def click_until_disappear(self, target_label: str, max_clicks: int = 5, delay: float = 1.0) -> bool:
        return self.smart_click.click_until_disappear(target_label, max_clicks, delay)

    def click_text(self, text_keyword: str) -> bool:
        """Click truc tiep nut co chu tren man hinh thong qua UI XML"""
        return self.smart_click.click_text(text_keyword)

    def wait_and_click_text(self, text_keyword: str, timeout: int = 15, poll_interval: float = 1.0) -> bool:
        return self.smart_click.wait_and_click_text(text_keyword, timeout, poll_interval)

    # --- Thao tac Pop-up & Thoat ---
    def auto_dismiss_popups(self, popup_labels: list = None, max_attempts: int = 5, delay: float = 0.8) -> int:
        return self.popups.auto_dismiss_popups(popup_labels, max_attempts, delay)

    def dismiss_by_back_key(self, wait_seconds: float = 1.0):
        return self.popups.dismiss_by_back_key(wait_seconds)

    # --- Thao tac Ung dung & Text Input ---
    def open_game(self, package_name: str, activity: str = None) -> bool:
        return self.app.open_game(package_name, activity)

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

__all__ = [
    "GameActions",
    "GestureController",
    "SmartClickController",
    "PopupHandler",
    "AppController",
    "AccountManager",
    "Account"
]
