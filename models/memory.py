"""
Module Memory: Can thiep RAM, doc ghi offset, quét signature AOB va Win32 API du phong.
Tuong thich tai lieu: TOOLS_LIBS_FUNCTIONS.md (Phan 2)
"""

import ctypes
from ctypes import wintypes
import pymem
import pymem.process
import pymem.pattern

# Win32 Constants
PROCESS_ALL_ACCESS = 0x1F0FFF
MEM_COMMIT = 0x1000
PAGE_READWRITE = 0x04
PAGE_EXECUTE_READWRITE = 0x40

kernel32 = ctypes.windll.kernel32

class MemoryManager:
    def __init__(self, process_name: str = None, pid: int = None):
        self.process_name = process_name
        self.pid = pid
        self.pm = None
        self.process_handle = None

        if process_name:
            self.attach_by_name(process_name)
        elif pid:
            self.attach_by_pid(pid)

    def attach_by_name(self, process_name: str) -> bool:
        """Dinh kem vao tien trinh theo ten (vi du: dnplayer.exe, HD-Player.exe)"""
        try:
            self.process_name = process_name
            self.pm = pymem.Pymem(process_name)
            self.process_handle = self.pm.process_handle
            self.pid = self.pm.process_id
            return True
        except Exception as e:
            # Fallback thu mo bang Win32 API
            return False

    def attach_by_pid(self, pid: int) -> bool:
        """Mo tien trinh bang PID truc tiep qua Win32 API fallback"""
        try:
            self.pid = pid
            self.process_handle = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
            return bool(self.process_handle)
        except Exception:
            return False

    def get_module(self, module_name: str):
        """Lay module thong qua ten (vi du: UnityPlayer.dll, libmain.so)"""
        if self.pm:
            return pymem.process.module_from_name(self.process_handle, module_name)
        return None

    def get_base_address(self, module_name: str = None) -> int:
        """Lay Base Address cua Module hoac main process"""
        if self.pm:
            if module_name:
                mod = self.get_module(module_name)
                return mod.lpBaseOfDll if mod else 0
            return self.pm.base_address
        return 0

    def pattern_scan(self, pattern: bytes, module_name: str = None, return_multiple: bool = False):
        """Quet signature AOB tren module"""
        if not self.pm:
            return None
        mod = self.get_module(module_name) if module_name else self.pm.process_base
        if not mod:
            return None
        return pymem.pattern.pattern_scan_module(self.process_handle, mod, pattern, return_multiple=return_multiple)

    def read_int(self, address: int) -> int:
        """Doc gia tri so nguyen (4 bytes) tu RAM"""
        if self.pm:
            return self.pm.read_int(address)
        # Win32 fallback
        val = ctypes.c_int32()
        bytes_read = ctypes.c_size_t()
        kernel32.ReadProcessMemory(self.process_handle, ctypes.c_void_p(address), ctypes.byref(val), ctypes.sizeof(val), ctypes.byref(bytes_read))
        return val.value

    def read_float(self, address: int) -> float:
        """Doc gia tri so thuc (float 4 bytes) tu RAM"""
        if self.pm:
            return self.pm.read_float(address)
        val = ctypes.c_float()
        bytes_read = ctypes.c_size_t()
        kernel32.ReadProcessMemory(self.process_handle, ctypes.c_void_p(address), ctypes.byref(val), ctypes.sizeof(val), ctypes.byref(bytes_read))
        return val.value

    def read_bytes(self, address: int, max_bytes: int) -> bytes:
        """Doc mang byte tu RAM"""
        if self.pm:
            return self.pm.read_bytes(address, max_bytes)
        buf = ctypes.create_string_buffer(max_bytes)
        bytes_read = ctypes.c_size_t()
        kernel32.ReadProcessMemory(self.process_handle, ctypes.c_void_p(address), buf, max_bytes, ctypes.byref(bytes_read))
        return buf.raw

    def write_int(self, address: int, value: int):
        """Ghi so nguyen vao RAM"""
        if self.pm:
            return self.pm.write_int(address, value)
        val = ctypes.c_int32(value)
        bytes_written = ctypes.c_size_t()
        return kernel32.WriteProcessMemory(self.process_handle, ctypes.c_void_p(address), ctypes.byref(val), ctypes.sizeof(val), ctypes.byref(bytes_written))

    def write_bytes(self, address: int, value: bytes):
        """Ghi mang byte hoac ghi NOP (0x90) vao RAM"""
        if self.pm:
            return self.pm.write_bytes(address, value, len(value))
        bytes_written = ctypes.c_size_t()
        return kernel32.WriteProcessMemory(self.process_handle, ctypes.c_void_p(address), value, len(value), ctypes.byref(bytes_written))

    def close(self):
        """Dong handle tien trinh"""
        if self.process_handle and not self.pm:
            kernel32.CloseHandle(self.process_handle)
            self.process_handle = None
        self.pm = None
