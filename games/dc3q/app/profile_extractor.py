"""
Module Profile Extractor - Trich xuat thong tin tai khoan DC3Q qua RAM Frame.
Vi tri: games/dc3q/app/profile_extractor.py

Nhiem vu:
1. Khi dang o man hinh 'Thong tin cua toi' (Thong tin ca nhan), doc Framebuffer truc tiep tu RAM.
2. Nhan dien va trich xuat CHINH XAC:
   - UID (Ma dinh danh nguoi choi, vi du: 14152000, 14151294)
   - Cap (Level nhan vat, vi du: 56, 122)
   - Ten nhan vat trong game (vi du: ((OvO) - V, ((OvO)-Dragon)
   * Tuyet doi gioi han toa do vung thong tin ca nhan ben trai (x: 145 -> 380, y: 70 -> 160).
   * Khong bao gio doc nham vung 'Chien cong vinh du / Ba Uy' o ben phai (x >= 400).
3. Tu dong cap nhat cac truong tren vao file accounts.csv theo dung tai khoan dang chay.
"""

import os
import csv
import re
import logging
import cv2
import numpy as np

LOGGER = logging.getLogger("DC3Q_ProfileExtractor")

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_CSV_PATH = os.path.abspath(os.path.join(CURRENT_DIR, "..", "data", "accounts", "accounts.csv"))

_READER_INSTANCE = None

def get_ocr_reader():
    """Khoi tao Reader singleton de tranh load lai model lam ton thoi gian"""
    global _READER_INSTANCE
    if _READER_INSTANCE is None:
        try:
            import easyocr
            LOGGER.info("[DC3Q/Profile] Dang khoi tao EasyOCR Reader...")
            _READER_INSTANCE = easyocr.Reader(['vi', 'en'], gpu=False, verbose=False)
            LOGGER.info("[DC3Q/Profile] Khoi tao EasyOCR thanh cong!")
        except Exception as e:
            LOGGER.error(f"[DC3Q/Profile] Khong the khoi tao EasyOCR: {e}")
            _READER_INSTANCE = None
    return _READER_INSTANCE


def extract_profile_from_frame(frame: np.ndarray) -> dict:
    """
    Trich xuat UID, Cap do va Ten nhan vat tu khung hinh RAM man hinh Thong tin ca nhan.
    Gioi han toa do chinh xac vao khung ho so ca nhan ben trai, tranh vung Chien cong ben phai.
    """
    if frame is None:
        return {"uid": "", "level": "", "name": ""}

    reader = get_ocr_reader()
    if reader is None:
        return {"uid": "", "level": "", "name": ""}

    # Chuan hoa frame ve kich thuoc chuan 960x540 neu can
    h, w = frame.shape[:2]
    if w != 960 or h != 540:
        frame_std = cv2.resize(frame, (960, 540))
    else:
        frame_std = frame

    uid = ""
    level = ""
    name = ""

    # 1. CROP VUNG UID: x: 150 -> 320, y: 75 -> 115 (dong chua 'ID: 14152000')
    crop_uid = frame_std[75:115, 150:320]
    try:
        res_uid = reader.readtext(crop_uid)
        for bbox, text, prob in res_uid:
            digits = re.findall(r'\b\d{7,10}\b', text)
            if digits:
                uid = digits[0]
                break
            # Fallback tim tat ca so co tu 6 chu so
            all_digits = re.findall(r'\d+', text)
            combined = "".join(all_digits)
            if len(combined) >= 6:
                uid = combined
                break
    except Exception as e:
        LOGGER.warning(f"[DC3Q/Profile] Loi OCR vung UID: {e}")

    # 2. CROP VUNG LEVEL: x: 160 -> 220, y: 110 -> 148 (huy hieu 'Lv 56')
    crop_lv = frame_std[110:148, 160:220]
    try:
        res_lv = reader.readtext(crop_lv)
        for bbox, text, prob in res_lv:
            m = re.search(r'Lv[,\.]?\s*(\d+)', text, re.I)
            if m:
                level = m.group(1)
                break
            nums = re.findall(r'\d+', text)
            if nums:
                level = nums[0]
                break
    except Exception as e:
        LOGGER.warning(f"[DC3Q/Profile] Loi OCR vung Level: {e}")

    # 3. CROP VUNG TEN NHAN VAT: x: 215 -> 380, y: 110 -> 148 (dong chua '((OvO) - V' canh cay but)
    crop_name = frame_std[110:148, 215:380]
    try:
        res_name = reader.readtext(crop_name)
        valid_name_parts = []
        for bbox, text, prob in res_name:
            t = text.strip()
            # Bo qua chu Lv dinh vao
            t = re.sub(r'Lv[,\.]?\s*\d+', '', t, flags=re.I).strip()
            if t and len(t) >= 2 and prob >= 0.20:
                valid_name_parts.append(t)
        if valid_name_parts:
            name = " ".join(valid_name_parts)
    except Exception as e:
        LOGGER.warning(f"[DC3Q/Profile] Loi OCR vung Name: {e}")

    LOGGER.info(f"[DC3Q/Profile] >>> Ket qua trich xuat chuan tu RAM: Ten='{name}', Cap='{level}', UID='{uid}'")
    return {"uid": uid, "level": level, "name": name}


def update_account_csv(account_username: str, profile_info: dict, csv_path: str = ACCOUNTS_CSV_PATH) -> bool:
    """
    Cap nhat thong tin trich xuat tu RAM vao file accounts.csv theo tai khoan dang chay.
    Dam bao file CSV co dung 9 cot chuan va khong bi thua dau phay hay lech cot.
    """
    if not os.path.exists(csv_path):
        LOGGER.warning(f"[DC3Q/Profile] Khong tim thay file accounts.csv tai: {csv_path}")
        return False

    uid = profile_info.get("uid", "").strip()
    level = profile_info.get("level", "").strip()
    name = profile_info.get("name", "").strip()

    if not any([uid, level, name]):
        LOGGER.warning("[DC3Q/Profile] Khong co thong tin profile de cap nhat vao accounts.csv.")
        return False

    standard_headers = ["stt", "tk", "mk", "tên acc", "cấp acc", "uid", "cấp nhà chính", "chức trong quân đoàn", "điểm danh"]
    rows = []
    updated = False

    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            clean_row = {}
            for col in standard_headers:
                clean_row[col] = (row.get(col) or "").strip()

            tk_val = clean_row.get("tk", "")
            if tk_val.lower() == account_username.strip().lower():
                if name:
                    clean_row["tên acc"] = name
                if level:
                    clean_row["cấp acc"] = level
                if uid:
                    clean_row["uid"] = uid
                updated = True
                LOGGER.info(f"[DC3Q/Profile] >>> Da cap nhat tai khoan '{tk_val}': Ten='{clean_row['tên acc']}', Cap='{clean_row['cấp acc']}', UID='{clean_row['uid']}'")
            rows.append(clean_row)

    if updated:
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=standard_headers)
            writer.writeheader()
            writer.writerows(rows)
        LOGGER.info(f"[DC3Q/Profile] Ghi thanh cong file accounts.csv!")
        return True
    else:
        LOGGER.warning(f"[DC3Q/Profile] Khong tim thay dong cho tai khoan: '{account_username}' trong {csv_path}")
        return False
