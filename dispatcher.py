"""
=============================================================================
TRAM DIEU PHOI LON (GRAND DISPATCHER)
Ngang cap voi models/, games/, actions/.
Dieu phoi toan bo cac game va thiet bi.

Cach su dung tu terminal / cmd / powershell:
    python dispatcher.py                        # Menu tuong tac (ho tro chon nhieu: 1,2 hoac 1 3 hoac 1-3)
    python dispatcher.py --game dc3q            # Chay truc tiep 1 game
    python dispatcher.py --game dc3q,nta        # Chay nhieu game (cach nhau boi dau phay)
    python dispatcher.py --game all             # Chay tat ca cac game
    python dispatcher.py --device emulator-5554 # Chi dinh thiet bi
=============================================================================
"""

import os
import sys
import time
import argparse
import re

# Dam bao root directory nam trong sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from models import ADBManager
from games.dc3q.dispatcher import DC3QDispatcher
from games.quannhica.dispatcher import QuanNhiCaDispatcher
from games.nta.dispatcher import NTADispatcher

GAME_DISPATCHERS = {
    "dc3q": (DC3QDispatcher, "Dai Chien Tam Quoc"),
    "quannhica": (QuanNhiCaDispatcher, "Quan Nhi Ca"),
    "nta": (NTADispatcher, "NTA Game")
}

def parse_game_selection(raw_input: str) -> list[str]:
    """
    Phan tich lua chon cua nguoi dung:
    - Ho tro chon 1 hoac nhieu: '1,2', '1 3', '1, 3', '1-3'
    - Ho tro chon theo ma: 'dc3q,nta'
    - Ho tro 'all' hoac so thu tu cua 'all'
    """
    if not raw_input or raw_input.strip() == "0":
        return []

    game_keys = list(GAME_DISPATCHERS.keys())
    all_index = str(len(game_keys) + 1)

    raw_input = raw_input.strip().lower()
    if raw_input in ["all", all_index]:
        return list(game_keys)

    # Tach cac token theo dau phay, cham phay, hoac khoang trang
    tokens = [t.strip() for t in re.split(r'[,;\s]+', raw_input) if t.strip()]
    selected_keys = []

    for token in tokens:
        # Xu ly dai so: vd '1-3'
        if "-" in token:
            parts = token.split("-")
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                start, end = int(parts[0]), int(parts[1])
                for idx in range(start, end + 1):
                    if 1 <= idx <= len(game_keys):
                        k = game_keys[idx - 1]
                        if k not in selected_keys:
                            selected_keys.append(k)
                continue

        # Xu ly so thu tu: vd '1', '2'
        if token.isdigit():
            idx = int(token)
            if idx == int(all_index):
                return list(game_keys)
            if 1 <= idx <= len(game_keys):
                k = game_keys[idx - 1]
                if k not in selected_keys:
                    selected_keys.append(k)
            continue

        # Xu ly theo key ten game: vd 'dc3q', 'nta'
        if token in GAME_DISPATCHERS and token not in selected_keys:
            selected_keys.append(token)

    return selected_keys

def show_interactive_menu(devices) -> list[str]:
    game_keys = list(GAME_DISPATCHERS.keys())
    all_index = len(game_keys) + 1

    print("\n" + "=" * 55)
    print("      TRAM DIEU PHOI LON - AUTOBOT MULTIDEVICE")
    print("=" * 55)
    print(f"Thiet bi dang ket noi: {len(devices)} device(s)")
    for i, d in enumerate(devices):
        print(f"  [{i + 1}] Serial: {d.serial}")
    print("-" * 55)
    print("Chon game can dieu phoi:")
    for i, key in enumerate(game_keys, start=1):
        _, name = GAME_DISPATCHERS[key]
        print(f"  [{i}] {name} ({key})")
    print(f"  [{all_index}] Chay tat ca (all)")
    print("  [0] Thoat")
    print("=" * 55)
    print("Huong dan chon nhieu:")
    print("  * Chon le (vi du 1 va 2):        Nhap: 1,2  hoac  1 2")
    print("  * Chon tu den (vi du tu 1 den 3): Nhap: 1-3")
    print("-" * 55)
    choice = input(f"Nhap lua chon cua ban (1-{all_index}, vd: 1,2 hoac 0 de thoat): ").strip()
    return parse_game_selection(choice)

def dispatch(selected_games: list[str], device):
    if not selected_games:
        return

    print(f"\n>>> [TRAM DIEU PHOI LON] Bat dau chuoi chay {len(selected_games)} game tren {device.serial}: {', '.join(selected_games)}")
    for k in selected_games:
        disp_class, name = GAME_DISPATCHERS.get(k, (None, None))
        if not disp_class:
            print(f"[LOI] Game '{k}' khong ton tai trong he thong.")
            continue
        print(f"\n--- Dang kich hoat tram dieu phoi con: {name} ({k}) ---")
        disp = disp_class(device=device)
        disp.run()
    print(f"\n>>> [TRAM DIEU PHOI LON] Hoan tat toan bo cac game duoc chon tren {device.serial}!")

def main():
    parser = argparse.ArgumentParser(description="Tram Dieu Phoi Lon - AutoBot MultiDevice")
    parser.add_argument("--game", type=str, default=None,
                        help="Chon game can dieu phoi: dc3q, quannhica, nta, all hoac nhieu game cach nhau boi dau phay (vd: dc3q,nta)")
    parser.add_argument("--device", type=str, default=None,
                        help="Serial thiet bi cu the (de trong de tu dong chon)")
    args = parser.parse_args()

    # 1. Kiem tra ADB va Thiet bi
    adb = ADBManager()
    devices = adb.get_devices()

    if not devices:
        print("[CANH BAO] Khong tim thay thiet bi Android nao dang ket noi qua ADB!")
        print("          Vui long bat gia lap hoac ket noi dien thoai.")
        return

    selected_device = devices[0]
    if args.device:
        for d in devices:
            if d.serial == args.device:
                selected_device = d
                break

    # 2. Xac dinh danh sach game can chay
    if args.game:
        selected_games = parse_game_selection(args.game)
    else:
        selected_games = show_interactive_menu(devices)

    if not selected_games:
        print("Da thoat chuong trinh hoac khong co game hop le duoc chon.")
        return

    # 3. Thuc thi dieu phoi (Ho tro chay da luong song song tren tat ca thiet bi)
    if args.device or len(devices) == 1:
        dispatch(selected_games, selected_device)
    else:
        print(f"\n>>> [TRAM DIEU PHOI LON] Phat hien {len(devices)} thiet bi ket noi ({', '.join(d.serial for d in devices)}).")
        print(f">>> Kich hoat {len(devices)} luong chay song song...")
        import threading
        threads = []
        for dev in devices:
            t = threading.Thread(target=dispatch, args=(selected_games, dev), name=f"Worker-{dev.serial}")
            threads.append(t)
            t.start()
            time.sleep(2.0)
        for t in threads:
            t.join()

if __name__ == "__main__":
    main()
