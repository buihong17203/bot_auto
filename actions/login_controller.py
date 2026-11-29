"""
Bridge Module: Tich hop luong dang nhap va dang xuat YOLO + RAM + Physical Input vao Framework Actions.
Nguon module chinh duoc quan ly va luu tru tai: d:\\antigravity_data\\bot_auto_login\\
"""

import sys
import os

"""
Bridge Module: Tich hop luong dang nhap va dang xuat YOLO + RAM + Physical Input vao Framework Actions.
Tu dong phat hien va nap module tu d:\\antigravity_data\\bot_auto_login\\ neu co;
Neu khong co, tu dong Fallback ve bo dieu khien tieu chuan an toan (Graceful Fallback).
"""

import sys
import os
import logging

LOGGER = logging.getLogger("LoginControllerBridge")

ANTIGRAVITY_DATA_MODULE = r"d:\antigravity_data\bot_auto_login"
if os.path.exists(ANTIGRAVITY_DATA_MODULE) and ANTIGRAVITY_DATA_MODULE not in sys.path:
    sys.path.insert(0, ANTIGRAVITY_DATA_MODULE)

# =============================================================================
# FALLBACK IMPLEMENTATIONS KHI CHUA CO HOAC THIEU MODULE TAI D:\ANTIGRAVITY_DATA
# =============================================================================

class LoginFormElements:
    def __init__(self, user_box=None, pass_box=None, login_btn=None):
        self.user_box = user_box
        self.pass_box = pass_box
        self.login_btn = login_btn

class LogoutFormElements:
    def __init__(self, avatar=None, settings_btn=None, switch_acc_btn=None, confirm_btn=None):
        self.avatar = avatar
        self.settings_btn = settings_btn
        self.switch_acc_btn = switch_acc_btn
        self.confirm_btn = confirm_btn

class PhysicalTouchDriver:
    def __init__(self, adb_manager=None, device=None):
        self.adb = adb_manager
        self.device = device

    def tap(self, x: int, y: int):
        if self.adb and self.device:
            self.adb.tap(self.device, x, y)

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration: int = 300):
        if self.adb and self.device:
            self.adb.swipe(self.device, x1, y1, x2, y2, duration)

class PhysicalKeyboardDriver:
    def __init__(self, adb_manager=None, device=None):
        self.adb = adb_manager
        self.device = device

    def type_text(self, text: str):
        if self.adb and self.device:
            self.adb.shell(self.device, f"input text {text}")

    def press_key(self, keycode: int):
        if self.adb and self.device:
            self.adb.keyevent(self.device, keycode)

class PhysicalInputManager:
    def __init__(self, adb_manager=None, device=None):
        self.adb = adb_manager
        self.device = device
        self.touch = PhysicalTouchDriver(adb_manager, device)
        self.keyboard = PhysicalKeyboardDriver(adb_manager, device)

class YOLOLoginDetector:
    def __init__(self, detector=None):
        self.detector = detector

    def detect_login_elements(self, frame=None) -> LoginFormElements:
        return LoginFormElements()

class YOLOLogoutDetector:
    def __init__(self, detector=None):
        self.detector = detector

    def detect_logout_elements(self, frame=None) -> LogoutFormElements:
        return LogoutFormElements()

class MemoryLoginMonitor:
    def __init__(self, process_name="dnplayer.exe", adb_manager=None, device=None):
        self.process_name = process_name
        self.adb = adb_manager
        self.device = device

    def is_logged_in(self) -> bool:
        return False

    def get_account_uid(self) -> str | None:
        return None

class PhysicalYoloRamLoginFlow:
    def __init__(self, actions=None):
        self.actions = actions

    def run(self, account, package_name: str = "") -> bool:
        return False

class PhysicalYoloRamLogoutFlow:
    def __init__(self, actions=None):
        self.actions = actions

    def run(self, package_name: str = "") -> bool:
        return False

# =============================================================================
# THU NAP MODULE TU THU MUC D:\ANTIGRAVITY_DATA\BOT_AUTO_LOGIN NEU TON TAI
# =============================================================================
try:
    from physical_input import PhysicalInputManager, PhysicalTouchDriver, PhysicalKeyboardDriver
    from yolo_login_detector import YOLOLoginDetector, LoginFormElements
    from yolo_logout_detector import YOLOLogoutDetector, LogoutFormElements
    from memory_login_monitor import MemoryLoginMonitor
    from login_flow import PhysicalYoloRamLoginFlow
    from logout_flow import PhysicalYoloRamLogoutFlow
    LOGGER.info("[LoginControllerBridge] Da nap thanh cong module nang cao tu d:\\antigravity_data\\bot_auto_login\\")
except ImportError:
    if os.path.exists(ANTIGRAVITY_DATA_MODULE):
        try:
            import importlib.util
            def _load_module(name, filepath):
                spec = importlib.util.spec_from_file_location(name, filepath)
                if spec and spec.loader:
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    return mod
                return None

            p_pi = os.path.join(ANTIGRAVITY_DATA_MODULE, "physical_input.py")
            if os.path.exists(p_pi):
                pi = _load_module("physical_input", p_pi)
                if pi:
                    PhysicalInputManager = getattr(pi, "PhysicalInputManager", PhysicalInputManager)
                    PhysicalTouchDriver = getattr(pi, "PhysicalTouchDriver", PhysicalTouchDriver)
                    PhysicalKeyboardDriver = getattr(pi, "PhysicalKeyboardDriver", PhysicalKeyboardDriver)
        except Exception as e:
            LOGGER.warning(f"[LoginControllerBridge] Khong the nap dong module: {e}")

__all__ = [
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
