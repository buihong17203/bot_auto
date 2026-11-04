"""
Kiem tra toan dien kien truc 3 tang: models/ -> actions/ -> games/
"""

import os
import sys

# Dam bao thu muc goc cua project luon nam trong sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from models import ADBManager, YOLODetector
from actions import GameActions
from games import get_supported_games, get_game_instance, DC3QGame, QuanNhiCaGame, NTAGame

def run_architecture_check():
    print("=" * 65)
    print("KIEM TRA TOAN DIEN KIEN TRUC 3 TANG (MODELS -> ACTIONS -> GAMES)")
    print("=" * 65)

    # 1. Kiem tra TANG 1: Models
    adb = ADBManager()
    devices = adb.get_devices()
    print(f"[OK] Tang 1 (Models Engine): Phat hien {len(devices)} thiet bi ket noi.")
    device = devices[0] if devices else None

    # Gia lap device mock neu chua bat may ao
    if not device:
        class MockDevice:
            serial = "mock_device_5554"
            def screencap(self): return b""
            def input_tap(self, x, y): pass
            def input_swipe(self, x1, y1, x2, y2, d): pass
            def input_keyevent(self, code): pass
            def shell(self, cmd): return ""
        device = MockDevice()
        print("     [i] Su dung MockDevice de kiem tra logic khoi tao.")

    # 2. Kiem tra TANG 2: Actions dung chung
    detector = YOLODetector()
    actions = GameActions(device=device, detector=detector, adb_manager=adb)
    
    # Kiem tra tat ca cac ham actions co ton tai va goi duoc khong
    assert hasattr(actions, "human_tap"), "Thieu human_tap"
    assert hasattr(actions, "human_swipe"), "Thieu human_swipe"
    assert hasattr(actions, "click_if_found"), "Thieu click_if_found"
    assert hasattr(actions, "wait_and_click"), "Thieu wait_and_click"
    assert hasattr(actions, "auto_dismiss_popups"), "Thieu auto_dismiss_popups"
    assert hasattr(actions, "open_game"), "Thieu open_game"
    print(f"[OK] Tang 2 (Shared Actions): Bo thao tac dung chung GameActions da san sang 100%.")

    # 3. Kiem tra TANG 3: Games (DC3Q, Quan Nhi Ca, NTA)
    supported = get_supported_games()
    print(f"\n[OK] Tang 3 (Games Registry): Danh sach game ho tro: {supported}")
    assert "dc3q" in supported and "quannhica" in supported and "nta" in supported

    for game_key in supported:
        bot = get_game_instance(game_key, device=device)
        print(f"     -> Khoi tao thanh cong game: {bot.game_name} (Package: {bot.package_name})")
        assert hasattr(bot, "actions"), f"Game {game_key} thieu actions"
        assert hasattr(bot, "run_daily_tasks"), f"Game {game_key} thieu run_daily_tasks"

    print("\n" + "=" * 65)
    print("HOAN TAT: KIEN TRUC 3 TANG DAT CHUAN TOAN DIEN!")
    print("=" * 65)

if __name__ == "__main__":
    run_architecture_check()
