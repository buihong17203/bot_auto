"""
Module Account Manager: Quan ly danh sach tai khoan (accounts.csv) va tien do thuc thi (runtime.csv).
Ho tro chay xoay vong tai khoan (Account Rotation) tu dong.
"""

import csv
import os
import time
from dataclasses import dataclass
from threading import Lock

@dataclass
class Account:
    id: str
    username: str
    password: str
    server: str = "1"
    extra: dict = None

class AccountManager:
    def __init__(self, accounts_file: str, runtime_file: str = None):
        self.accounts_file = accounts_file
        self.runtime_file = runtime_file or accounts_file.replace(".csv", "_runtime.csv")
        self.accounts: list[Account] = []
        self._lock = Lock()
        self.load_accounts()

    def load_accounts(self) -> list[Account]:
        """Doc file accounts.csv"""
        if not os.path.exists(self.accounts_file):
            return []

        loaded = []
        with open(self.accounts_file, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                acc_id = row.get("id") or str(i + 1)
                user = row.get("username") or row.get("user") or ""
                pwd = row.get("password") or row.get("pass") or ""
                server = row.get("server") or "1"
                loaded.append(Account(id=acc_id, username=user, password=pwd, server=server, extra=row))
        self.accounts = loaded
        return self.accounts

    def get_runtime_status(self) -> dict[str, dict]:
        """Doc trang thai tien do tu runtime.csv"""
        if not os.path.exists(self.runtime_file):
            return {}

        status_map = {}
        with open(self.runtime_file, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                status_map[row["id"]] = row
        return status_map

    def get_next_available_account(self) -> Account | None:
        """Lay tai khoan tiep theo chua hoan thanh (chua co status DONE hoac ERROR)"""
        with self._lock:
            runtime = self.get_runtime_status()
            for acc in self.accounts:
                state = runtime.get(acc.id, {})
                status = state.get("status", "READY")
                attempts = int(state.get("attempts", 0))

                if status == "DONE":
                    continue
                if status == "ERROR" and attempts >= 3:
                    continue
                return acc
            return None

    def update_account_status(self, account_id: str, status: str, last_task: str = "", note: str = ""):
        """Cap nhat trang thai cua tai khoan vao runtime.csv"""
        with self._lock:
            runtime = self.get_runtime_status()
            current = runtime.get(account_id, {
                "id": account_id,
                "status": "READY",
                "attempts": "0",
                "last_task": "",
                "timestamp": ""
            })

            attempts = int(current.get("attempts", 0)) + (1 if status in ("RUNNING", "ERROR") else 0)
            current["status"] = status
            current["attempts"] = str(attempts)
            current["last_task"] = last_task
            current["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
            if note:
                current["note"] = note
            runtime[account_id] = current

            # Ghi lai file runtime.csv
            fieldnames = ["id", "status", "attempts", "last_task", "timestamp", "note"]
            with open(self.runtime_file, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
                writer.writeheader()
                for row in runtime.values():
                    writer.writerow(row)
