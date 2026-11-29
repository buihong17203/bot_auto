"""
=============================================================================
MODULE HYBRID CONTROLLER: KET HOP DOC BO NHO RAM + YOLO VISION
Vi tri: models/hybrid_controller.py

Kien truc:
1. MemoryFrameCapture:
   - Chup Framebuffer truc tiep tu Device Context (DC) cua RenderWindow (TheRender) trong RAM GPU/DWM.
   - Toc do vuot troi (nhanh gap 6-10 lan so voi ADB screencap qua socket).
   - Xuat truc tiep ra mang NumPy array BGR (540, 960, 3) san sang cho YOLO va OpenCV.

2. MemoryStateWatcher:
   - Dinh kem truc tiep vao tien trinh dnplayer.exe / Ld9BoxHeadless.exe qua Win32 API & Pymem.
   - Giam sat bo nho, xac thuc chuoi trang thai (state signatures) truc tiep trong RAM.

3. HybridEngine:
   - Tich hop RAM Frame Capture + YOLO Object Detection + ADB Gestures.
   - Cung cap ham dieu khien sieu toc cho toan bo cac dau nao game (DC3Q, Quan Nhi Ca, NTA).
=============================================================================
"""

import ctypes
from ctypes import wintypes
import time
import os
import logging
import cv2
import numpy as np
import win32gui
import win32ui

from .memory import MemoryManager
from .vision import YOLODetector

LOGGER = logging.getLogger("HybridController")

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

import ctypes
from ctypes import wintypes
import time
import os
import logging
import threading
import cv2
import numpy as np
import win32gui
import win32ui

from .memory import MemoryManager
from .vision import YOLODetector

LOGGER = logging.getLogger("HybridController")

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

class MemoryFrameCapture:
    """
    Chup Framebuffer truc tiep tu RAM Device Context bang luong ngam Background Grabber.
    Toc do doc frame cho bot la 0.0ms (Instant Buffer), toc do cap nhat RAM la ~20ms (50 FPS).
    """
    def __init__(self, target_title_keyword: str = "LD", width: int = 960, height: int = 540):
        self.width = width
        self.height = height
        self.target_keyword = target_title_keyword
        self.render_hwnd = None
        self.main_hwnd = None
        self.latest_frame = None
        self.running = True
        self._lock = threading.Lock()
        
        # Khoi chay luong grabber ngam doc lap de tach biet GDI va Desktop hook
        self._thread = threading.Thread(target=self._grabber_loop, name="RAM_Frame_Grabber", daemon=True)
        self._thread.start()
        
        # Cho toi da 1.5s de buffer co frame dau tien
        for _ in range(30):
            if self.latest_frame is not None:
                break
            time.sleep(0.05)

    def stop(self):
        """Dung luong doc RAM va giai phong tai nguyen"""
        self.running = False
        if self._thread.is_alive():
            self._thread.join(timeout=1.0)

    def __del__(self):
        self.stop()

    def _grabber_loop(self):
        """Vong lap ngam doc truc tiep tu RAM Device Context lien tuc"""
        # 1. Attach thread sach vao Desktop WinSta0\\Default
        try:
            hwinsta_user = user32.OpenWindowStationW('WinSta0', False, 0x0000037F)
            if hwinsta_user:
                user32.SetProcessWindowStation(hwinsta_user)
                hdesk_user = user32.OpenDesktopW('Default', 0, False, 0x01FF)
                if hdesk_user:
                    user32.SetThreadDesktop(hdesk_user)
        except Exception as e:
            LOGGER.debug(f"[RAM] Attach desktop error: {e}")

        # 2. Tim HWND cua RenderWindow
        found_hwnds = []
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

        def enum_cb(h, _):
            t_buf = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(h, t_buf, 256)
            if self.target_keyword.lower() in t_buf.value.lower():
                rh = user32.FindWindowExW(h, 0, "RenderWindow", "TheRender")
                if not rh:
                    rh = user32.FindWindowExW(h, 0, "RenderWindow", None)
                if rh:
                    found_hwnds.append((h, rh, t_buf.value))
            return True

        user32.EnumWindows(WNDENUMPROC(enum_cb), 0)

        if not found_hwnds:
            LOGGER.warning("[RAM] Khong tim thay cua so RenderWindow cua LDPlayer tren Desktop!")
            return

        self.main_hwnd, self.render_hwnd, title = found_hwnds[0]
        LOGGER.info(f"[RAM] Da gan RenderWindow HWND: {self.render_hwnd} ('{title}')")

        # 3. Khoi tao Cached DC va Bitmap tren RAM
        hwndDC = None
        mfcDC = None
        saveDC = None
        saveBitMap = None
        try:
            hwndDC = win32gui.GetWindowDC(self.render_hwnd)
            mfcDC = win32ui.CreateDCFromHandle(hwndDC)
            saveDC = mfcDC.CreateCompatibleDC()
            saveBitMap = win32ui.CreateBitmap()
            saveBitMap.CreateCompatibleBitmap(mfcDC, self.width, self.height)
            saveDC.SelectObject(saveBitMap)

            # 4. Vong lap cap nhat Framebuffer lien tuc
            while self.running:
                if not user32.IsWindow(self.render_hwnd):
                    break
                try:
                    # PrintWindow PW_RENDERFULLCONTENT = 2
                    user32.PrintWindow(self.render_hwnd, saveDC.GetSafeHdc(), 2)
                    signedIntsArray = saveBitMap.GetBitmapBits(True)
                    img = np.frombuffer(signedIntsArray, dtype='uint8').reshape((self.height, self.width, 4))
                    bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                    
                    with self._lock:
                        self.latest_frame = bgr
                    
                    time.sleep(0.02) # ~50 FPS
                except Exception as e:
                    time.sleep(0.05)

        except Exception as e:
            LOGGER.error(f"[RAM Grabber] Loi trong DC loop: {e}")
        finally:
            try:
                if saveBitMap:
                    win32gui.DeleteObject(saveBitMap.GetHandle())
                if saveDC:
                    saveDC.DeleteDC()
                if mfcDC:
                    mfcDC.DeleteDC()
                if hwndDC and self.render_hwnd:
                    win32gui.ReleaseDC(self.render_hwnd, hwndDC)
            except Exception:
                pass

    def capture_frame(self) -> np.ndarray | None:
        """
        Doc tuc thi frame hien tai tu RAM buffer (0.0ms).
        Tra ve mang NumPy BGR (540, 960, 3) san sang cho YOLO / OpenCV.
        """
        with self._lock:
            if self.latest_frame is not None:
                return self.latest_frame.copy()
        return None


class MemoryStateWatcher:
    """Giam sat trang thai tien trinh qua RAM (Pymem / Win32 API)"""
    def __init__(self, process_name: str = "dnplayer.exe"):
        self.process_name = process_name
        self.mem_mgr = MemoryManager(process_name=process_name)

    def is_attached(self) -> bool:
        return self.mem_mgr.pm is not None or self.mem_mgr.process_handle is not None

    def read_base_bytes(self, size: int = 16) -> bytes:
        if self.is_attached():
            return self.mem_mgr.read_bytes(self.mem_mgr.get_base_address(), size)
        return b""


class HybridEngine:
    """
    Dau nao ket hop Hybrid: RAM Capture + YOLO Vision + ADB Actions
    """
    def __init__(self, adb_actions=None, target_emulator: str = "LD"):
        self.actions = adb_actions
        self.ram_capture = MemoryFrameCapture(target_title_keyword=target_emulator)
        self.ram_watcher = MemoryStateWatcher("dnplayer.exe")
        self.yolo = YOLODetector()
        LOGGER.info(f"[HybridEngine] Khoi tao thanh cong Hybrid RAM + YOLO!")

    def get_screenshot(self) -> np.ndarray | None:
        """
        Uu tien doc Frame truc tiep tu RAM (50ms).
        Neu khong thanh cong, fallback tu dong ve ADB screencap.
        """
        frame = self.ram_capture.capture_frame()
        if frame is not None and frame.mean() > 5.0:
            return frame

        LOGGER.debug("[HybridEngine] Fallback sang ADB screencap...")
        if self.actions:
            return self.actions.get_screenshot()
        return None

    def detect_targets(self, frame: np.ndarray = None) -> list:
        """
        Doc frame tu RAM va suy luan YOLO tuc thi.
        """
        if frame is None:
            frame = self.get_screenshot()
        if frame is None:
            return []

        return self.yolo.detect(frame)

    def find_target_by_yolo(self, class_name: str, threshold: float = 0.45, frame: np.ndarray = None) -> dict | None:
        """
        Tim vi tri vat the bang YOLO tren frame doc tu RAM.
        Tra ve dict chua box, center (cx, cy) de tap vat ly.
        """
        targets = self.detect_targets(frame=frame)
        best_target = None
        max_conf = 0.0

        for t in targets:
            if t['class_name'] == class_name and t['confidence'] >= threshold:
                if t['confidence'] > max_conf:
                    max_conf = t['confidence']
                    best_target = t

        return best_target
