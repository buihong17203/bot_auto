"""
Module Mo Game: Xu ly nghiep vu kiem tra va khoi dong game Quan Nhi Ca.
Vi tri: games/quannhica/app/mo_game.py
"""

import time
import logging

LOGGER = logging.getLogger("QuanNhiCa_MoGame")
DEFAULT_PACKAGE = "com.game.quannhica"


def is_open(actions, package_name: str = DEFAULT_PACKAGE) -> bool:
    """Kiem tra xem game Quan Nhi Ca co dang o foreground khong"""
    current_pkg = actions.app.get_current_focus_package()
    return current_pkg == package_name


def run(actions, package_name: str = DEFAULT_PACKAGE, timeout: int = 15) -> bool:
    """Kiem tra va mo game Quan Nhi Ca len man hinh"""
    if is_open(actions, package_name):
        LOGGER.info("[QuanNhiCa/MoGame] Game DA MO SAN tren man hinh.")
        return True

    LOGGER.info(f"[QuanNhiCa/MoGame] Game CHUA MO. Tien hanh mo {package_name}...")
    actions.open_game(package_name)

    start = time.time()
    while time.time() - start < timeout:
        time.sleep(1.0)
        if is_open(actions, package_name):
            LOGGER.info("[QuanNhiCa/MoGame] Game da mo thanh cong!")
            time.sleep(4.0)
            actions.auto_dismiss_popups()
            return True

    return is_open(actions, package_name)
