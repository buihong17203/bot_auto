"""
Module App Controller: Quan ly ung dung, nhap lieu van ban, UI Automator XML dump va phuc hoi ANR.
Tuong thich he thong Android thuc chien.
"""

import logging
import re
import time
import xml.etree.ElementTree as ET

LOGGER = logging.getLogger("bot_auto")

class AppController:
    def __init__(self, adb_manager, device, gestures=None):
        self.adb = adb_manager
        self.device = device
        self.gestures = gestures

    def set_gestures(self, gestures):
        self.gestures = gestures

    def get_current_focus_package(self) -> str:
        """Lay ten package cua cua so dang thuc su active tren man hinh (foreground)"""
        try:
            output = self.adb.shell(self.device, "dumpsys window")
            last_focus_pkg = ""
            for line in output.splitlines():
                if "mCurrentFocus=Window{" in line:
                    m = re.search(r"mCurrentFocus=Window\{[^\}]*\s+([^\s/]+)/", line)
                    if m:
                        last_focus_pkg = m.group(1).strip()
            return last_focus_pkg
        except Exception:
            return ""

    def is_game_open_and_active(self, package_names) -> bool:
        """Kiem tra xem package co dang active o foreground hay khong"""
        if isinstance(package_names, str):
            package_names = [package_names]
        current_pkg = self.get_current_focus_package()
        return current_pkg in package_names

    def physical_open_game(self, package_name: str, app_name: str = "Đại Chiến", activity: str = None) -> bool:
        """Mo game bang thao tac vat ly that"""
        # 1. Neu game da mo san -> khong can mo lai
        if self.is_game_open_and_active(package_name):
            LOGGER.info("Game %s da mo san tren man hinh.", package_name)
            return True

        LOGGER.info("Bat dau mo game %s (%s) bang thao tac vat ly that...", package_name, app_name)

        # 2. Thu tim icon game tren man hinh launcher (Home) va cham vat ly
        icon_coords = None
        if app_name:
            icon_coords = self.find_node_by_text(app_name)

        if icon_coords and self.gestures:
            LOGGER.info("Tim thay icon '%s' tai toa do %s, tien hanh cham vat ly that...", app_name, icon_coords)
            self.gestures.human_tap(icon_coords[0], icon_coords[1])
            time.sleep(3.0)
        else:
            # Mo ung dung thong qua launcher intent roi cham vat ly de active focus
            self.open_game(package_name, activity=activity)
            time.sleep(2.0)
            if self.gestures:
                self.gestures.human_tap(480, 270)

        # 3. Cho doi game mo len
        for _ in range(15):
            time.sleep(1.0)
            if self.is_game_open_and_active(package_name):
                LOGGER.info("Game %s da mo thanh cong!", package_name)
                return True

        return self.is_game_open_and_active(package_name)

    def open_game(self, package_name: str, activity: str = None) -> bool:
        """Khoi dong game thong qua package name hoac monkey launcher"""
        try:
            if activity:
                cmd = f"am start -n {package_name}/{activity}"
            else:
                cmd = f"monkey -p {package_name} -c android.intent.category.LAUNCHER 1"
            self.adb.shell(self.device, cmd)
            return True
        except Exception as e:
            LOGGER.error("Loi open_game: %s", e)
            return False

    def force_stop_game(self, package_name: str) -> bool:
        """Tat cuong che app game khi bi loi hoac can reset"""
        try:
            self.adb.shell(self.device, f"am force-stop {package_name}")
            return True
        except Exception:
            return False

    def restart_game(self, package_name: str, wait_before_open: float = 3.0) -> bool:
        """Khoi dong lai game tu dau"""
        self.force_stop_game(package_name)
        time.sleep(wait_before_open)
        return self.open_game(package_name)

    def is_game_running(self, package_name: str) -> bool:
        """Kiem tra xem tien trinh game co dang ton tai trong bo nho hay khong"""
        try:
            output = self.adb.shell(self.device, f"pidof {package_name}")
            return bool(output and output.strip())
        except Exception:
            return False

    def input_text(self, text: str) -> bool:
        """Nhap text an toan qua ADB input text, escape khoang trang hop le"""
        try:
            escaped = text.replace("%s", "%%s").replace(" ", "%s")
            self.adb.shell(self.device, f"input text {escaped}")
            return True
        except Exception as e:
            LOGGER.error("Loi input_text: %s", e)
            return False

    def clear_focused_text(self, max_chars: int = 40):
        """Xoa trang o input dang duoc focus (phuc vu xoa account/password cu)"""
        try:
            self.adb.shell(self.device, "input keyevent KEYCODE_MOVE_END")
            for _ in range(max_chars // 5 + 1):
                del_cmd = " ".join(["KEYCODE_DEL"] * 8)
                self.adb.shell(self.device, f"input keyevent {del_cmd}")
        except Exception:
            pass

    def dump_ui_xml(self) -> str:
        """Dump UI Automator XML hierarchy de doc truc tiep text va toa do component"""
        now = time.time()
        if hasattr(self, '_xml_cache') and hasattr(self, '_xml_time'):
            if now - self._xml_time < 1.0:
                return self._xml_cache
        remote_path = "/sdcard/window_dump.xml"
        try:
            self.adb.shell(self.device, f"rm -f {remote_path}")
            self.adb.shell(self.device, f"uiautomator dump {remote_path}")
            xml_str = self.adb.shell(self.device, f"cat {remote_path}")
            self.adb.shell(self.device, f"rm -f {remote_path}")
            if xml_str and xml_str.lstrip().startswith("<?xml"):
                self._xml_cache = xml_str
                self._xml_time = now
                return xml_str
            return ""
        except Exception as e:
            LOGGER.warning("Loi dump_ui_xml: %s", e)
            return ""

    def find_node_by_text(self, text_keyword: str, xml_str: str = None) -> tuple[int, int] | None:
        """Tim toa do tam cua node XML co chua chu text can tim"""
        if not xml_str:
            xml_str = self.dump_ui_xml()
        if not xml_str:
            return None

        try:
            root = ET.fromstring(xml_str)
            target = text_keyword.casefold()
            for node in root.iter("node"):
                node_text = f"{node.attrib.get('text', '')} {node.attrib.get('content-desc', '')}".casefold()
                if target in node_text:
                    bounds = node.attrib.get("bounds", "")
                    coords = [int(v) for v in re.findall(r"\d+", bounds)]
                    if len(coords) == 4:
                        cx = (coords[0] + coords[2]) // 2
                        cy = (coords[1] + coords[3]) // 2
                        return (cx, cy)
        except Exception:
            pass
        return None

    def recover_anr(self, package_name: str = None) -> bool:
        """Kiem tra va bam nut 'Doi' (Wait) neu Android hien thi hop thoai ung dung khong phan hoi (ANR)"""
        try:
            focus = self.adb.shell(self.device, "dumpsys window windows")
            if "Application Not Responding" in focus:
                LOGGER.warning("Phat hien ANR, dang thu bam nut Doi...")
                # Toa do mac dinh nut Doi tren popup ANR Android
                self.adb.tap(self.device, 324, 332)
                time.sleep(2)
                return True
        except Exception:
            pass
        return False
