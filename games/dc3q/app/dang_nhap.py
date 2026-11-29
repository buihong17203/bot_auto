"""
Module Dang Nhap - Nghiep vu rieng cua game Dai Chien Tam Quoc (DC3Q).
Vi tri: games/dc3q/app/dang_nhap.py

Xac minh chan thuc 100% bang Template Matching ket hop Fallback toa do do dac truc tiep tren 960x540:
- O Tai khoan: match ['screen_input_tai-khoan_baothieu.png', 'screen_input_tai-khoan.png'] hoac fallback (480, 177)
- O Mat khau:  match ['screen_input_mat-khau_baothieu.png', 'screen_input_mat-khau.png'] hoac fallback (480, 228)
- Nut Login:   match ['screen_button_dang-nhap.png'] hoac fallback (481, 315)
- Nut Vao Game: (480, 420)
"""

import os
import time
import logging
import cv2
from . import dang_xuat, su_kien_ngau_nhien

LOGGER = logging.getLogger("DC3Q_DangNhap")

def _log(actions, msg: str):
    dev = getattr(actions.device, 'serial', 'DEV')
    print(f"[{dev}] {msg}", flush=True)
    LOGGER.info(msg)

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.abspath(os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "stars", "dang-nhap", "screen"))

# Toa do fallback chuan xac da do dac 100% tren 960x540
USERNAME_COORDS = (480, 186)
PASSWORD_COORDS = (481, 243)
LOGIN_BTN_COORDS = (481, 302)
VAO_GAME_BTN = (480, 420)

def _get_current_focus(actions) -> str:
    try:
        out = actions.adb.shell(actions.device, "dumpsys window | grep -E 'mCurrentFocus'")
        return out.strip()
    except Exception:
        return ""

def _find_input_point(actions, template_names: list, fallback_coords: tuple, threshold: float = 0.65) -> tuple:
    """Tim toa do input bang template matching (ho tro ca anh binh thuong va anh bao thieu vien do)"""
    frame = actions.get_screenshot()
    if frame is not None:
        for tpl_name in template_names:
            tpl_path = os.path.join(TEMPLATES_DIR, tpl_name)
            if os.path.exists(tpl_path):
                tpl = cv2.imread(tpl_path)
                if tpl is not None:
                    res = cv2.matchTemplate(frame, tpl, cv2.TM_CCOEFF_NORMED)
                    min_v, max_v, min_l, max_l = cv2.minMaxLoc(res)
                    if max_v >= threshold:
                        h, w = tpl.shape[:2]
                        # Click o phan giua/trai de vao dung vung go text
                        pt = (max_l[0] + w // 2, max_l[1] + int(h * 0.45))
                        LOGGER.info(f"[DC3Q][Template] Tim thay '{tpl_name}' tai {pt} (Conf: {max_v:.3f})")
                        try:
                            from .ram_tracker import tracker
                            eid = os.path.splitext(tpl_name)[0].lower()
                            tracker.update_element(eid, pt[0], pt[1], confidence=max_v, width=w, height=h)
                        except Exception:
                            pass
                        return pt

    LOGGER.info(f"[DC3Q][Physical] Su dung toa do chuan cho input: {fallback_coords}")
    return fallback_coords

def classify_login_ui(actions, frame=None) -> tuple[str, str]:
    """
    Phan tich UI sau dang nhap de phat hien cac tinh huong:
    - POPUP_PROFILE_UPDATE: Pop-up Cap nhat thong tin ca nhan (chi dong, khong nhap)
    - SERVER_MAINTENANCE: Thong bao bao tri may chu
    - WRONG_CREDENTIALS: Sai thong tin dang nhap / khong duoc bo trong
    - SECURITY_VERIFICATION: Yeu cau xac minh bao mat / OTP
    - LOGIN_SUCCESS: Dang nhap thanh cong, da chuyen canh
    """
    focus = _get_current_focus(actions)
    if "AuthenActivity" not in focus and "com.daichien.mobile" in focus:
        return ("LOGIN_SUCCESS", "Form AuthenActivity da dong thanh cong")

    # Kiem tra UI XML va Frame
    try:
        xml = actions.app.dump_ui_xml()
        xml_lower = xml.casefold() if xml else ""
    except Exception:
        xml_lower = ""

    # 1. Kiem tra Bao tri (Server Maintenance)
    if any(k in xml_lower for k in ["bảo trì", "đang bảo trì", "bảo trì hệ thống", "server bảo trì"]):
        LOGGER.warning("[DC3Q][Classify] Phat hien thong bao BAO TRI MAY CHU!")
        return ("SERVER_MAINTENANCE", "Máy chủ đang bảo trì")

    # 2. Kiem tra Sai thong tin / Thieu thong tin
    if any(k in xml_lower for k in ["không được bỏ trống", "sai mật khẩu", "tài khoản không tồn tại", "đăng nhập thất bại"]):
        LOGGER.error("[DC3Q][Classify] Phat hien thong bao SAI THONG TIN DANG NHAP!")
        return ("WRONG_CREDENTIALS", "Sai mật khẩu hoặc thông tin đăng nhập")

    # 3. Kiem tra Xac minh bao mat / OTP
    if any(k in xml_lower for k in ["xác minh bảo mật", "mã otp", "mã xác thực", "xác thực tài khoản"]):
        LOGGER.warning("[DC3Q][Classify] Phat hien yeu cau XAC MINH BAO MAT / OTP!")
        return ("SECURITY_VERIFICATION", "Yêu cầu xác minh bảo mật hoặc OTP")

    # 4. Kiem tra Pop-up Cap nhat thong tin ca nhan (chi dong bang nut X, khong nhap lieu)
    if any(k in xml_lower for k in ["cập nhật thông tin cá nhân", "theo quy định hiện hành"]):
        LOGGER.info("[DC3Q][Classify] Phat hien popup 'Cập nhật thông tin cá nhân'. Tien hanh dong nut X...")
        actions.human_tap(788, 193)
        time.sleep(1.0)
        return ("POPUP_PROFILE_UPDATE", "Đã đóng pop-up Cập nhật thông tin cá nhân")

    # 5. Kiem tra Cap nhat phien ban
    if any(k in xml_lower for k in ["cập nhật phiên bản", "có bản mới", "thoát ra tải lại", "cap nhat phien ban"]):
        LOGGER.warning("[DC3Q][Classify] Phat hien thong bao CAP NHAT PHIEN BAN!")
        actions.human_tap(480, 325)
        time.sleep(1.5)
        return ("UPDATE_VERSION_REQUIRED", "Game có phiên bản mới cần cập nhật")

    return ("UNKNOWN", "Trang thai chua xac dinh")


def verify_home_screen_triple_check(actions, required_success: int = 3, interval: float = 1.5) -> bool:
    """
    Xac minh man hinh HOME voi 3 lan kiem tra lien tiep.
    Dam bao chac chan 100% bot da dung vung tai sanh chinh truoc khi tra ve True.
    """
    LOGGER.info(f"[DC3Q][Verify] Tien hanh xac minh man hinh HOME voi {required_success} lan kiem tra lien tiep...")
    consecutive_ok = 0

    for i in range(required_success + 2):
        # Xu ly tat popup neu co de tranh bi che
        su_kien_ngau_nhien.run(actions)
        time.sleep(0.5)

        focus = _get_current_focus(actions)
        if "com.daichien.mobile" not in focus or "AuthenActivity" in focus:
            consecutive_ok = 0
            time.sleep(interval)
            continue

        try:
            xml = actions.app.dump_ui_xml()
            xml_lower = xml.casefold() if xml else ""
        except Exception:
            xml_lower = ""

        # Cac dau hieu bat bien cua man hinh HOME (Sanh chinh):
        # 1. Kiem tra icon Quan Su (screen_quan-su_01 nguyen ban)
        has_quan_su = (
            actions.smart_click.find_target("screen_quan-su_01", threshold=0.60) is not None
            or actions.smart_click.find_template("quan-su", threshold=0.60) is not None
        )

        is_home = (
            has_quan_su
            or any(k in xml_lower for k in ["quân sự", "quốc chiến", "hoạt động", "thành chính", "tam quốc lệnh", "nhiệm vụ", "xã giao"])
            or actions.smart_click.find_target("icon_home") is not None
            or actions.smart_click.find_target("screen_home_menu_sukien_dangmo") is not None
            or actions.smart_click.find_target("screen_home_menu_sukien_dangdong") is not None
        )

        if is_home:
            consecutive_ok += 1
            LOGGER.info(f"[DC3Q][Verify] Lan {consecutive_ok}/{required_success}: Xac nhan dang o man hinh HOME!")
            if consecutive_ok >= required_success:
                LOGGER.info("[DC3Q][Verify] >>> XAC MINH TRIPLE-CHECK HOAN TAT: 100% DA DUNG O SANH CHINH (HOME)!")
                return True
        else:
            consecutive_ok = 0
            LOGGER.debug(f"[DC3Q][Verify] Kiem tra lan {i+1} chua dat dieu kien HOME, thu lai...")

        time.sleep(interval)

    return False


def _escape_shell_input(text: str) -> str:
    """Escape ky tu dac biet cho lenh adb shell input text tren Android"""
    escaped = ""
    for ch in str(text):
        if ch == ' ':
            escaped += "%s"
        elif ch in ['\\', '$', '"', "'", '`', '(', ')', '&', ';', '|', '<', '>', '~', '#', '*']:
            escaped += f"\\{ch}"
        else:
            escaped += ch
    return escaped


def _clear_and_type(actions, target_pt, text):
    """Cham vao o input, xoa sach chuoi cu va nhap chuoi moi"""
    actions.human_tap(*target_pt)
    time.sleep(0.4)

    # Move end va xoa sach 35 ky tu bang lenh shell gop nhanh
    try:
        del_cmd = "input keyevent 123 " + " ".join(["67"] * 35)
        actions.adb.shell(actions.device, del_cmd)
    except Exception:
        actions.adb.keyevent(actions.device, 123)
        for _ in range(35):
            actions.adb.keyevent(actions.device, 67)
    time.sleep(0.2)

    # Nhap text moi da duoc escape an toan
    safe_text = _escape_shell_input(text)
    actions.adb.shell(actions.device, f"input text {safe_text}")
    time.sleep(0.4)

def run(actions, account, package_name: str = "com.daichien.mobile") -> bool:
    if not account:
        LOGGER.error("[DC3Q] Khong co thong tin tai khoan de dang nhap!")
        return False

    _log(actions, f"=== BAT DAU DANG NHAP TAI KHOAN: {account.username} ===")

    # 1. Kiem tra game da mo chua
    if not actions.is_game_running(package_name):
        _log(actions, f"Game chua chay, tien hanh mo {package_name}...")
        actions.open_game(package_name)
        time.sleep(6.0)

    # 2. Xu ly pop-up neu co
    su_kien_ngau_nhien.run(actions)
    actions.auto_dismiss_popups()

    # 3. Kiem tra trang thai: Neu chua o AuthenActivity -> Goi dang_xuat de ve form
    focus = _get_current_focus(actions)
    if "AuthenActivity" not in focus:
        _log(actions, f"Chua o man hinh Login (Focus: {focus}). Tien hanh Dang Xuat de ve form...")
        logout_success = dang_xuat.run(actions, package_name)
        if not logout_success:
            _log(actions, "[Loi] Khong the dang xuat ve form Login! Huy bo de tranh log ao.")
            return False

    # 4. Cho form AuthenActivity san sang
    _log(actions, "Cho form AuthenActivity hien thi...")
    form_ready = False
    for _ in range(10):
        focus = _get_current_focus(actions)
        if "AuthenActivity" in focus:
            form_ready = True
            break
        time.sleep(1.0)

    if not form_ready:
        _log(actions, f"[Loi] Form AuthenActivity khong xuat hien (Focus: {focus})! Huy bo.")
        return False

    time.sleep(1.0)

    # 5. Xac dinh vi tri va Nhap Username (ho tro ca template bao thieu vien do)
    pt_user = _find_input_point(
        actions,
        template_names=["screen_input_tai-khoan_baothieu.png", "screen_input_tai-khoan.png"],
        fallback_coords=USERNAME_COORDS
    )
    _log(actions, f"Nhap tai khoan: {account.username} tai {pt_user}")
    _clear_and_type(actions, pt_user, account.username)

    # 6. Xac dinh vi tri va Nhap Password (ho tro ca template bao thieu vien do)
    pt_pass = _find_input_point(
        actions,
        template_names=["screen_input_mat-khau_baothieu.png", "screen_input_mat-khau.png"],
        fallback_coords=PASSWORD_COORDS
    )
    _log(actions, f"Nhap mat khau tai {pt_pass}")
    _clear_and_type(actions, pt_pass, account.password)

    # An ban phim ao bang KEYCODE_ESCAPE (111) de khong mat focus va khong cham lech form
    try:
        actions.adb.keyevent(actions.device, 111)  # KEYCODE_ESCAPE
    except Exception:
        actions.human_tap(200, 100)
    time.sleep(0.6)

    # 7. Xac dinh vi tri va Bam nut DANG NHAP (cam)
    pt_login = _find_input_point(
        actions,
        template_names=["screen_button_dang-nhap.png"],
        fallback_coords=LOGIN_BTN_COORDS
    )
    _log(actions, f"Bam nut DANG NHAP tai {pt_login}...")
    actions.human_tap(*pt_login)
    time.sleep(2.5)

    # 8. Xac minh: Form AuthenActivity phai bien mat va phan tich UI
    _log(actions, "Cho AuthenActivity dong va phan tich UI sau dang nhap...")
    auth_closed = False
    for attempt in range(15):
        time.sleep(1.5)
        status_code, status_msg = classify_login_ui(actions)
        if status_code == "LOGIN_SUCCESS":
            auth_closed = True
            _log(actions, f"Form Login da dong thanh cong tai nhip {attempt + 1}: {status_msg}")
            break
        elif status_code == "SERVER_MAINTENANCE":
            _log(actions, f"[CANH BAO] {status_msg}. Dung tien trinh de bao tri.")
            return False
        elif status_code == "WRONG_CREDENTIALS":
            _log(actions, f"[LOI] {status_msg} cho tai khoan {account.username}!")
            return False
        elif status_code == "SECURITY_VERIFICATION":
            _log(actions, f"[CANH BAO] {status_msg} cho tai khoan {account.username}!")
            return False
        elif status_code == "UPDATE_VERSION_REQUIRED":
            _log(actions, f"[CANH BAO] {status_msg}. Tam dung de cap nhat game!")
            return False
        elif status_code == "POPUP_PROFILE_UPDATE":
            _log(actions, "Da tu dong dong popup 'Cap nhat thong tin ca nhan' bang nut X, tiep tuc cho vao game...")

        # Neu sau 3 lan ma form van chua dong va van o AuthenActivity, thu cham lai nut Dang Nhap phong truong hop miss click
        if attempt == 3 and not auth_closed:
            _log(actions, f"[Retry] Form login van con mo, thu cham lai nut DANG NHAP tai {pt_login}...")
            actions.human_tap(*pt_login)

    if not auth_closed:
        _log(actions, f"[LOI] DANG NHAP THAT BAI cho {account.username}! Vui long kiem tra sai mat khau hoac loi mang.")
        return False

    # 9. Cho man hinh Chon Server / Vao Game
    _log(actions, "Cho tai man hinh Vao Game / Chon Server...")
    time.sleep(1.5)

    # Bam nut Vao Game o giua man hinh (480, 420)
    _log(actions, f"Bam nut Vao Game tai {VAO_GAME_BTN}...")
    actions.human_tap(*VAO_GAME_BTN)
    
    # Cho game bat dau ket noi server va load map (it nhat 3.5 giay de khong bao gio nhan nham man hinh loading)
    _log(actions, "Cho game ket noi server va tai ban do thanh tri...")
    time.sleep(3.5)

    # 10. Check lien tuc xem da vao SANH CHINH (HOME) chua (yeu cau xac thuc 2 lan lien tiep de 100% vao that)
    _log(actions, "Dang doi vao SANH CHINH (HOME)...")
    home_start_time = time.time()
    consecutive_home = 0

    tpl_dong_p = os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "stars", "home", "screen", "screen_home_menu_sukien_dangdong.png")
    tpl_dong_img = cv2.imread(tpl_dong_p) if os.path.exists(tpl_dong_p) else None
    tpl_mo_p = os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "stars", "home", "screen", "screen_home_menu_sukien_dangmo.png")
    tpl_mo_img = cv2.imread(tpl_mo_p) if os.path.exists(tpl_mo_p) else None

    for attempt in range(45):
        frame = actions.get_ram_screenshot()
        is_home_now = False

        if frame is not None:
            # 1. Kiem tra menu su kien (dang dong hoac dang mo o top-right x:650-800, y:30-140) voi conf cao >= 0.80
            for t_img in [tpl_dong_img, tpl_mo_img]:
                if t_img is not None:
                    res_d = cv2.matchTemplate(frame, t_img, cv2.TM_CCOEFF_NORMED)
                    _, max_v, _, max_loc = cv2.minMaxLoc(res_d)
                    if max_v >= 0.80 and 650 <= max_loc[0] <= 800 and 30 <= max_loc[1] <= 140:
                        is_home_now = True
                        break

            # 2. Hoac kiem tra icon Quan Su o goc duoi trai (x <= 130, y >= 440) voi conf >= 0.68
            if not is_home_now:
                for q_tpl in ["screen_quan-su_01", "screen_quan-su_02"]:
                    q_res = actions.smart_click.find_target(q_tpl, threshold=0.68, frame=frame)
                    if q_res:
                        cx, cy = q_res['center']
                        if cx <= 130 and cy >= 440:
                            is_home_now = True
                            break

        if is_home_now:
            consecutive_home += 1
            if consecutive_home >= 2:
                elapsed = time.time() - home_start_time
                _log(actions, f">>> [XAC NHAN 100%] Da vao SANH CHINH (HOME) sau {elapsed:.1f}s! San sang tiep tuc cho {account.username}...")
                time.sleep(0.8)
                return True
        else:
            consecutive_home = 0

        # Tu dong tat popup quang cao/thong bao neu co (khong dung OCR)
        actions.auto_dismiss_popups(max_attempts=1, delay=0.1, use_ocr=False)

        # Neu sau 6s ma van o man hinh Vao Game (miss click), thu cham lai nut Vao Game
        if attempt in [6, 14]:
            focus = _get_current_focus(actions)
            if "AuthenActivity" not in focus and "com.daichien.mobile" in focus:
                _log(actions, f"[Retry] Cham lai nut Vao Game tai {VAO_GAME_BTN}...")
                actions.human_tap(*VAO_GAME_BTN)

        time.sleep(0.7)

    _log(actions, f"[LOI] Het thoi gian cho man hinh HOME cho {account.username}!")
    return False
