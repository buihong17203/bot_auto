"""
Module Su Kien Ngau Nhien - Nghiep vu rieng cua game Dai Chien Tam Quoc (DC3Q).
Vi tri: games/dc3q/app/su_kien_ngau_nhien.py

Muc dich:
Xu ly cac su kien bat ngo, ngau nhien (khong phai luc nao cung gap, chua biet bao gio gap):
1. Pop-up treo may / Idle: "Chua Cong con do chu?" -> Bam nut "Ve lanh dia".
2. Pop-up bat ngo: "Thoat game" ("Quoc gia con chuyen dai su dang cho Chua Cong giai quyet"):
   - Neu la su kien ngau nhien bat ngo xuat hien -> CHON 'HUY' de giu luong tiep tuc chay trong game.
   - Neu nguoi dung chu dong muon thoat va mo lai (giu nguyen tai khoan cu) -> CHON 'XAC NHAN'.
3. Pop-up dot kich: "Dich quan tap kich" -> Bam dong / bo qua.
4. Pop-up rot mang / Mat ket noi server -> Bam "Xac nhan" / "Thu lai".
5. Co che quet dong: Tu dong load toan bo template trong thu muc random-events.
"""

import os
import time
import logging
import threading
import cv2

LOGGER = logging.getLogger("DC3Q_SuKienNgauNhien")

# Duong dan thu muc templates su kien ngau nhien
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
RANDOM_EVENTS_DIR = os.path.abspath(os.path.join(CURRENT_DIR, "..", "data", "img", "templates", "random-events"))

class RandomEventManager:
    def __init__(self, actions):
        self.actions = actions
        self._templates_cache = {}
        self._loaded = False

    def _load_random_event_templates(self):
        """Tu dong quet va nhat toan bo template anh tu thu muc random-events"""
        if self._loaded:
            return

        if os.path.exists(RANDOM_EVENTS_DIR):
            for root, _, files in os.walk(RANDOM_EVENTS_DIR):
                for f in files:
                    if f.lower().endswith(".png") and not f.startswith("full-screen") and f != "image.png":
                        key = os.path.splitext(f)[0].lower()
                        full_path = os.path.join(root, f)
                        try:
                            tpl_img = cv2.imread(full_path)
                            if tpl_img is not None:
                                self._templates_cache[key] = (tpl_img, full_path)
                        except Exception:
                            pass

        self._loaded = True
        LOGGER.debug(f"[DC3Q][Event] Da nap {len(self._templates_cache)} templates su kien ngau nhien.")

    def handle(self, frame=None, exit_game_action: str = "cancel", ignore_profile_popup: bool = False) -> bool:
        """
        Kiem tra va xu ly su kien ngau nhien tren man hinh.
        :param frame: Khung hinh hien tai (neu None, se tu chup).
        :param exit_game_action: 'cancel' (default - chon Huy khi ngau nhien gap Thoat game), hoac 'confirm' (chon Xac nhan de thoat app).
        :param ignore_profile_popup: (Khong con su dung - man hinh 'Thong tin cua toi' la giao dien he thong/profile, khong phai su kien ngau nhien).
        :return: True neu phat hien va xu ly thanh cong su kien ngau nhien; False neu man hinh binh thuong.
        """
        self._load_random_event_templates()

        if frame is None:
            frame = self.actions.get_screenshot()

        if frame is None:
            return False

        # =====================================================================
        # 1. SU KIEN NGAU NHIEN: Cua hang / Kho tui Tai Nguyen, Ngan Phieu, Bai Mien Chien
        # Xuat hien khi vo tinh cham nham vao thanh tai nguyen / bieu tuong tren sanh chinh
        # Dinh danh chung: Nut dong hinh tron cam chu X vang tai goc tren ben phai (931, 29)
        # =====================================================================
        has_shop_kho = False
        shop_kho_triggers = [
            "btn_dong_x_cam",
            "header_tai_nguyen",
            "header_ngan_phieu",
            "title_ngan_phieu",
            "header_bai_mien_chien",
            "title_bai_mien_chien",
            "tab_tien_selected",
            "tab_luong_thao_selected",
            "tab_bao_chau_selected"
        ]

        for trig in shop_kho_triggers:
            if trig in self._templates_cache:
                tpl, _ = self._templates_cache[trig]
                # Rieng nut X cam kiem tra threshold 0.80
                th = 0.80 if trig == "btn_dong_x_cam" else 0.75
                pt = self.actions.smart_click.match_template(tpl, threshold=th, frame=frame)
                if pt:
                    has_shop_kho = True
                    break

        if has_shop_kho or self._has_text_on_screen(["ngân phiếu", "bài miễn chiến", "tài nguyên", "lương thảo", "bảo châu", "túi vàng", "túi lúa", "túi bảo châu"]):
            LOGGER.info("[DC3Q][Event] >>> PHAT HIEN SU KIEN: Màn hình 'Cửa hàng / Kho tài nguyên / Ngân phiếu / Miễn chiến'")
            LOGGER.info("[DC3Q][Event] [QUY TAC] TUYET DOI KHONG MUA/DUNG BAT KY VAT PHAM NAO -> Bam nut dong (X) cam tai (931, 29) de quay ve man hinh chinh ngay lap tuc!")

            # 1. Tim nut dong tron cam X qua template matching
            closed = False
            if "btn_dong_x_cam" in self._templates_cache:
                tpl, _ = self._templates_cache["btn_dong_x_cam"]
                pt = self.actions.smart_click.match_template(tpl, threshold=0.75, frame=frame)
                if pt:
                    LOGGER.info(f"[DC3Q][Event] Da match template nut dong X cam tai {pt}")
                    self.actions.human_tap(*pt)
                    closed = True

            # 2. Fallback toa do do dac chuan 100% tren 960x540
            if not closed:
                LOGGER.info("[DC3Q][Physical] Cham vat ly toa do chuan nut dong X cam tai (931, 29)...")
                self.actions.human_tap(931, 29)

            time.sleep(1.2)

            # 3. Kiem tra xac nhan da thoat ve sanh chua (neu con ton tai thi bam lai nut dong tren UI)
            new_frame = self.actions.get_screenshot()
            if new_frame is not None and "btn_dong_x_cam" in self._templates_cache:
                tpl, _ = self._templates_cache["btn_dong_x_cam"]
                if self.actions.smart_click.match_template(tpl, threshold=0.80, frame=new_frame):
                    LOGGER.warning("[DC3Q][Event] Man hinh chua dong, thu cham lai nut dong X tren UI...")
                    if not self.actions.click_text("đóng"):
                        self.actions.human_tap(931, 29)
                    time.sleep(1.0)

            return True

        # =====================================================================
        # 2. SU KIEN: "Chua Cong con do chu?" (chuacongcondochu)
        # =====================================================================
        has_chuacong = False
        chuacong_triggers = [
            "header_chua_cong_con_do_chu",
            "btn_ve_lanh_dia",
            "screen_text_popup_chuacongcondochu",
            "screen_text_velanhdia",
            "screen_button_velanhdia"
        ]

        for trig in chuacong_triggers:
            if trig in self._templates_cache:
                tpl, _ = self._templates_cache[trig]
                pt = self.actions.smart_click.match_template(tpl, threshold=0.78, frame=frame)
                if pt:
                    has_chuacong = True
                    break

        if has_chuacong or self._has_text_on_screen(["chúa công còn đó chứ"]):
            LOGGER.info("[DC3Q][Event] >>> PHAT HIEN SU KIEN NGAU NHIEN: 'Chúa Công còn đó chứ?'")
            # Tim nut bấm 'Về lãnh địa'
            for btn_key in ["btn_ve_lanh_dia", "screen_button_velanhdia", "screen_dong_popup_chuacongcondochu"]:
                if btn_key in self._templates_cache:
                    tpl, _ = self._templates_cache[btn_key]
                    pt = self.actions.smart_click.match_template(tpl, threshold=0.70, frame=frame)
                    if pt:
                        LOGGER.info(f"[DC3Q][Event] Bấm nút 'Về lãnh địa' tai toa do: {pt}")
                        self.actions.human_tap(*pt)
                        time.sleep(1.5)
                        return True

            if self.actions.click_text("về lãnh địa") or self.actions.click_text("ve lanh dia"):
                LOGGER.info("[DC3Q][Event] Da bam 'Về lãnh địa' qua Text Click.")
                time.sleep(1.5)
                return True

            LOGGER.info("[DC3Q][Event] Cham vat ly toa do fallback nut 'Về lãnh địa' tai (480, 360)...")
            self.actions.human_tap(480, 360)
            time.sleep(1.5)
            return True

        # =====================================================================
        # 2. SU KIEN: "Thoát game" ("Quốc gia còn chuyện đại sự đang chờ...")
        # =====================================================================
        has_thoatgame = False
        thoatgame_triggers = [
            "header_thoat_game",
            "full_popup_thoat_game",
            "btn_huy"
        ]

        for trig in thoatgame_triggers:
            if trig in self._templates_cache:
                tpl, _ = self._templates_cache[trig]
                pt = self.actions.smart_click.match_template(tpl, threshold=0.72, frame=frame)
                if pt:
                    has_thoatgame = True
                    break

        if has_thoatgame or self._has_text_on_screen(["chuyện đại sự đang chờ", "thoát game"]):
            LOGGER.info("[DC3Q][Event] >>> PHAT HIEN SU KIEN: Popup 'Thoát game' ('Quốc gia còn chuyện đại sự đang chờ')")
            
            if exit_game_action == "confirm":
                # Nguoi dung muon thoat game de mo lai giu nguyen tai khoan cu -> Chon XAC NHAN
                LOGGER.info("[DC3Q][Event] Yeu cau chu dong thoat game -> Bam nut 'XAC NHAN' (585, 360)...")
                if "btn_xac_nhan" in self._templates_cache:
                    tpl, _ = self._templates_cache["btn_xac_nhan"]
                    pt = self.actions.smart_click.match_template(tpl, threshold=0.70, frame=frame)
                    if pt:
                        self.actions.human_tap(*pt)
                        time.sleep(2.0)
                        return True
                self.actions.human_tap(585, 360)
                time.sleep(2.0)
                return True
            else:
                # Xuat hien ngau nhien -> Chon HUY de o lai game tiep tuc luong bot
                LOGGER.info("[DC3Q][Event] Su kien ngau nhien -> Bam nut 'HUY' (375, 360) de o lai game tiep tuc chay...")
                if "btn_huy" in self._templates_cache:
                    tpl, _ = self._templates_cache["btn_huy"]
                    pt = self.actions.smart_click.match_template(tpl, threshold=0.70, frame=frame)
                    if pt:
                        LOGGER.info(f"[DC3Q][Event] Da match template nut 'Huy' tai {pt}")
                        self.actions.human_tap(*pt)
                        time.sleep(1.5)
                        return True
                if self.actions.click_text("hủy") or self.actions.click_text("huy"):
                    LOGGER.info("[DC3Q][Event] Da click 'Hủy' qua Text.")
                    time.sleep(1.5)
                    return True
                # Fallback toa do nut Huy ben trai
                self.actions.human_tap(375, 360)
                time.sleep(1.5)
                return True

        # =====================================================================
        # 3. SU KIEN NGAU NHIEN KHI DANG NHAP: "Cập nhật thông tin cá nhân"
        # =====================================================================
        has_capnhat = False
        capnhat_triggers = [
            "header_cap_nhat_thong_tin",
            "title_cap_nhat_thong_tin",
            "popup_cap_nhat_thong_tin",
            "btn_x_dong"
        ]

        for trig in capnhat_triggers:
            if trig in self._templates_cache:
                tpl, _ = self._templates_cache[trig]
                pt = self.actions.smart_click.match_template(tpl, threshold=0.72, frame=frame)
                if pt:
                    has_capnhat = True
                    break

        if has_capnhat or self._has_text_on_screen(["cập nhật thông tin cá nhân", "theo quy định hiện hành"]):
            LOGGER.info("[DC3Q][Event] >>> PHAT HIEN SU KIEN NGAU NHIEN: Popup 'Cập nhật thông tin cá nhân'")
            LOGGER.info("[DC3Q][Event] Tien hanh bam nut 'X' de tiep tuc dang nhap vao man hinh chinh...")

            # 1. Tim nut X qua template matching
            if "btn_x_dong" in self._templates_cache:
                tpl, _ = self._templates_cache["btn_x_dong"]
                pt = self.actions.smart_click.match_template(tpl, threshold=0.70, frame=frame)
                if pt:
                    LOGGER.info(f"[DC3Q][Event] Da match template nut 'X' tai {pt}")
                    self.actions.human_tap(*pt)
                    time.sleep(1.5)
                    return True

            # 2. Fallback toa do chuan xac do dac 100% tren 960x540
            LOGGER.info("[DC3Q][Physical] Cham vat ly toa do chuan nut 'X' tai (788, 193)...")
            self.actions.human_tap(788, 193)
            time.sleep(1.5)
            return True

        # =====================================================================
        # 5. SU KIEN: "Dich quan tap kich" (dichquantapkich)
        # =====================================================================
        has_dichquan = False
        dichquan_triggers = [
            "screen_popup_dichquantapkich",
            "screen_text_popup_dichquantapkich",
            "screen_dong_popup_dichquantapkich"
        ]

        for trig in dichquan_triggers:
            if trig in self._templates_cache:
                tpl, _ = self._templates_cache[trig]
                pt = self.actions.smart_click.match_template(tpl, threshold=0.70, frame=frame)
                if pt:
                    has_dichquan = True
                    break

        if has_dichquan or self._has_text_on_screen(["địch quân tập kích", "tập kích"]):
            LOGGER.info("[DC3Q][Event] >>> PHAT HIEN SU KIEN: 'Địch quân tập kích!'")
            if "screen_dong_popup_dichquantapkich" in self._templates_cache:
                tpl, _ = self._templates_cache["screen_dong_popup_dichquantapkich"]
                pt = self.actions.smart_click.match_template(tpl, threshold=0.68, frame=frame)
                if pt:
                    LOGGER.info(f"[DC3Q][Event] Bấm đóng popup địch quân tập kích tại: {pt}")
                    self.actions.human_tap(*pt)
                    time.sleep(1.5)
                    return True

            for kw in ["đóng", "xác nhận", "bỏ qua"]:
                if self.actions.click_text(kw):
                    LOGGER.info(f"[DC3Q][Event] Da dong tap kich qua text: '{kw}'")
                    time.sleep(1.5)
                    return True

            self.actions.human_tap(900, 50)
            return True

        # =====================================================================
        # 6. SU KIEN: "Hồi quy / Quay lại" (Nguoi choi cu tro lai / Event Returnee)
        # =====================================================================
        if self._has_text_on_screen(["hồi quy", "chào mừng chúa công trở lại", "chúa công trở lại", "quà hồi quy", "tái xuất"]):
            LOGGER.info("[DC3Q][Event] >>> PHAT HIEN SU KIEN: 'Hồi quy / Quay lại'")
            for btn_kw in ["nhận", "xác nhận", "đóng", "bỏ qua"]:
                if self.actions.click_text(btn_kw):
                    LOGGER.info(f"[DC3Q][Event] Da bam '{btn_kw}' tren popup Hoi quy.")
                    time.sleep(1.5)
                    return True
            self.actions.human_tap(788, 193)
            time.sleep(1.0)
            return True

        # =====================================================================
        # 7. SU KIEN: "Ngày lễ vui vẻ" (Holiday Event Popup)
        # =====================================================================
        if self._has_text_on_screen(["ngày lễ vui vẻ", "chúc mừng ngày lễ", "hoạt động ngày lễ", "ngay le vui ve"]):
            LOGGER.info("[DC3Q][Event] >>> PHAT HIEN SU KIEN: 'Ngày lễ vui vẻ'")
            for btn_kw in ["đóng", "xác nhận", "nhận", "bỏ qua"]:
                if self.actions.click_text(btn_kw):
                    LOGGER.info(f"[DC3Q][Event] Da dong popup Ngay le vui ve: '{btn_kw}'")
                    time.sleep(1.5)
                    return True
            self.actions.human_tap(900, 50)
            return True

        # =====================================================================
        # 8. SU KIEN: "Bao lì xì đỏ" (Red Envelope / Li xi sanh)
        # =====================================================================
        if self._has_text_on_screen(["bao lì xì", "lì xì", "mở lì xì", "nhận lì xì"]):
            LOGGER.info("[DC3Q][Event] >>> PHAT HIEN SU KIEN: 'Bao lì xì đỏ'")
            for btn_kw in ["mở", "nhận", "xác nhận", "đóng"]:
                if self.actions.click_text(btn_kw):
                    LOGGER.info(f"[DC3Q][Event] Da tuong tac Bao li xi: '{btn_kw}'")
                    time.sleep(1.5)
                    return True
            self.actions.human_tap(480, 360) # Tap giua man hinh mo bao li xi
            time.sleep(1.5)
            if not self.actions.click_text("đóng"):
                self.actions.human_tap(900, 50)
            return True

        # =====================================================================
        # 9. SU KIEN: "Kho báu bí mật" (Secret Treasury / Mat kho)
        # =====================================================================
        if self._has_text_on_screen(["kho báu bí mật", "mật kho", "kho báu", "tàng bảo"]):
            LOGGER.info("[DC3Q][Event] >>> PHAT HIEN SU KIEN: 'Kho báu bí mật'")
            for btn_kw in ["đóng", "rời khỏi", "xác nhận"]:
                if self.actions.click_text(btn_kw):
                    LOGGER.info(f"[DC3Q][Event] Da thoat Kho bau bi mat: '{btn_kw}'")
                    time.sleep(1.5)
                    return True
            self.actions.human_tap(931, 29) # Dong goc phai
            time.sleep(1.0)
            return True

        # =====================================================================
        # 10. SU KIEN: "Cập nhật phiên bản" ("Chúa công, có bản mới, hãy thoát ra tải lại")
        # =====================================================================
        has_update = False
        update_triggers = [
            "title_cap_nhat_phien_ban",
            "popup_cap_nhat_phien_ban"
        ]

        for trig in update_triggers:
            if trig in self._templates_cache:
                tpl, _ = self._templates_cache[trig]
                pt = self.actions.smart_click.match_template(tpl, threshold=0.75, frame=frame)
                if pt:
                    has_update = True
                    break

        if has_update or self._has_text_on_screen(["cập nhật phiên bản", "có bản mới", "thoát ra tải lại", "cap nhat phien ban"]):
            LOGGER.warning("[DC3Q][Event] >>> PHAT HIEN SU KIEN: Popup 'Cập nhật phiên bản' (Game co ban moi can cap nhat)!")
            LOGGER.info("[DC3Q][Event] Tien hanh bam nut 'Xac nhan' de dong thong bao...")

            # 1. Tim nut Xac nhan tren popup
            if "btn_xac_nhan_cap_nhat" in self._templates_cache:
                tpl, _ = self._templates_cache["btn_xac_nhan_cap_nhat"]
                pt = self.actions.smart_click.match_template(tpl, threshold=0.70, frame=frame)
                if pt:
                    LOGGER.info(f"[DC3Q][Event] Da match template nut 'Xac nhan' tai {pt}")
                    self.actions.human_tap(*pt)
                    time.sleep(2.0)
                    return True

            for kw in ["xác nhận", "xac nhan"]:
                if self.actions.click_text(kw):
                    LOGGER.info(f"[DC3Q][Event] Da bam 'Xac nhan' qua Text.")
                    time.sleep(2.0)
                    return True

            # Fallback toa do tam nut Xac nhan o giua phia duoi popup (480, 325)
            LOGGER.info("[DC3Q][Physical] Cham toa do fallback nut 'Xac nhan' tai (480, 325)...")
            self.actions.human_tap(480, 325)
            time.sleep(2.0)
            return True

        # =====================================================================
        # 4. SU KIEN: Lỗi mạng / Tải file thất bại (config.json)
        # =====================================================================
        has_loi_mang = False
        for trig in ["title_loi_mang", "popup_loi_mang"]:
            if trig in self._templates_cache:
                tpl, _ = self._templates_cache[trig]
                pt = self.actions.smart_click.match_template(tpl, threshold=0.72, frame=frame)
                if pt:
                    has_loi_mang = True
                    break

        if has_loi_mang or self._has_text_on_screen(["lỗi mạng", "tải file thất bại", "hãy kiểm tra lại mạng", "config.json"]):
            LOGGER.warning("[DC3Q][Event] >>> PHAT HIEN SU KIEN NGAU NHIEN: Popup 'Lỗi mạng / Tải file thất bại (config.json)'!")
            for btn_key in ["btn_xac_nhan_loi_mang", "text_xac_nhan"]:
                if btn_key in self._templates_cache:
                    tpl, _ = self._templates_cache[btn_key]
                    pt = self.actions.smart_click.match_template(tpl, threshold=0.70, frame=frame)
                    if pt:
                        LOGGER.info(f"[DC3Q][Event] Match nut 'Xác nhận' tai {pt}")
                        self.actions.human_tap(*pt)
                        time.sleep(2.5)
                        return True

            for kw in ["xác nhận", "xac nhan"]:
                if self.actions.click_text(kw):
                    LOGGER.info(f"[DC3Q][Event] Da bam '{kw}' loi mang qua text.")
                    time.sleep(2.5)
                    return True

            LOGGER.info("[DC3Q][Event] Cham vat ly toa do fallback nut 'Xac nhan' loi mang tai (480, 310)...")
            self.actions.human_tap(480, 310)
            time.sleep(2.5)
            return True

        # =====================================================================
        # 4. SU KIEN: Mat ket noi / Disconnect / Reconnect
        # =====================================================================
        disconnect_keywords = ["mất kết nối", "kết nối lại", "đăng nhập lại", "kết nối máy chủ thất bại"]
        if self._has_text_on_screen(disconnect_keywords):
            LOGGER.warning("[DC3Q][Event] >>> PHAT HIEN SU KIEN: Mất kết nối mạng / Reconnect!")
            for btn_kw in ["xác nhận", "thử lại", "kết nối lại", "đồng ý"]:
                if self.actions.click_text(btn_kw):
                    LOGGER.info(f"[DC3Q][Event] Da bam nut phuc hoi mang: '{btn_kw}'")
                    time.sleep(3.0)
                    return True

        # =====================================================================
        # 12. SU KIEN NGAU NHIEN: Popup "Tiến giai lệnh bài" (Tam Quốc Lệnh / Battle Pass Promo)
        # =====================================================================
        has_tiengiai = False
        tiengiai_triggers = [
            "title_tiengiailenhbai",
            "header_tiengiailenhbai",
            "screen_tql_title_tiengiailenh"
        ]
        for trig in tiengiai_triggers:
            if trig in self._templates_cache:
                tpl, _ = self._templates_cache[trig]
                pt = self.actions.smart_click.match_template(tpl, threshold=0.72, frame=frame)
                if pt:
                    has_tiengiai = True
                    break

        if has_tiengiai or self._has_text_on_screen(["tiến giai lệnh bài", "thưởng cực nhiều", "phúc lợi thần bí", "tiến giai lệnh bài sẽ mở"]):
            LOGGER.info("[DC3Q][Event] >>> PHAT HIEN SU KIEN NGAU NHIEN: Popup 'Tiến giai lệnh bài'!")
            LOGGER.info("[DC3Q][Event] Tien hanh bam nut dong [X] cam de dong popup...")

            # 1. Thu match template nut X tren popup
            for btn_trig in ["btn_dong_x_tiengiailenhbai", "screen_tql_button_dong_tiengiailenh"]:
                if btn_trig in self._templates_cache:
                    tpl, _ = self._templates_cache[btn_trig]
                    pt = self.actions.smart_click.match_template(tpl, threshold=0.70, frame=frame)
                    if pt:
                        LOGGER.info(f"[DC3Q][Event] Da match template nut dong [X] tai {pt}")
                        self.actions.human_tap(*pt)
                        time.sleep(1.2)
                        return True

            # 2. Thu click text dong
            if self.actions.click_text("đóng"):
                time.sleep(1.2)
                return True

            # 3. Fallback toa do nut X goc tren ben phai cua popup (751, 143) tren frame 960x540
            LOGGER.info("[DC3Q][Event] Cham toa do fallback nut [X] tai (751, 143)...")
            self.actions.human_tap(751, 143)
            time.sleep(1.2)
            return True

        return False

    def _has_text_on_screen(self, keywords: list) -> bool:
        """Trong game DC3Q (OpenGL), UI Automator dump khong co text hierarchy va gay treo 15-30s. Bo qua de tang toc toi da."""
        return False


def run(actions, frame=None, exit_game_action: str = "cancel", ignore_profile_popup: bool = False) -> bool:
    """
    Ham khoi chay danh cho dau nao con (dispatcher) goi toi:
    from games.dc3q.app import su_kien_ngau_nhien
    su_kien_ngau_nhien.run(actions, exit_game_action='cancel')
    """
    manager = RandomEventManager(actions)
    return manager.handle(frame=frame, exit_game_action=exit_game_action, ignore_profile_popup=ignore_profile_popup)


class RandomEventWatcher:
    """
    Luong giam sat su kien ngau nhien chay ngam doc lap (Background Daemon Thread).
    Dac diem:
    - Chay song song voi luong chinh cua bot (Dang nhap, TQL, Dang xuat).
    - Tu dong quet va thao tac xu ly su kien ngau nhien bat ky luc nao khi no xuat hien tren man hinh.
    - Co che Pause / Resume an toan khi luong chinh can thuc hien cac tac vu nhay cam (nhap phim ao).
    - Dong bo hoa an toan da luong (Thread-safe) voi lock chia se.
    """
    def __init__(self, actions, check_interval: float = 1.5, action_lock: threading.Lock = None):
        self.actions = actions
        self.check_interval = check_interval
        self.action_lock = action_lock or threading.Lock()
        self.manager = RandomEventManager(actions)

        self._thread = None
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.set()  # Mac dinh la running (khong pause)
        self.is_handling = False

    def start(self):
        """Khoi dong luong giam sat ngam"""
        if self._thread is not None and self._thread.is_alive():
            LOGGER.info("[SKNN-WATCHER] Watcher da dang hoat dong.")
            return

        self._stop_event.clear()
        self._pause_event.set()
        self._thread = threading.Thread(target=self._monitor_loop, name="DC3Q_SKNN_Watcher", daemon=True)
        self._thread.start()
        LOGGER.info("[SKNN-WATCHER] >>> LUONG SU KIEN NGAU NHIEN DA KHOI DONG THANH CONG!")

    def stop(self):
        """Dung luong giam sat"""
        self._stop_event.set()
        self._pause_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        LOGGER.info("[SKNN-WATCHER] Luong su kien ngau nhien da ket thuc.")

    def pause(self):
        """Tam dung quet (khi luong chinh can nhap lieu form dang nhap)"""
        self._pause_event.clear()
        LOGGER.debug("[SKNN-WATCHER] Tam dung giam sat.")

    def resume(self):
        """Tiep tuc quet sau khi luong chinh hoan tat thao tac nhay cam"""
        self._pause_event.set()
        LOGGER.debug("[SKNN-WATCHER] Tiep tuc giam sat.")

    def _monitor_loop(self):
        LOGGER.info("[SKNN-WATCHER] Bat dau vong lap giam sat ngam...")
        while not self._stop_event.is_set():
            # Cho neu dang bi pause
            if not self._pause_event.is_set():
                time.sleep(0.5)
                continue

            try:
                # Kiem tra focus xem co phai form dang nhap AuthenActivity khong
                focus = ""
                try:
                    focus = self.actions.adb.shell(self.actions.device, "dumpsys window | grep -E 'mCurrentFocus'").strip()
                except Exception:
                    pass

                # Khong can thiep khi dang o man hinh AuthenActivity de tranh pha form dang nhap
                if "AuthenActivity" in focus:
                    time.sleep(self.check_interval)
                    continue

                # Kiem tra xem game co dang chay o foreground khong
                if "com.daichien.mobile" not in focus and "com.vplay.dc3q" not in focus:
                    time.sleep(self.check_interval)
                    continue

                # Thuc hien quet va xu ly su kien ngau nhien bang cach su dung lock
                # Neu lock dang ban (luong chinh dang thao tac tap/swipe), watcher se thu o nhip sau
                acquired = self.action_lock.acquire(blocking=False)
                if acquired:
                    try:
                        self.is_handling = True
                        handled = self.manager.handle(frame=None, exit_game_action="cancel")
                        self.is_handling = False
                        if handled:
                            LOGGER.info("[SKNN-WATCHER] >>> PHAT HIEN VA DA THAO TAC XU LY SU KIEN NGAU NHIEN NGAY LAP TUC!")
                            time.sleep(1.0)
                    finally:
                        self.action_lock.release()

            except Exception as e:
                LOGGER.debug(f"[SKNN-WATCHER] Ngoai le trong vong lap giam sat: {e}")
                self.is_handling = False

            time.sleep(self.check_interval)

