"""
=============================================================================
TRAM DIEU PHOI LON (GRAND DISPATCHER)
Ngang cap voi models/, games/, actions/.
Dieu phoi toan bo cac game va thiet bi.

Cach su dung tu terminal / cmd / powershell:
    python dispatcher.py                        # Menu tuong tac chon game
    python dispatcher.py --game dc3q            # Chay truc tiep Dai Chien Tam Quoc
    python dispatcher.py --game quannhica       # Chay truc tiep Quan Nhi Ca
    python dispatcher.py --game nta             # Chay truc tiep NTA Game
    python dispatcher.py --game all             # Chay lan luot tat ca cac game
    python dispatcher.py --game dc3q --device emulator-5554
=============================================================================
"""

import os
import sys
import time
import argparse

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

def show_interactive_menu(devices):
    print("\n" + "=" * 55)
    print("      TRAM DIEU PHOI LON - AUTOBOT MULTIDEVICE")
    print("=" * 55)
    print(f"Thiet bi dang ket noi: {len(devices)} device(s)")
    for i, d in enumerate(devices):
        print(f"  [{i + 1}] Serial: {d.serial}")
    print("-" * 55)
    print("Chon game can dieu phoi:")
    print("  [1] Dai Chien Tam Quoc (dc3q)")
    print("  [2] Quan Nhi Ca (quannhica)")
    print("  [3] NTA Game (nta)")
    print("  [4] Chay tat ca (all)")
    print("  [0] Thoat")
    print("=" * 55)

    choice = input("Nhap lua chon cua ban (1-4, hoac 0 de thoat): ").strip()
    mapping = {"1": "dc3q", "2": "quannhica", "3": "nta", "4": "all"}
    return mapping.get(choice, None)

def dispatch(game_key: str, device):
    if game_key == "all":
        print(f"\n>>> [TRAM DIEU PHOI LON] Bat dau chay chuoi tat ca cac game...")
        for k, (disp_class, name) in GAME_DISPATCHERS.items():
            print(f"\n--- Dang kich hoat tram dieu phoi con: {name} ---")
            disp = disp_class(device=device)
            disp.run()
        print(f"\n>>> [TRAM DIEU PHOI LON] Hoan tat toan bo cac game!")
    else:
        disp_class, name = GAME_DISPATCHERS.get(game_key, (None, None))
        if not disp_class:
            print(f"[LOI] Game '{game_key}' khong ton tai trong he thong.")
            return
        print(f"\n>>> [TRAM DIEU PHOI LON] Dang kich hoat tram dieu phoi con: {name} ---")
        disp = disp_class(device=device)
        disp.run()

def main():
    parser = argparse.ArgumentParser(description="Tram Dieu Phoi Lon - AutoBot MultiDevice")
    parser.add_argument("--game", type=str, default=None, choices=["dc3q", "quannhica", "nta", "all"],
                        help="Chon game can dieu phoi: dc3q, quannhica, nta, all")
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

    # 2. Xac dinh game can chay (tu tham so CLI hoac tu menu tuong tac)
    game_choice = args.game
    if not game_choice:
        game_choice = show_interactive_menu(devices)
        if not game_choice:
            print("Da thoat chuong trinh.")
            return

    # 3. Thuc thi dieu phoi (Ho tro chay da luong song song tren tat ca thiet bi)
    if args.device or len(devices) == 1:
        dispatch(game_choice, selected_device)
    else:
        print(f"\n>>> [TRAM DIEU PHOI LON] Phat hien {len(devices)} thiet bi ket noi ({', '.join(d.serial for d in devices)}).")
        print(f">>> Kich hoat {len(devices)} luong chay song song...")
        import threading
        threads = []
        for dev in devices:
            t = threading.Thread(target=dispatch, args=(game_choice, dev), name=f"Worker-{dev.serial}")
            threads.append(t)
            t.start()
            time.sleep(2.0)
        for t in threads:
            t.join()

if __name__ == "__main__":
    main()
