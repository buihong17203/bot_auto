"""
Games Package & Registry for AutoBot MultiDevice.
Dang ky va quan ly toan bo cac game duoc ho tro.
"""

from .base_game import BaseGame
from .dc3q.dispatcher import DC3QDispatcher
from .quannhica.dispatcher import QuanNhiCaDispatcher
from .nta.dispatcher import NTADispatcher

# Aliases ho tro tuong thich nguoc
DC3QGame = DC3QDispatcher
QuanNhiCaGame = QuanNhiCaDispatcher
NTAGame = NTADispatcher

GAME_REGISTRY = {
    "dc3q": DC3QDispatcher,
    "quannhica": QuanNhiCaDispatcher,
    "nta": NTADispatcher
}

def get_supported_games() -> list:
    """Tra ve danh sach ma cac game dang duoc ho tro"""
    return list(GAME_REGISTRY.keys())

def get_game_instance(game_key: str, device=None, config: dict = None) -> BaseGame:
    """Tao instance game tuong ung theo ma game"""
    game_class = GAME_REGISTRY.get(game_key.lower())
    if not game_class:
        raise ValueError(f"Game '{game_key}' chua duoc ho tro. Cac game hien co: {get_supported_games()}")
    return game_class(device=device, config=config)

__all__ = [
    "BaseGame",
    "DC3QDispatcher",
    "QuanNhiCaDispatcher",
    "NTADispatcher",
    "DC3QGame",
    "QuanNhiCaGame",
    "NTAGame",
    "GAME_REGISTRY",
    "get_supported_games",
    "get_game_instance"
]
