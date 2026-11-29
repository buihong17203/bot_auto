"""
Module Mo Game: Xu ly nghiep vu kiem tra va khoi dong game NTA Game.
Vi tri: games/nta/app/mo_game.py
"""

import time
import logging

LOGGER = logging.getLogger("NTA_MoGame")
DEFAULT_PACKAGE = "com.nta.game"


def is_open(actions, package_name: str = DEFAULT_PACKAGE) -> bool:
    """Kiem tra xem game NTA co dang o foreground khong"""
    current_pkg = actions.app.get_current_focus_package()
    return current_pkg == package_name


def run(actions, package_name: str = DEFAULT_PACKAGE, timeout: int = 15) -> bool:
    """Kiem tra va mo game NTA len man hinh"""
    if is_open(actions, package_name):
        LOGGER.info("[NTA/MoGame] Game DA MO SAN tren man hinh.")
        return True

    LOGGER.info(f"[NTA/MoGame] Game CHUA MO. Tien hanh mo {package_name}...")
    actions.open_game(package_name)

    start = time.time()
    while time.time() - start < timeout:
        time.sleep(1.0)
        if is_open(actions, package_name):
            LOGGER.info("[NTA/MoGame] Game da mo thanh cong!")
            time.sleep(4.0)
            actions.auto_dismiss_popups()
            return True

    return is_open(actions, package_name)
