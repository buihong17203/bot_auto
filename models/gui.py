"""
Module GUI: Giao dien Modern Dark Mode sieu nhe CustomTkinter.
Tuong thich tai lieu: TOOLS_LIBS_FUNCTIONS.md (Phan 7)
"""

import customtkinter as ctk

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class ModernApp(ctk.CTk):
    """Cua so giao dien Modern Dark Mode chinh"""
    def __init__(self, title: str = "AutoBot MultiDevice Dashboard", geometry: str = "960x640"):
        super().__init__()
        self.title(title)
        self.geometry(geometry)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def on_close(self):
        self.destroy()


class DeviceScrollableFrame(ctk.CTkScrollableFrame):
    """Khung danh sach cuon chua the quan ly tung thiet bi (10 - 20 thiet bi dong thoi)"""
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.cards = {}

    def add_device_card(self, device_id: str, on_start=None, on_stop=None):
        card = ctk.CTkFrame(self)
        card.pack(fill="x", padx=8, pady=5)

        lbl = ctk.CTkLabel(card, text=f"Device: {device_id}", font=("Arial", 14, "bold"))
        lbl.pack(side="left", padx=10, pady=10)

        status_lbl = ctk.CTkLabel(card, text="Ready", text_color="green")
        status_lbl.pack(side="left", padx=10)

        btn_stop = ctk.CTkButton(card, text="Stop", width=80, fg_color="red", command=lambda: on_stop(device_id) if on_stop else None)
        btn_stop.pack(side="right", padx=5)

        btn_start = ctk.CTkButton(card, text="Start", width=80, fg_color="green", command=lambda: on_start(device_id) if on_start else None)
        btn_start.pack(side="right", padx=5)

        self.cards[device_id] = {
            "frame": card,
            "status_label": status_lbl,
            "start_btn": btn_start,
            "stop_btn": btn_stop
        }
        return card

    def update_status(self, device_id: str, status_text: str, color: str = "white"):
        if device_id in self.cards:
            self.cards[device_id]["status_label"].configure(text=status_text, text_color=color)
