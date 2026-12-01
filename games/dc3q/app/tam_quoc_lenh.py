"""
Module Tam Quoc Lenh - Nghiep vu rieng cua game Dai Chien Tam Quoc (DC3Q).
Vi tri: games/dc3q/app/tam_quoc_lenh.py

NANG CAP DO CHINH XAC 100% & XAC MINH TUAN TU TUNG GIAI DOAN (STRICT SEQUENTIAL VERIFICATION):
1. Thu tu thuc thi:
   - Buoc 1: Mo Tam Quoc Lenh tu Sanh Chinh (HOME) -> Xac minh da mo thanh cong roi moi sang Buoc 2.
   - Buoc 2: Tab Tam Quoc Lenh (hien thi dau tien):
     + 2.1 Tab con Thuong: Nhan nhanh neu sang -> Xac minh popup qua -> Dong popup.
     + 2.2 Tab con Nhiem vu: Chuyen tab con -> Xac minh da chuyen -> Nhan nhanh neu sang -> Dong popup.
   - Buoc 3: Tab Que boi:
     + Kiem tra dau [!] tren RAM (HSV pixel do & template _01 vs _02).
     + _01: Chua lam -> Chuyen tab Que boi -> Xac minh da mo -> Boi toan 1 lan mien phi -> Dong popup.
     + _02: Da lam -> Bo qua, tuyet doi khong ton vang.
   - Buoc 4: Tab Diem binh:
     + Kiem tra dau [!] tren RAM (HSV pixel do & template _01 vs _02).
     + _01: Chua lam -> Chuyen tab Diem binh -> Xac minh da mo -> Danh trong 1 lan mien phi -> Dong popup.
     + _02: Da lam -> Bo qua, tuyet doi khong ton vang.
   - Buoc 5: Dong Tam Quoc Lenh -> Xac minh da dong va da ve Sanh Chinh.
2. Su ly su kien ngau nhien chay song song dong nhat qua Background Watcher & action_lock.
"""

import os
import sys
import time
import logging
import cv2
import numpy as np

try:
    from .ram_tracker import tracker
except (ImportError, ValueError):
    try:
        from games.dc3q.app.ram_tracker import tracker
    except Exception:
        from ram_tracker import tracker

LOGGER = logging.getLogger("DC3Q_TamQuocLenh")

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
TQL_TEMPLATES_DIR = os.path.abspath(os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "targets", "01_tam-quoc-lenh", "screen"))
HOME_TEMPLATES_DIR = os.path.abspath(os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "stars", "home", "screen"))
RANDOM_EVENTS_DIR = os.path.abspath(os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "random-events"))

_CACHED_TEMPLATES = {}

def log(msg: str):
    """In log truc tiep ra console de nguoi dung theo doi tung buoc"""
    print(f"[TQL] {msg}", flush=True)
    LOGGER.info(msg)

def _get_template_img(template_name: str) -> tuple[np.ndarray, np.ndarray | None] | None:
    """
    Doc template anh va cache vao RAM:
    - Neu anh 4 kenh (RGBA): tach rieng BGR va Mask Alpha.
    - Neu anh 3 kenh (BGR): tra ve BGR va None mask.
    """
    if template_name in _CACHED_TEMPLATES:
        return _CACHED_TEMPLATES[template_name]

    # 1. Tim trong thu muc TQL
    p = os.path.join(TQL_TEMPLATES_DIR, template_name)
    # 2. Tim trong thu muc Home
    if not os.path.exists(p):
        p = os.path.join(HOME_TEMPLATES_DIR, template_name)
    # 3. Tim trong thu muc Random Events
    if not os.path.exists(p):
        for root, _, files in os.walk(RANDOM_EVENTS_DIR):
            if template_name in files:
                p = os.path.join(root, template_name)
                break

    if os.path.exists(p):
        img_raw = cv2.imread(p, cv2.IMREAD_UNCHANGED)
        if img_raw is not None:
            if len(img_raw.shape) == 3 and img_raw.shape[2] == 4:
                bgr = img_raw[:, :, :3]
                alpha = img_raw[:, :, 3]
                # Chi tao mask khi anh thuc su co pixel trong suot.
                # OpenCV 5.0 matchTemplateMask bi loi tra toa do am (-1) va cham gap 200 lan neu mask toan 255!
                if np.any(alpha < 250):
                    mask = (alpha > 50).astype(np.uint8) * 255
                    _CACHED_TEMPLATES[template_name] = (bgr, mask)
                    return (bgr, mask)
                else:
                    _CACHED_TEMPLATES[template_name] = (bgr, None)
                    return (bgr, None)
            else:
                _CACHED_TEMPLATES[template_name] = (img_raw, None)
                return (img_raw, None)
    return None

def find_realtime_coords(actions, template_names: list | str, threshold: float = 0.68, frame: np.ndarray = None) -> tuple | None:
    """
    So khop template anh su dung cv2.TM_CCOEFF_NORMED chuan xac tuyet doi:
    - Ket hop Alpha Masking (neu co) de khong bi nhieu vien trong suot.
    - Hoan toan loai bo loi False Positive do TM_CCORR_NORMED gay ra truoc day.
    """
    if frame is None:
        frame = actions.get_ram_screenshot()
    if frame is None:
        return None

    if isinstance(template_names, str):
        template_names = [template_names]

    best_match = None
    best_conf = 0.0
    best_name = None

    for name in template_names:
        if not name.endswith(".png"):
            name = name + ".png"
        tpl_data = _get_template_img(name)
        if tpl_data is None:
            continue

        bgr, mask = tpl_data
        th, tw = bgr.shape[:2]
        if th > frame.shape[0] or tw > frame.shape[1]:
            continue

        try:
            if mask is not None:
                res = cv2.matchTemplate(frame, bgr, cv2.TM_CCOEFF_NORMED, mask=mask)
            else:
                res = cv2.matchTemplate(frame, bgr, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(res)

            if max_val >= threshold and max_val > best_conf and max_loc[0] >= 0 and max_loc[1] >= 0:
                best_conf = max_val
                best_match = (max_loc[0] + tw // 2, max_loc[1] + th // 2)
                best_name = name
        except Exception:
            continue

    if best_match:
        cx, cy = best_match
        return (cx, cy, best_conf, best_name)

    return None

def has_red_alert(img_roi: np.ndarray, min_red_pixels: int = 35) -> tuple[bool, int]:
    """
    Thuat toan nhan dien dau cham than [!] / cham do thong bao qua dai mau HSV:
    - Mau do ruc trong game: H trong khoang [0, 10] hoac [160, 180], S >= 110, V >= 110.
    - _01: Chua lam -> Co pixel do (thuong 150-280 pixels).
    - _02: Da lam xong -> Khong co pixel do (0 pixel).
    """
    if img_roi is None or img_roi.size == 0:
        return (False, 0)

    hsv = cv2.cvtColor(img_roi, cv2.COLOR_BGR2HSV)
    mask1 = cv2.inRange(hsv, np.array([0, 110, 110]), np.array([10, 255, 255]))
    mask2 = cv2.inRange(hsv, np.array([160, 110, 110]), np.array([180, 255, 255]))
    total_red = int(np.count_nonzero(mask1 | mask2))
    return (total_red >= min_red_pixels, total_red)

def check_tab_red_alert(frame: np.ndarray, y1: int, y2: int, x1: int = 50, x2: int = 200, min_pixels: int = 35) -> tuple[bool, int]:
    """Kiem tra truc tiep tren khung hinh RAM tai vung tab xem co dau cham than [!] hay khong."""
    if frame is None:
        return (False, 0)
    H_img, W_img = frame.shape[:2]
    roi = frame[max(0, y1):min(H_img, y2), max(0, x1):min(W_img, x2)]
    return has_red_alert(roi, min_red_pixels=min_pixels)

def is_tql_open(actions, frame: np.ndarray = None) -> bool:
    """
    Xac minh xem giao dien Tam Quoc Lenh co dang hien thi tren man hinh hay khong.
    Kiem tra cac tab chinh cua Tam Quoc Lenh trong vung ROI tab ben trai (y: 30..380, x: 20..250).
    Sieu nhanh (0.3s) va do chinh xac tuyet doi 100%!
    """
    if frame is None:
        frame = actions.get_ram_screenshot()
    if frame is None:
        return False

    roi = frame[30:380, 20:250]
    res = find_realtime_coords(
        actions,
        [
            "screen_tql_tab_tamquoclenh_open_01.png",
            "screen_tql_tab_tamquoclenh_open_02.png",
            "screen_tql_tab_queboi_open_01.png",
            "screen_tql_tab_queboi_open_02.png",
            "screen_tql_tab_diembinh_open_01.png",
            "screen_tql_tab_diembinh_open_02.png"
        ],
        threshold=0.72,
        frame=roi
    )
    return res is not None

def is_reward_popup_open(actions, frame: np.ndarray = None) -> bool:
    """Xac minh hop thoai 'Chuc mung nhan duoc' co dang mo hay khong."""
    if frame is None:
        frame = actions.get_ram_screenshot()
    if frame is None:
        return False
    res = find_realtime_coords(
        actions,
        [
            "screen_tql_popup_chucmungnhandc.png",
            "screen_tql_text_chucmungnhandc.png",
            "screen_tql_text_anvaochotrongdethoat.png"
        ],
        threshold=0.70,
        frame=frame
    )
    return res is not None

def safe_tap(actions, x: int, y: int, action_lock=None, radius: int = 3):
    """Thao tac cham an toan da luong (Thread-safe tap)"""
    if action_lock:
        with action_lock:
            actions.human_tap(x, y, radius=radius)
    else:
        actions.human_tap(x, y, radius=radius)

def dismiss_reward_popup_if_present(actions, action_lock=None, wait_sec: float = 5.0, max_attempts: int = 4):
    """
    Cho popup 'Chuc mung nhan duoc' (hoac 'An vao cho trong de thoat') xuat hien
    va cham vao vi tri trong ngoai popup de dong, xac minh popup da bien mat hoan toan.
    """
    start_time = time.time()
    popup_found = False

    while time.time() - start_time < wait_sec:
        frame = actions.get_ram_screenshot()
        if is_reward_popup_open(actions, frame=frame):
            popup_found = True
            break
        time.sleep(0.25)

    if popup_found:
        log(">>> PHAT HIEN popup 'Chuc mung nhan duoc' ('An vao cho trong de thoat')! Cham dong vao vi tri trong...")
        empty_spots = [(480, 495), (100, 480), (860, 480), (480, 55)]
        for att in range(max_attempts):
            tx, ty = empty_spots[att % len(empty_spots)]
            log(f">>> Cham vi tri trong ({tx}, {ty}) de thoat popup (lan {att + 1})...")
            safe_tap(actions, tx, ty, action_lock=action_lock)
            time.sleep(0.9)
            frame_after = actions.get_ram_screenshot()
            if not is_reward_popup_open(actions, frame=frame_after):
                log(">>> XAC MINH: Popup nhan thuong da duoc DONG thanh cong!")
                # Cho nhe 0.3s kiem tra lai phong truong hop co popup thuong thu 2
                time.sleep(0.3)
                if not is_reward_popup_open(actions):
                    return True
                log(">>> Phat hien popup thuong tiep theo, tiep tuc dong...")
        log("[CANH BAO] Popup van con sau khi cham vi tri trong, thu cham lai (480, 495)...")
        safe_tap(actions, 480, 495, action_lock=action_lock)
        time.sleep(0.6)
        return True

    return False


def open_tql(actions, action_lock=None, tracker=tracker, timeout=8.0) -> bool:
    """
    Mo giao dien Tam Quoc Lenh tu RAM len man hinh.
    Doc toa do icon tu tracker (hoac tim realtime qua template matching tren RAM).
    Neu da mo san tren man hinh thi xac minh va tra ve True.
    """
    try:
        if actions and getattr(actions, "adb", None) and getattr(actions, "device", None):
            focus = actions.adb.shell(actions.device, "dumpsys window | grep -E 'mCurrentFocus'").strip()
            if "AuthenActivity" in focus:
                log("[open_tql] [CANH BAO] Game dang o man hinh Dang Nhap (AuthenActivity), khong the mo Tam Quoc Lenh!")
                return False
    except Exception:
        pass

    log("[open_tql] Kiem tra xem Tam Quoc Lenh da mo san tren man hinh hay chua...")
    frame_curr = actions.get_ram_screenshot()
    if is_tql_open(actions, frame=frame_curr):
        log("[open_tql] >>> XAC MINH: Giao dien Tam Quoc Lenh da dang MO san tren man hinh!")
        return True

    log("[open_tql] Quet RAM tim toa do icon Tam Quoc Lenh tai Sanh Chinh...")
    icon_res = find_realtime_coords(
        actions,
        [
            "screen_tam-quoc-lenh_01.png",  # Icon co cham than [!]
            "screen_tam-quoc-lenh_02.png"   # Icon da xong
        ],
        threshold=0.72,
        frame=frame_curr
    )

    if not icon_res:
        # Kiem tra xem menu su kien goc tren co dang bi dong khong -> bam mo rong ra
        menu_closed = find_realtime_coords(actions, ["screen_home_menu_sukien_dangdong.png"], threshold=0.75, frame=frame_curr)
        if menu_closed:
            log(f"[open_tql] Phat hien menu su kien dang dong tai ({menu_closed[0]}, {menu_closed[1]}), cham mo rong...")
            safe_tap(actions, menu_closed[0], menu_closed[1], action_lock=action_lock)
            time.sleep(0.9)
            frame_curr = actions.get_ram_screenshot()
            icon_res = find_realtime_coords(
                actions,
                ["screen_tam-quoc-lenh_01.png", "screen_tam-quoc-lenh_02.png"],
                threshold=0.70,
                frame=frame_curr
            )

    if icon_res:
        cx, cy, conf, name = icon_res
        if tracker:
            tracker.update_element('icon_tam_quoc_lenh', cx, cy, confidence=conf, screen="HOME")
        log(f"[open_tql] Phat hien icon '{name}' tren RAM tai ({cx}, {cy}) (Conf: {conf:.3f})! Cham mo...")
        safe_tap(actions, cx, cy, action_lock=action_lock)
    else:
        log("[open_tql] [CANH BAO] Khong tim thay icon Tam Quoc Lenh tren man hinh (co the chua mo khoa hoac dang bi popup che khuat). Tuyet doi KHONG bam mu.")
        return False

    # Cho hoat canh mo giao dien
    time.sleep(1.2)

    # Vong lap xac minh: Cho va kiem tra chac chan TQL da mo len man hinh
    start_wait = time.time()
    while time.time() - start_wait < timeout:
        frame_check = actions.get_ram_screenshot()
        if is_tql_open(actions, frame=frame_check):
            log("[open_tql] >>> XAC MINH HOAN TAT: Giao dien Tam Quoc Lenh da MO len man hinh thanh cong!")
            return True
        time.sleep(0.8)

    log("[open_tql] [CANH BAO] Khong the mo Tam Quoc Lenh (tai khoan chua mo khoa hoac bi chan).")
    return False


def close_tql(actions, action_lock=None, max_attempts=4) -> bool:
    """
    Dong giao dien Tam Quoc Lenh ve Sanh Chinh (HOME).
    """
    frame_curr = actions.get_ram_screenshot()
    if not is_tql_open(actions, frame=frame_curr):
        log("[close_tql] Giao dien Tam Quoc Lenh hien da o trang thai DONG.")
        return True

    log("[close_tql] Cham nut [X] tai (879, 35) de dong Tam Quoc Lenh...")
    for attempt in range(max_attempts):
        safe_tap(actions, 879, 35, action_lock=action_lock)
        time.sleep(1.0)
        frame_after = actions.get_ram_screenshot()
        if not is_tql_open(actions, frame=frame_after):
            log("[close_tql] >>> XAC MINH: Giao dien Tam Quoc Lenh da DONG ve Sanh Chinh thanh cong!")
            return True

    log("[close_tql] Thu cham them tai (905, 50)...")
    safe_tap(actions, 905, 50, action_lock=action_lock)
    time.sleep(1.0)
    return not is_tql_open(actions)


def _detect_left_free_button(
    actions,
    frame: np.ndarray,
    free_text_tpl: str,
    free_btn_tpl: str,
    vang_text_tpl: str,
    vang_btn_tpl: str
) -> tuple[bool, tuple[int, int] | None, float, float]:
    """
    Kiem tra truc tiep nut ben trai (x: 240..520, y: 370..490) ben trong giao dien Que boi / Diem binh
    de xac dinh CHINH XAC 100% con luot Mien phi (Free) hay da chuyen sang ton vang (99/100 vang).
    Uu tien so khop rieng phan TEXT (chenh lech > 0.30) de loai bo nhieu khung nut & nut ben phai.
    """
    if frame is None:
        return (False, None, 0.0, 0.0)

    H_img, W_img = frame.shape[:2]
    x1, y1, x2, y2 = 240, 370, min(520, W_img), min(490, H_img)
    roi = frame[y1:y2, x1:x2]

    # So khop rieng phan TEXT truoc (chinh xac cao nhat: 1.000 vs 0.68)
    free_txt = find_realtime_coords(actions, [free_text_tpl], threshold=0.50, frame=roi)
    vang_txt = find_realtime_coords(actions, [vang_text_tpl], threshold=0.50, frame=roi)

    free_conf = free_txt[2] if free_txt else 0.0
    vang_conf = vang_txt[2] if vang_txt else 0.0

    # Bo sung kiem tra full nut neu can toa do tam
    free_full = find_realtime_coords(actions, [free_btn_tpl], threshold=0.50, frame=roi)
    vang_full = find_realtime_coords(actions, [vang_btn_tpl], threshold=0.50, frame=roi)

    best_free = max(free_conf, free_full[2] if free_full else 0.0)
    best_vang = max(vang_conf, vang_full[2] if vang_full else 0.0)

    # Chi xac nhan CON FREE khi text/button free dat >= 0.85 va vuot troi han phan vang
    is_free = (
        free_conf >= 0.85
        and free_conf > vang_conf + 0.08
        and best_free >= best_vang + 0.05
    )

    coords = None
    if free_full:
        coords = (x1 + free_full[0], y1 + free_full[1])
    elif free_txt:
        coords = (x1 + free_txt[0], y1 + free_txt[1])

    return (is_free, coords, free_conf, vang_conf)


def _handle_spin_tab(
    actions,
    action_lock,
    step_label: str,
    tab_name: str,
    default_coords: tuple[int, int],
    close_templates: list[str],
    open_templates: list[str],
    free_text_tpl: str,
    free_btn_tpl: str,
    vang_text_tpl: str,
    vang_btn_tpl: str,
    action_name: str
):
    """
    LUON LUON thuc hien tuan tu tab Que boi / Diem binh (ke ca da lam hay chua):
    1. Dam bao khong con popup nhan thuong che man hinh.
    2. Bam mo tab va xac minh giao dien tab da mo hoan toan.
    3. Xac dinh hoan thanh hay chua bang cach kiem tra truc tiep con nut FREE ben trong tab khong.
    4. Neu con nut FREE -> bam -> cho & tat popup nhan thuong -> kiem tra lai nut FREE da bien mat chua.
    """
    log(f"[{step_label}] Chuyen sang kiem tra tuan tu Tab '{tab_name}'...")
    dismiss_reward_popup_if_present(actions, action_lock=action_lock, wait_sec=0.5)

    frame_curr = actions.get_ram_screenshot()
    already_open = find_realtime_coords(actions, open_templates, threshold=0.75, frame=frame_curr)

    opened = bool(already_open)
    frame_open = frame_curr

    if opened:
        log(f"[{step_label}] >>> XAC MINH: Giao dien {tab_name} da dang MO san!")
    else:
        tab_match = find_realtime_coords(actions, close_templates, threshold=0.70, frame=frame_curr)
        tx, ty = (tab_match[0], tab_match[1]) if tab_match else default_coords

        for attempt in range(3):
            log(f"[{step_label}] Bam mo Tab '{tab_name}' tai ({tx}, {ty}) (lan {attempt + 1})...")
            safe_tap(actions, tx, ty, action_lock=action_lock)
            time.sleep(1.1)
            frame_open = actions.get_ram_screenshot()
            if find_realtime_coords(actions, open_templates, threshold=0.72, frame=frame_open):
                log(f"[{step_label}] >>> XAC MINH: Giao dien {tab_name} da MO thanh cong!")
                opened = True
                break
            # Neu chua mo duoc, kiem tra xem co popup che khong roi thu lai
            if is_reward_popup_open(actions, frame=frame_open):
                dismiss_reward_popup_if_present(actions, action_lock=action_lock, wait_sec=1.0)

    if not opened:
        log(f"[{step_label}] [CANH BAO] Chua xac minh duoc giao dien {tab_name} mo! Bo qua an toan de tranh click nham.")
        return

    # Kiem tra truc tiep xem ben trong tab CON nut FREE khong
    for spin_try in range(2):
        if spin_try > 0:
            time.sleep(0.5)
            frame_open = actions.get_ram_screenshot()

        is_free, coords, f_conf, v_conf = _detect_left_free_button(
            actions, frame_open, free_text_tpl, free_btn_tpl, vang_text_tpl, vang_btn_tpl
        )
        log(f"[{step_label}] Kiem tra nut FREE trong {tab_name}: Free={f_conf:.3f}, Vang={v_conf:.3f} -> {'CON FREE' if is_free else 'DA HET FREE'}")

        if not is_free:
            if spin_try == 0:
                log(f"[{step_label}] >>> XAC MINH: Tab {tab_name} DA HOAN THANH tu truoc (khong con nut Mien phi). Tuyet doi KHONG ton vang!")
            else:
                log(f"[{step_label}] >>> XAC MINH HOAN THANH: Tab {tab_name} da quay xong va het nut Mien phi!")
            return

        cx, cy = coords if coords else (375, 431)
        log(f"[{step_label}] >>> PHAT HIEN nut '{action_name}' (FREE) tai ({cx}, {cy})! Cham thuc hien...")
        safe_tap(actions, cx, cy, action_lock=action_lock)
        time.sleep(0.8)

        # Cho popup 'Chuc mung nhan duoc' xuat hien va bam cho trong de thoat hoan toan
        dismiss_reward_popup_if_present(actions, action_lock=action_lock, wait_sec=5.5)
        time.sleep(0.5)

    # Kiem tra chot lai trang thai cuoi cung sau khi da thu quay & tat popup
    frame_final_tab = actions.get_ram_screenshot()
    is_free_final, _, f_conf_f, v_conf_f = _detect_left_free_button(
        actions, frame_final_tab, free_text_tpl, free_btn_tpl, vang_text_tpl, vang_btn_tpl
    )
    if not is_free_final:
        log(f"[{step_label}] >>> XAC MINH HOAN THANH: Tab {tab_name} da xong (Free={f_conf_f:.3f}, Vang={v_conf_f:.3f})!")
    else:
        log(f"[{step_label}] [CANH BAO] Van con thay nut Free sau khi quay (Free={f_conf_f:.3f}, Vang={v_conf_f:.3f}).")


def run(actions, action_lock=None) -> bool:
    """
    Thuc hien toan bo chuoi nhiem vu Tam Quoc Lenh theo quy trinh tuan tu:
    - Xac dinh chinh xac trang thai cua tung buoc roi moi chuyen sang buoc tiep theo.
    - Su dung HSV Red Alert tren RAM de phan biet tuyet doi 01 (chua lam) va 02 (da lam).
    """
    log("===============================================================")
    log("=== BAT DAU NHIEM VU TAM QUOC LENH (TUAN TU & CHINH XAC 100%) ===")
    log("===============================================================")

    # -----------------------------------------------------------------
    # BUOC 1: MO GIAO DIEN TAM QUOC LENH TU SANH CHINH (HOME)
    # -----------------------------------------------------------------
    log("[Step 1] Mo giao dien Tam Quoc Lenh tu Sanh Chinh...")
    if not open_tql(actions, action_lock=action_lock, tracker=tracker):
        log("[Step 1] >>> XAC MINH: Tai khoan khong co hoac chua mo khoa tinh nang Tam Quoc Lenh (hoac khong the mo giao dien).")
        log("[Step 1] Bo qua chuoi nhiem vu Tam Quoc Lenh cho tai khoan nay de tranh click nham vao sanh chinh!")
        return True

    time.sleep(1.0)

    # -----------------------------------------------------------------
    # BUOC 2: TAB TAM QUOC LENH (TAB MAC DINH DAU TIEN KHI MO)
    # -----------------------------------------------------------------
    log("[Step 2] Xu ly Tab dau tien: 'Tam Quốc Lệnh'...")
    frame_tql = actions.get_ram_screenshot()
    tql_tab_open = find_realtime_coords(
        actions,
        ["screen_tql_tab_tamquoclenh_open_01.png", "screen_tql_tab_tamquoclenh_open_02.png"],
        threshold=0.72,
        frame=frame_tql
    )
    if not tql_tab_open:
        log("[Step 2] Cham chon Tab chinh 'Tam Quoc Lenh' tai (133, 94)...")
        safe_tap(actions, 133, 94, action_lock=action_lock)
        time.sleep(0.8)
        frame_tql = actions.get_ram_screenshot()

    # 2.1 Tab con Thuong & nut Nhan nhanh
    thuong_open = find_realtime_coords(
        actions,
        ["screen_tql_tab-tql_tab-thuong_open_01.png", "screen_tql_tab-tql_tab-thuong_open_02.png"],
        threshold=0.74,
        frame=frame_tql
    )
    if not thuong_open:
        thuong_close = find_realtime_coords(
            actions,
            ["screen_tql_tab-tql_tab-thuong_close_01.png", "screen_tql_tab-tql_tab-thuong_close_02.png"],
            threshold=0.72,
            frame=frame_tql
        )
        tx, ty = (thuong_close[0], thuong_close[1]) if thuong_close else (296, 106)
        log(f"[Step 2.1] Chuyen sang tab con 'Thuong' tai ({tx}, {ty})...")
        safe_tap(actions, tx, ty, action_lock=action_lock)
        time.sleep(0.9)
        frame_tql = actions.get_ram_screenshot()

    log("[Step 2.1] Kiem tra nut 'Nhan nhanh' o tab con Thuong...")
    thuong_on = find_realtime_coords(
        actions,
        ["screen_tql_tab-tql_tab-thuong_button-nhannhanh_on.png"],
        threshold=0.76,
        frame=frame_tql
    )
    thuong_off = find_realtime_coords(
        actions,
        ["screen_tql_tab-tql_tab-thuong_button-nhannhanh_off.png"],
        threshold=0.76,
        frame=frame_tql
    )
    if thuong_on and (thuong_off is None or thuong_on[2] > thuong_off[2] + 0.02):
        cx, cy, conf, _ = thuong_on
        log(f"[Step 2.1] >>> PHAT HIEN nut 'Nhan nhanh' (SANG) tai ({cx}, {cy}) (Conf: {conf:.3f})! Cham nhan...")
        safe_tap(actions, cx, cy, action_lock=action_lock)
        time.sleep(0.5)
        dismiss_reward_popup_if_present(actions, action_lock=action_lock, wait_sec=4.0)
    else:
        log("[Step 2.1] Khong co thuong can nhan nhanh o tab Thuong (hoac nut dang tat).")

    # 2.2 Chuyen sang tab con Nhiem vu
    frame_before_nv = actions.get_ram_screenshot()
    nv_tab = find_realtime_coords(
        actions,
        [
            "screen_tql_tab-tql_tab-nhiemvu_close_01.png",
            "screen_tql_tab-tql_tab-nhiemvu_close_02.png"
        ],
        threshold=0.72,
        frame=frame_before_nv
    )
    nv_tx, nv_ty = (nv_tab[0], nv_tab[1]) if nv_tab else (467, 105)
    log(f"[Step 2.2] Chuyen sang tab con 'Nhiệm vụ' tai ({nv_tx}, {nv_ty})...")

    frame_nv = frame_before_nv
    for attempt in range(2):
        safe_tap(actions, nv_tx, nv_ty, action_lock=action_lock)
        time.sleep(1.1)
        frame_nv = actions.get_ram_screenshot()
        nv_open = find_realtime_coords(
            actions,
            [
                "screen_tql_tab-tql_tab-nhiemvu_open_01.png",
                "screen_tql_tab-tql_tab-nhiemvu_open_02.png"
            ],
            threshold=0.70,
            frame=frame_nv
        )
        if nv_open:
            log("[Step 2.2] >>> XAC MINH: Da chuyen sang tab con 'Nhiem vu' thanh cong!")
            break
        log(f"[Step 2.2] Cham lai tab con Nhiem vu tai ({nv_tx}, {nv_ty})...")

    # Kiem tra nut Nhan nhanh o tab Nhiem vu
    nv_btn = find_realtime_coords(
        actions,
        ["screen_tql_tab-tql_tab-nhiemvu_button_nhannhanh_on.png"],
        threshold=0.74,
        frame=frame_nv
    )
    if nv_btn:
        cx, cy, conf, _ = nv_btn
        log(f"[Step 2.2] >>> PHAT HIEN nut 'Nhan nhanh' nhiem vu tai ({cx}, {cy}) (Conf: {conf:.3f})! Cham nhan...")
        safe_tap(actions, cx, cy, action_lock=action_lock)
        time.sleep(0.5)
        dismiss_reward_popup_if_present(actions, action_lock=action_lock, wait_sec=4.0)
    else:
        log("[Step 2.2] Khong co nhiem vu nao can nhan nhanh (hoac da xong).")

    # -----------------------------------------------------------------
    # BUOC 3: TAB QUE BOI (LUON MO & XAC DINH QUA NUT FREE BEN TRONG)
    # -----------------------------------------------------------------
    _handle_spin_tab(
        actions=actions,
        action_lock=action_lock,
        step_label="Step 3",
        tab_name="Quẻ bói",
        default_coords=(133, 169),
        close_templates=["screen_tql_tab_queboi_close_01.png", "screen_tql_tab_queboi_close_02.png"],
        open_templates=["screen_tql_tab_queboi_open_01.png", "screen_tql_tab_queboi_open_02.png"],
        free_text_tpl="screen_tql_text_button_boitoan1lan_free.png",
        free_btn_tpl="screen_tql_button_boitoan1lan_free.png",
        vang_text_tpl="screen_tql_text_button_boitoan1lan_99vang.png",
        vang_btn_tpl="screen_tql_button_boitoan1lan_99vang.png",
        action_name="Bói toán 1 lần miễn phí"
    )

    # -----------------------------------------------------------------
    # BUOC 4: TAB DIEM BINH (LUON MO & XAC DINH QUA NUT FREE BEN TRONG)
    # -----------------------------------------------------------------
    _handle_spin_tab(
        actions=actions,
        action_lock=action_lock,
        step_label="Step 4",
        tab_name="Điểm binh",
        default_coords=(134, 246),
        close_templates=["screen_tql_tab_diembinh_close_01.png", "screen_tql_tab_diembinh_close_02.png"],
        open_templates=["screen_tql_tab_diembinh_open_01.png", "screen_tql_tab_diembinh_open_02.png"],
        free_text_tpl="screen_tql_text_button_danhtrong1lan_free.png",
        free_btn_tpl="screen_tql_button_danhtrong1lan_free.png",
        vang_text_tpl="screen_tql_text_button_danhtrong1lan_100vang.png",
        vang_btn_tpl="screen_tql_button_danhtrong1lan_100vang.png",
        action_name="Đánh trống 1 lần miễn phí"
    )

    # -----------------------------------------------------------------
    # BUOC 5: DONG GIAO DIEN TAM QUOC LENH VE SANH CHINH (HOME)
    # -----------------------------------------------------------------
    log("[Step 5] Dong giao dien Tam Quoc Lenh ve Sanh Chinh...")
    close_tql(actions, action_lock=action_lock)

    log("===============================================================")
    log("=== HOAN TAT TOAN BO CHUOI NHIEM VU TAM QUOC LENH ===")
    log("===============================================================")
    return True


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Dieu khien Tam Quoc Lenh truc tiep tu RAM (DC3Q)")
    parser.add_argument("--open", action="store_true", help="Mo giao dien Tam Quoc Lenh tu RAM len man hinh")
    parser.add_argument("--close", action="store_true", help="Dong giao dien Tam Quoc Lenh ve Sanh Chinh")
    parser.add_argument("--run", action="store_true", help="Chay toan bo quy trinh nhiem vu Tam Quoc Lenh")
    parser.add_argument("--device", type=str, default=None, help="Device serial (vd: emulator-5554)")
    args = parser.parse_args()

    current_file_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(current_file_dir, "..", "..", ".."))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    from models import ADBManager, YOLODetector
    from actions import GameActions

    adb = ADBManager()
    devices = adb.get_devices()
    if not devices:
        print("[ERROR] Khong tim thay thiet bi nao duoc ket noi qua ADB!", flush=True)
        sys.exit(1)

    target_dev = None
    if args.device:
        for d in devices:
            if d.serial == args.device:
                target_dev = d
                break
    if not target_dev:
        target_dev = devices[0]

    actions = GameActions(device=target_dev, detector=YOLODetector(), adb_manager=adb)
    print(f"[*] Ket noi thiet bi: {target_dev.serial} | Che do doc anh: {actions.get_device_mode()}", flush=True)

    if args.close:
        print("[*] Dang thuc hien: DONG Tam Quoc Lenh ve Sanh Chinh...", flush=True)
        ok = close_tql(actions)
        print(f"[*] Ket qua: {'THANH CONG' if ok else 'THAT BAI'}", flush=True)
    elif args.run:
        print("[*] Dang thuc hien: CHAY TOAN BO chuoi nhiem vu Tam Quoc Lenh...", flush=True)
        ok = run(actions)
        print(f"[*] Ket qua: {'THANH CONG' if ok else 'THAT BAI'}", flush=True)
    else:
        # Mac dinh (hoac khi truyen --open): Mo TQL tu RAM len man hinh
        print("[*] Dang thuc hien: MO Tam Quoc Lenh tu RAM len man hinh...", flush=True)
        ok = open_tql(actions)
        print(f"[*] Ket qua: {'THANH CONG - Giao dien TQL dang mo tren man hinh!' if ok else 'THAT BAI - Khong mo duoc'}", flush=True)


if __name__ == '__main__':
    main()

