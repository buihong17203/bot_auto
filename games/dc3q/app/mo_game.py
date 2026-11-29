"""
Module Mo Game: Xu ly nghiep vu kiem tra va khoi dong game Dai Chien Tam Quoc (DC3Q).
Vi tri: games/dc3q/app/mo_game.py

Nhiem vu:
1. Kiem tra xem game DC3Q da thuc su duoc mo va hien thi tren man hinh (foreground focus) hay chua.
2. Neu chua mo: Tu dong thuc hien khoi dong ung dung, cho game tai xong giao dien va dong cac pop-up mo dau.
3. Neu da mo: Xac nhan trang thai de dau nao con chay tiep toan bo nhiem vu ma khong can thao tac thua.
"""

import time
import logging

LOGGER = logging.getLogger("DC3Q_MoGame")

DEFAULT_PACKAGE = "com.daichien.mobile"
DEFAULT_ALIASES = ["com.daichien.mobile", "com.vplay.dc3q"]


def is_open(actions, package_aliases: list = None) -> bool:
    """
    Kiem tra xem cua so hien tai dang active tren man hinh co phai la game DC3Q hay khong.
    Tranh nham lan khi game chi chay ngam trong RAM nhung man hinh van dang o Launcher.
    """
    aliases = package_aliases or DEFAULT_ALIASES
    current_pkg = actions.app.get_current_focus_package()
    return current_pkg in aliases


def run(actions, package_name: str = DEFAULT_PACKAGE, package_aliases: list = None, timeout: int = 15) -> bool:
    """
    Thuc thi toan bo quy trinh kiem tra va mo game DC3Q.
    :param actions: Instance GameActions
    :param package_name: Ten package chinh de khoi chay
    :param package_aliases: Danh sach cac package alias hop le
    :param timeout: Thoi gian cho toi da (giay)
    :return: True neu game da san sang tren man hinh
    """
    aliases = package_aliases or DEFAULT_ALIASES

    # 1. Kiem tra xem game da mo san tren man hinh hay chua
    if is_open(actions, aliases):
        LOGGER.info("[DC3Q/App/MoGame] >>> Phat hien game DC3Q DA MO SAN tren man hinh!")
        actions.auto_dismiss_popups()
        return True

    # 2. Neu chua mo -> Tien hanh mo game len
    LOGGER.info(f"[DC3Q/App/MoGame] >>> Game DC3Q CHUA MO. Dang tien hanh khoi dong: {package_name}...")
    actions.open_game(package_name)

    # 3. Cho doi game mo len va kiem tra trang thai foreground
    start_time = time.time()
    while time.time() - start_time < timeout:
        time.sleep(1.0)
        if is_open(actions, aliases):
            LOGGER.info("[DC3Q/App/MoGame] >>> Game DC3Q da duoc mo thanh cong len man hinh!")
            time.sleep(4.0)
            actions.auto_dismiss_popups()
            return True

    # 4. Fallback: Thu khoi dong bang package alias thu hai neu chua len
    for alias in aliases:
        if alias != package_name:
            LOGGER.info(f"[DC3Q/App/MoGame] Thu khoi dong voi package alias: {alias}...")
            actions.open_game(alias)
            time.sleep(5.0)
            if is_open(actions, aliases):
                LOGGER.info(f"[DC3Q/App/MoGame] >>> Mo thanh cong voi alias {alias}!")
                time.sleep(3.0)
                actions.auto_dismiss_popups()
                return True

    LOGGER.warning("[DC3Q/App/MoGame] Het thoi gian cho mo game, tiep tuc kiem tra.")
    return is_open(actions, aliases)
