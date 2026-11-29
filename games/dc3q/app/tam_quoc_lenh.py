"""
Module Tam Quoc Lenh - Nghiep vu rieng cua game Dai Chien Tam Quoc (DC3Q).
Vi tri: games/dc3q/app/tam_quoc_lenh.py

LUÔN LUÔN QUET TOA DO VA CAP NHAT TOA DO THEO THOI GIAN THUC QUA RAM FRAME:
1. Mo Tam Quoc Lenh tu sanh chinh qua RAM Matching.
2. Chuyen tab Que boi -> Nhan Boi toan 1 lan mien phi (qua RAM Matching).
3. Chuyen tab Diem binh -> Nhan Danh trong 1 lan mien phi (qua RAM Matching).
4. Quay ve tab Tam Quoc Lenh -> Nhan thuong nhanh (Thương & Nhiem vu).
5. Dong Tam Quoc Lenh bang nut [X] cam ve sanh chinh (qua RAM Matching).
"""

import os
import time
import logging
import cv2
import numpy as np

LOGGER = logging.getLogger("DC3Q_TamQuocLenh")

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
TQL_TEMPLATES_DIR = os.path.abspath(os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "targets", "01_tam-quoc-lenh", "screen"))
HOME_TEMPLATES_DIR = os.path.abspath(os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "stars", "home", "screen"))

# Cache template anh de tranh doc file lap di lap lai nhieu lan
_CACHED_TEMPLATES = {}

def _get_template_img(template_name: str) -> np.ndarray | None:
    if template_name in _CACHED_TEMPLATES:
        return _CACHED_TEMPLATES[template_name]
    
    # Tim trong thu muc TQL
    p = os.path.join(TQL_TEMPLATES_DIR, template_name)
    if not os.path.exists(p):
        # Tim trong thu muc Home
        p = os.path.join(HOME_TEMPLATES_DIR, template_name)
    
    if os.path.exists(p):
        img = cv2.imread(p)
        if img is not None:
            _CACHED_TEMPLATES[template_name] = img
            return img
    return None

def find_realtime_coords(actions, template_names: list, threshold: float = 0.68, frame: np.ndarray = None) -> tuple | None:
    """
    Doc Framebuffer truc tiep tu RAM va tim toa do thoi gian thuc cua template co confidence cao nhat.
    Tra ve: (cx, cy, conf, matched_template_name) hoac None.
    """
    if frame is None:
        frame = actions.get_ram_screenshot()
    if frame is None:
        return None

    best_match = None
    best_conf = 0.0
    best_name = None

    if isinstance(template_names, str):
        template_names = [template_names]

    for name in template_names:
        if not name.endswith(".png"):
            name = name + ".png"
        tpl = _get_template_img(name)
        if tpl is None:
            continue

        th, tw = tpl.shape[:2]
        if th > frame.shape[0] or tw > frame.shape[1]:
            continue

        res = cv2.matchTemplate(frame, tpl, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)

        if max_val >= threshold and max_val > best_conf:
            best_conf = max_val
            best_match = (max_loc[0] + tw // 2, max_loc[1] + th // 2)
            best_name = name

    if best_match:
        cx, cy = best_match
        LOGGER.info(f"[TQL/RAM Real-Time] Phat hien '{best_name}' tai ({cx}, {cy}) (Conf: {best_conf:.3f})")
        return (cx, cy, best_conf, best_name)

    return None

def is_tql_open(actions, frame: np.ndarray = None) -> bool:
    """Kiem tra xem giao dien Tam Quoc Lenh co dang mo hay khong bang RAM Frame"""
    res = find_realtime_coords(
        actions,
        [
            "screen_tql_button_dong_tiengiailenh.png",
            "screen_tql_title_tiengiailenh.png",
            "screen_tql_tab_tamquoclenh_open_01.png",
            "screen_tql_tab_queboi_open_01.png",
            "screen_tql_tab_diembinh_open_01.png"
        ],
        threshold=0.72,
        frame=frame
    )
    return res is not None

def run(actions) -> bool:
    """
    Thuc hien toan bo nhiem vu Tam Quoc Lenh:
    Moi thao tac deu quet va cap nhat toa do thoi gian thuc tu RAM Frame.
    """
    LOGGER.info("=== [TQL] BAT DAU NHIEM VU TAM QUOC LENH (REAL-TIME RAM COORDS) ===")
    realtime_registry = {}

    # -------------------------------------------------------------
    # BUOC 1: KIEM TRA & MO TAM QUOC LENH TU SANH CHINH
    # -------------------------------------------------------------
    if not is_tql_open(actions):
        LOGGER.info("[TQL/Step 1] Quet RAM tim icon Tam Quoc Lenh tai sanh chinh...")
        open_res = None
        for attempt in range(5):
            open_res = find_realtime_coords(
                actions,
                [
                    "screen_tam-quoc-lenh_01.png",
                    "screen_tam-quoc-lenh_02.png"
                ],
                threshold=0.75
            )
            if open_res:
                break
            time.sleep(1.0)

        if open_res:
            cx, cy, conf, name = open_res
            realtime_registry['icon_tql'] = (cx, cy)
            LOGGER.info(f"[TQL/Step 1] Bam icon Tam Quoc Lenh tai toa do RAM thuc te: ({cx}, {cy})")
            actions.human_tap(cx, cy)
            time.sleep(2.5)
        else:
            LOGGER.warning("[TQL/Step 1] Khong tim thay icon Tam Quoc Lenh qua RAM tren sanh chinh! Thu fallback tam (459, 70)")
            actions.human_tap(459, 70)
            time.sleep(2.5)

    # Xac minh da mo thanh cong Tam Quoc Lenh
    if not is_tql_open(actions):
        LOGGER.warning("[TQL] Chua mo duoc giao dien Tam Quoc Lenh. Thu cham lai lan 2...")
        actions.human_tap(459, 70)
        time.sleep(2.5)

    # -------------------------------------------------------------
    # BUOC 2: TAB QUE BOI & BOI TOAN MIEN PHI
    # -------------------------------------------------------------
    LOGGER.info("[TQL/Step 2] Quet RAM tim tab 'Quẻ bói'...")
    queboi_res = find_realtime_coords(
        actions,
        [
            "screen_tql_tab_queboi_close_01.png",
            "screen_tql_tab_queboi_close_02.png",
            "screen_tql_text_queboi_close_02.png",
            "screen_tql_tab_queboi_open_01.png",
            "screen_tql_text_queboi_open_01.png"
        ],
        threshold=0.68
    )
    if queboi_res:
        cx, cy, conf, name = queboi_res
        realtime_registry['tab_queboi'] = (cx, cy)
        LOGGER.info(f"[TQL/Step 2] Bam tab 'Quẻ bói' tai toa do RAM thuc te: ({cx}, {cy})")
        actions.human_tap(cx, cy)
    else:
        LOGGER.warning("[TQL/Step 2] Khong tim thay tab Que boi qua RAM, fallback tam (133, 169)")
        actions.human_tap(133, 169)
    time.sleep(1.8)

    # Quet RAM tim nut "Boi toan 1 lan mien phi"
    LOGGER.info("[TQL/Step 2] Quet RAM tim nut 'Bói toán 1 lần miễn phí'...")
    boitoan_free_res = find_realtime_coords(
        actions,
        [
            "screen_tql_button_boitoan1lan_free.png",
            "screen_tql_text_button_boitoan1lan_free.png"
        ],
        threshold=0.68
    )
    if boitoan_free_res:
        cx, cy, conf, name = boitoan_free_res
        realtime_registry['btn_boitoan_free'] = (cx, cy)
        LOGGER.info(f"[TQL/Step 2] Phat hien nut Boi toan mien phi! Bam tai toa do RAM thuc te: ({cx}, {cy})")
        actions.human_tap(cx, cy)
        time.sleep(2.0)
        # Dong popup Chuc mung nhan duoc (an vao cho trong de thoat)
        LOGGER.info("[TQL/Step 2] Dong hop thoai nhan thuong boi toan...")
        actions.human_tap(480, 100)
        time.sleep(0.8)
    else:
        LOGGER.info("[TQL/Step 2] Khong tim thay nut Boi toan mien phi (co the da nhan truoc do hoac chi con nut ton vang).")

    # -------------------------------------------------------------
    # BUOC 3: TAB DIEM BINH & DANH TRONG MIEN PHI
    # -------------------------------------------------------------
    LOGGER.info("[TQL/Step 3] Quet RAM tim tab 'Điểm binh'...")
    diembinh_res = find_realtime_coords(
        actions,
        [
            "screen_tql_tab_diembinh_close_01.png",
            "screen_tql_tab_diembinh_close_02.png",
            "screen_tql_text_diembinh_close_02.png",
            "screen_tql_tab_diembinh_open_01.png",
            "screen_tql_text_diembinh_open_01.png"
        ],
        threshold=0.68
    )
    if diembinh_res:
        cx, cy, conf, name = diembinh_res
        realtime_registry['tab_diembinh'] = (cx, cy)
        LOGGER.info(f"[TQL/Step 3] Bam tab 'Điểm binh' tai toa do RAM thuc te: ({cx}, {cy})")
        actions.human_tap(cx, cy)
    else:
        LOGGER.warning("[TQL/Step 3] Khong tim thay tab Diem binh qua RAM, fallback tam (134, 246)")
        actions.human_tap(134, 246)
    time.sleep(1.8)

    # Quet RAM tim nut "Danh trong 1 lan mien phi"
    LOGGER.info("[TQL/Step 3] Quet RAM tim nut 'Đánh trống 1 lần miễn phí'...")
    danhtrong_free_res = find_realtime_coords(
        actions,
        [
            "screen_tql_button_danhtrong1lan_free.png",
            "screen_tql_text_button_danhtrong1lan_free.png"
        ],
        threshold=0.68
    )
    if danhtrong_free_res:
        cx, cy, conf, name = danhtrong_free_res
        realtime_registry['btn_danhtrong_free'] = (cx, cy)
        LOGGER.info(f"[TQL/Step 3] Phat hien nut Danh trong mien phi! Bam tai toa do RAM thuc te: ({cx}, {cy})")
        actions.human_tap(cx, cy)
        time.sleep(2.0)
        # Dong popup Chuc mung nhan duoc
        LOGGER.info("[TQL/Step 3] Dong hop thoai nhan thuong diem binh...")
        actions.human_tap(480, 100)
        time.sleep(0.8)
    else:
        LOGGER.info("[TQL/Step 3] Khong tim thay nut Danh trong mien phi (co the da nhan truoc do hoac chi con nut ton vang).")

    # -------------------------------------------------------------
    # BUOC 4: TAB TAM QUOC LENH & NHAN NHANH PHAN THUONG
    # -------------------------------------------------------------
    LOGGER.info("[TQL/Step 4] Quet RAM tim tab 'Tam Quốc Lệnh' de nhan thuong...")
    tql_tab_res = find_realtime_coords(
        actions,
        [
            "screen_tql_tab_tamquoclenh_close_01.png",
            "screen_tql_tab_tamquoclenh_close_02.png",
            "screen_tql_text_tamquoclenh_close_02.png",
            "screen_tql_tab_tamquoclenh_open_01.png",
            "screen_tql_text_tamquoclenh_open_01.png"
        ],
        threshold=0.68
    )
    if tql_tab_res:
        cx, cy, conf, name = tql_tab_res
        realtime_registry['tab_tql'] = (cx, cy)
        LOGGER.info(f"[TQL/Step 4] Bam tab 'Tam Quốc Lệnh' tai toa do RAM thuc te: ({cx}, {cy})")
        actions.human_tap(cx, cy)
    else:
        LOGGER.warning("[TQL/Step 4] Khong tim thay tab TQL qua RAM, fallback tam (134, 93)")
        actions.human_tap(134, 93)
    time.sleep(1.5)

    # 4.1 Tab con Thuong & nut Nhan nhanh
    thuong_btn_res = find_realtime_coords(
        actions,
        ["screen_tql_tab-tql_tab-thuong_button-nhannhanh_on.png"],
        threshold=0.75
    )
    if thuong_btn_res:
        cx, cy, conf, name = thuong_btn_res
        LOGGER.info(f"[TQL/Step 4.1] Phat hien nut 'Nhan nhanh' thuong Tam Quoc Lenh sang tai ({cx}, {cy})! Bam nhan...")
        actions.human_tap(cx, cy)
        time.sleep(1.5)
        actions.human_tap(480, 100)
        time.sleep(0.5)
    else:
        LOGGER.info("[TQL/Step 4.1] Khong co thuong Tam Quoc Lenh nao can nhan nhanh.")

    # 4.2 Chuyen tab con Nhiem vu & nut Nhan nhanh
    nhiemvu_tab_res = find_realtime_coords(
        actions,
        [
            "screen_tql_tab-tql_tab-nhiemvu_close_01.png",
            "screen_tql_tab-tql_tab-nhiemvu_close_02.png",
            "screen_tql_text_tab-nhiemvu_close.png"
        ],
        threshold=0.72
    )
    if nhiemvu_tab_res:
        cx, cy, conf, name = nhiemvu_tab_res
        LOGGER.info(f"[TQL/Step 4.2] Chuyen sang tab con Nhiem vu tai ({cx}, {cy})...")
        actions.human_tap(cx, cy)
        time.sleep(1.2)

        nhiemvu_btn_res = find_realtime_coords(
            actions,
            ["screen_tql_tab-tql_tab-nhiemvu_button_nhannhanh_on.png"],
            threshold=0.75
        )
        if nhiemvu_btn_res:
            cx, cy, conf, name = nhiemvu_btn_res
            LOGGER.info(f"[TQL/Step 4.2] Phat hien nut 'Nhan nhanh' nhiem vu tai ({cx}, {cy})! Bam nhan...")
            actions.human_tap(cx, cy)
            time.sleep(1.5)
            actions.human_tap(480, 100)
            time.sleep(0.5)
        else:
            LOGGER.info("[TQL/Step 4.2] Khong co nhiem vu nao can nhan nhanh.")

    # -------------------------------------------------------------
    # BUOC 5: DONG GIAO DIEN TAM QUOC LENH VE SANH CHINH
    # -------------------------------------------------------------
    LOGGER.info("[TQL/Step 5] Quet RAM tim nut [X] cam de dong Tam Quoc Lenh ve sanh chinh...")
    for attempt in range(4):
        dong_res = find_realtime_coords(
            actions,
            ["screen_tql_button_dong_tiengiailenh.png"],
            threshold=0.70
        )
        if dong_res:
            cx, cy, conf, name = dong_res
            realtime_registry['btn_dong_tql'] = (cx, cy)
            LOGGER.info(f"[TQL/Step 5] Bam nut [X] cam tai toa do RAM thuc te: ({cx}, {cy}) (lan {attempt + 1})")
            actions.human_tap(cx, cy)
        else:
            LOGGER.info("[TQL/Step 5] Khong thay nut [X] qua RAM, fallback tam (880, 34)")
            actions.human_tap(880, 34)

        time.sleep(1.5)
        # Kiem tra xem giao dien TQL da dong chua
        if not is_tql_open(actions):
            LOGGER.info("[TQL/Step 5] >>> XAC NHAN: Giao dien Tam Quoc Lenh da dong thanh cong!")
            break

    LOGGER.info("=== [TQL] HOAN TAT NHIEM VU TAM QUOC LENH ===")
    return True
