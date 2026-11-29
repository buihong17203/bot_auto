"""
Module Dang Xuat - Nghiep vu rieng cua game Dai Chien Tam Quoc (DC3Q).
Vi tri: games/dc3q/app/dang_xuat.py

Kich ban dang xuat chuan xac thuc 100% qua RAM Frame & Visual Matching:
1. Kiem tra neu game chua o foreground -> Goi mo_game de bat game len.
2. Kiem tra neu da o man hinh Dang Nhap (AuthenActivity) thi hoan tat ngay.
3. Xu ly su kien bat ngo tren sanh chinh (neu co).
4. Buoc 1: Bấm Avatar o GOC TREN CUNG BEN TRAI tai tam chuan (30, 45) de mo 'Thong tin cua toi'.
5. Buoc 2: Cho man hinh 'Thong tin cua toi' hien thi -> Bấm nut banh rang 'Tuy chon' (screen_button_ttct-tuychon.png) tai goc duoi ben phai (902, 504).
6. Buoc 3: Cho popup 'Tuy chon' xuat hien -> Bấm nut 'Cai dat nguoi dung' (screen_button_tc_caidatnguoidung.png) tai (483, 368).
7. Buoc 4: Cho popup 'Cai dat nguoi dung' xuat hien -> Bấm nut 'Doi tai khoan' (screen_button_cdnd_doitaikhoan.png) tai (485, 406).
8. Buoc 5: Cho hop thoai xac nhan xuat hien -> Bấm nut 'Xac nhan' (screen_button_dtk_xacnhan.png.png) tai (585, 355).
9. Buoc 6: Xac nhan game quay ve man hinh Dang Nhap (AuthenActivity).
"""

import os
import time
import logging
import cv2
from . import su_kien_ngau_nhien
from . import mo_game
from . import profile_extractor

LOGGER = logging.getLogger("DC3Q_DangXuat")

def _log(actions, msg: str):
    dev = getattr(actions.device, 'serial', 'DEV')
    print(f"[{dev}] {msg}", flush=True)
    LOGGER.info(msg)

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.abspath(os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "stars", "dang-xuat", "screen"))

# Toa do chuan xac do dac truc tiep tren frame 960x540
AVATAR_COORDS = (45, 45)                 # Tam Avatar goc tren cung ben trai (vung x:15-75, y:15-75)
NUT_TUY_CHON_COORDS = (902, 504)         # Nut banh rang 'Tuy chon' tren form Thong tin cua toi (goc duoi ben phai)
CAI_DAT_NGUOI_DUNG_COORDS = (483, 368)   # Nut 'Cai dat nguoi dung' tren popup Tuy chon (tranh nut Thoat game o y=445)
DOI_TAI_KHOAN_COORDS = (481, 403)        # Nut 'Doi tai khoan' tren popup Cai dat nguoi dung
XAC_NHAN_COORDS = (587, 354)             # Nut 'Xac nhan' tren hop thoai Doi tai khoan

def _get_current_focus(actions) -> str:
    try:
        out = actions.adb.shell(actions.device, "dumpsys window | grep -E 'mCurrentFocus'")
        return out.strip()
    except Exception:
        return ""

def _find_template_coords(actions, template_name: str, threshold: float = 0.70, frame=None) -> tuple | None:
    """Doc frame truc tiep tu RAM Frame va tim toa do thoi gian thuc bang template matching"""
    if frame is None:
        frame = actions.get_ram_screenshot()
    if frame is None:
        return None

    tpl_path = os.path.join(TEMPLATES_DIR, template_name)
    if not os.path.exists(tpl_path):
        return None

    tpl = cv2.imread(tpl_path)
    if tpl is None:
        return None

    res = cv2.matchTemplate(frame, tpl, cv2.TM_CCOEFF_NORMED)
    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
    if max_val >= threshold:
        h, w = tpl.shape[:2]
        cx = max_loc[0] + w // 2
        cy = max_loc[1] + h // 2
        try:
            from .ram_tracker import tracker
            eid = os.path.splitext(template_name)[0].lower()
            tracker.update_element(eid, cx, cy, confidence=max_val, width=w, height=h)
        except Exception:
            pass
        return (cx, cy)
    return None

def _check_and_dismiss_exit_popup(actions):
    """Neu lo cham nham nut Thoat game, kiem tra va bam Huy ngay lap tuc"""
    pt_huy = _find_template_coords(actions, "btn_huy.png", threshold=0.72)
    if pt_huy:
        LOGGER.info(f"[DC3Q][Safe] Phat hien popup Thoat game, bam Huy tai {pt_huy}")
        actions.human_tap(*pt_huy)
        time.sleep(0.5)

def run(actions, package_name: str = "com.daichien.mobile", account=None) -> bool:
    LOGGER.info("[DC3Q][App] === BAT DAU TIEN TRINH DANG XUAT (KICH BAN RAM + VISUAL MATCHING) ===")

    # 0. Kiem tra xem da o form AuthenActivity chua
    focus = _get_current_focus(actions)
    if "AuthenActivity" in focus:
        LOGGER.info("[DC3Q] Game da o san man hinh Dang Nhap (AuthenActivity), khong can thao tac.")
        return True

    # 1. Dam bao game dang mo tren man hinh
    if not mo_game.is_open(actions):
        LOGGER.info("[DC3Q] Game chua mo tren man hinh. Tien hanh dua game len truoc...")
        mo_game.run(actions, package_name=package_name)
        time.sleep(3.0)
        focus = _get_current_focus(actions)
        if "AuthenActivity" in focus:
            LOGGER.info("[DC3Q] Game da o man hinh Dang Nhap sau khi mo lai.")
            return True

    # 2. Kiem tra va dong popup ngau nhien truoc khi thao tac tren sanh (bo qua popup profile)
    su_kien_ngau_nhien.run(actions, exit_game_action="cancel", ignore_profile_popup=True)
    time.sleep(0.5)

    # 3. BUOC 1: Bấm Avatar o GOC TREN CUNG BEN TRAI de mo Thong tin ca nhan
    # Cham nhe vung trong (200, 200) de deselect moi popup/building truoc
    actions.human_tap(200, 200)
    time.sleep(0.4)
    _log(actions, f"[Dang Xuat][Buoc 1] Bam Avatar tai {AVATAR_COORDS}...")
    actions.human_tap(*AVATAR_COORDS)
    time.sleep(0.8)

    # 4. BUOC 2: Tim va bam nut banh rang 'Tuy chon' tren popup Thong tin cua toi (goc duoi phai)
    _log(actions, "[Dang Xuat][Buoc 2] Tim va bam nut 'Tuy chon'...")
    pt_tuychon_btn = None
    for attempt in range(5):
        pt_tuychon_btn = _find_template_coords(actions, "screen_button_ttct-tuychon.png", threshold=0.70)
        if pt_tuychon_btn:
            _log(actions, f"[Dang Xuat] Tim thay nut 'Tuy chon' tai {pt_tuychon_btn}")
            break
        if attempt >= 1 and not pt_tuychon_btn:
            _log(actions, f"[Dang Xuat][Retry] Bam lai Avatar {AVATAR_COORDS}...")
            actions.human_tap(*AVATAR_COORDS)
        time.sleep(0.6)

    if not pt_tuychon_btn:
        _log(actions, "[Dang Xuat] [CANH BAO] Khong thay nut 'Tuy chon', thu deselect roi bam lai Avatar...")
        actions.human_tap(200, 200)
        time.sleep(0.4)
        actions.human_tap(*AVATAR_COORDS)
        time.sleep(0.8)
        pt_tuychon_btn = _find_template_coords(actions, "screen_button_ttct-tuychon.png", threshold=0.68)

    if not pt_tuychon_btn:
        _log(actions, "[Dang Xuat] [LOI] Popup Thong tin ca nhan (Avatar) chua mo! Khong click mu de tranh cham nham cong trinh.")
        return False

    target_tuychon = pt_tuychon_btn
    _log(actions, f"[Dang Xuat] Bam nut 'Tuy chon' tai {target_tuychon}")
    actions.human_tap(*target_tuychon)
    time.sleep(0.8)

    # 5. BUOC 3: Bấm nút 'Cài đặt người dùng' tren popup Tuy chon
    _log(actions, "[Dang Xuat][Buoc 3] Tim va bam 'Cai dat nguoi dung'...")
    pt_cdnd = None
    for attempt in range(4):
        pt_cdnd = _find_template_coords(actions, "screen_button_tc_caidatnguoidung.png", threshold=0.70)
        if not pt_cdnd:
            pt_cdnd = _find_template_coords(actions, "screen_text_button_caidatnguoidung.png", threshold=0.70)
        if pt_cdnd:
            _log(actions, f"[Dang Xuat] Tim thay nut 'Cai dat nguoi dung' tai {pt_cdnd}")
            break
        time.sleep(0.5)

    if not pt_cdnd:
        _log(actions, "[Dang Xuat] [LOI] Popup Tuy chon chua mo hoac khong thay nut 'Cai dat nguoi dung'!")
        return False

    target_cdnd = pt_cdnd
    _log(actions, f"[Dang Xuat] Bam 'Cai dat nguoi dung' tai {target_cdnd}")
    actions.human_tap(*target_cdnd)
    time.sleep(0.8)

    # Phong ngua cham nham nut Thoat game o duoi
    _check_and_dismiss_exit_popup(actions)

    # 6. BUOC 4: Bấm nút 'Đổi tài khoản' tren popup Cai dat nguoi dung
    _log(actions, "[Dang Xuat][Buoc 4] Tim va bam 'Doi tài khoản'...")
    pt_dtk = None
    for attempt in range(4):
        pt_dtk = _find_template_coords(actions, "screen_button_cdnd_doitaikhoan.png", threshold=0.70)
        if not pt_dtk:
            pt_dtk = _find_template_coords(actions, "screen_text_button_cdnd_doitaikhoan.png", threshold=0.70)
        if pt_dtk:
            _log(actions, f"[Dang Xuat] Tim thay nut 'Doi tai khoan' tai {pt_dtk}")
            break
        time.sleep(0.5)

    if not pt_dtk:
        _log(actions, "[Dang Xuat] [LOI] Popup Cai dat nguoi dung chua mo hoac khong thay nut 'Doi tai khoan'!")
        return False

    target_dtk = pt_dtk
    _log(actions, f"[Dang Xuat] Bam 'Doi tai khoan' tai {target_dtk}")
    actions.human_tap(*target_dtk)
    time.sleep(0.8)

    # 7. BUOC 5: Bấm nút 'Xác nhận' tren hop thoai Doi tài khoản
    _log(actions, "[Dang Xuat][Buoc 5] Tim va bam 'Xac nhan'...")
    pt_xn = None
    for attempt in range(4):
        pt_xn = _find_template_coords(actions, "screen_button_dtk_xacnhan.png.png", threshold=0.70)
        if not pt_xn:
            pt_xn = _find_template_coords(actions, "screen_text_button_xacnhan.png", threshold=0.70)
        if pt_xn:
            _log(actions, f"[Dang Xuat] Tim thay nut 'Xac nhan' tai {pt_xn}")
            break
        time.sleep(0.5)

    if not pt_xn:
        _log(actions, "[Dang Xuat] [LOI] Hop thoai Doi tai khoan chua mo hoac khong thay nut 'Xac nhan'!")
        return False

    target_xn = pt_xn
    _log(actions, f"[Dang Xuat] Bam 'Xac nhan' tai {target_xn}")
    actions.human_tap(*target_xn)
    time.sleep(1.0)

    # 8. BUOC 6: Cho game chuyen trang thai ve form Dang Nhap (AuthenActivity)
    _log(actions, "[Dang Xuat][Buoc 6] Cho game chuyen ve form Dang Nhap (AuthenActivity)...")
    logout_success = False

    for attempt in range(30):
        time.sleep(0.5)
        focus = _get_current_focus(actions)
        if "AuthenActivity" in focus:
            _log(actions, f"[Dang Xuat] >>> THANH CONG: Form Dang Nhap (AuthenActivity) da xuat hien! (lan {attempt + 1})")
            logout_success = True
            break

        # Kiem tra dong thoi qua RAM Frame xem template Dang Nhap da xuat hien chua
        ram_frame = actions.get_ram_screenshot()
        if ram_frame is not None:
            login_templates = [
                os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "stars", "dang-nhap", "screen", "screen_button_dang-nhap.png"),
                os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "stars", "dang-nhap", "screen", "screen_input_tai-khoan.png"),
                os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "stars", "dang-nhap", "screen", "screen_tag_dang-nhap_01.png")
            ]
            for tpl_p in login_templates:
                if os.path.exists(tpl_p):
                    t_img = cv2.imread(tpl_p)
                    if t_img is not None:
                        res = cv2.matchTemplate(ram_frame, t_img, cv2.TM_CCOEFF_NORMED)
                        _, max_v, _, _ = cv2.minMaxLoc(res)
                        if max_v >= 0.75:
                            LOGGER.info(f"[DC3Q][RAM Match] Form Dang Nhap da xuat hien tren RAM Frame (Template: {os.path.basename(tpl_p)}, Conf: {max_v:.3f}) tai lan {attempt + 1}!")
                            logout_success = True
                            break
            if logout_success:
                break

        if attempt == 5:
            # Thu an lai nut Xac nhan phong truong hop miss cham
            LOGGER.info(f"[DC3Q][Retry] Thu cham lai nut Xac nhan doi tai khoan tai {target_xn}...")
            actions.human_tap(*target_xn)
        elif attempt == 12:
            # Thu kiem tra va xu ly popup chan
            LOGGER.info("[DC3Q][Retry] Kiem tra su kien ngau nhien hoac popup truoc khi ket thuc cho...")
            su_kien_ngau_nhien.run(actions, ignore_profile_popup=True)

    LOGGER.info(f"[DC3Q] === HOAN TAT KICH BAN DANG XUAT (Ket qua: {logout_success}) ===")
    return logout_success
