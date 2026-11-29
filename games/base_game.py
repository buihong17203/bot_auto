"""
Base Game Interface: Lop cha truu tuong dinh nghia khung vong doi cho moi tro choi.
Moi game (DC3Q, Quan Nhi Ca, NTA...) se ke thua lop nay.
"""

from abc import ABC, abstractmethod
import time
from models import ADBManager, YOLODetector
from actions import GameActions


class BaseGame(ABC):
    def __init__(self, device=None, config: dict = None):
        self.device = device
        self.config = config if config else {}
        self.package_name = self.config.get('package_name', '')
        self.game_name = self.config.get('name', self.__class__.__name__)
        
        self.adb = ADBManager()
        model_path = self.config.get('model_path')
        if model_path:
            self.detector = YOLODetector(model_path=model_path)
        else:
            self.detector = YOLODetector()
            
        self.actions = GameActions(device=self.device, detector=self.detector, adb_manager=self.adb)

    def log(self, message: str):
        print(f"[{self.game_name} | {getattr(self.device, 'serial', 'DEV')}] {message}", flush=True)

    def start(self, timeout: int = 45) -> bool:
        self.log(f"Dang khoi dong game: {self.package_name}")
        self.actions.open_game(self.package_name)
        time.sleep(5)
        
        dismissed = self.actions.auto_dismiss_popups()
        if dismissed > 0:
            self.log(f"Da dong {dismissed} pop-up mo dau.")
        return True

    def stop(self):
        self.log("Dang dong game...")
        self.actions.force_stop_game(self.package_name)

    @abstractmethod
    def run_daily_tasks(self):
        pass
