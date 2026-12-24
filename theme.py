# -*- coding: utf-8 -*-
"""Bảng màu chung của giao diện HAPGIS: mỗi màu là cặp (sáng, tối) theo customtkinter."""
import customtkinter as ctk

FONT = "Segoe UI"

BG = ("#F5F6F8", "#16171A")          # nền vùng làm việc
SIDEBAR = ("#ECEEF2", "#1C1E22")     # thanh bên
CARD = ("#FFFFFF", "#212328")        # thẻ
INPUT = ("#F9FAFB", "#1A1C20")       # ô nhập
INK = ("#1F2328", "#E8EAED")         # chữ chính
MUTED = ("#667085", "#9AA0A8")       # chữ phụ
BORDER = ("#E2E5EA", "#33363C")      # viền
NEUTRAL = ("#F0F2F5", "#2A2D33")     # nút phụ
NEUTRAL_HOVER = ("#E4E7EC", "#353941")
ACCENT = ("#2563EB", "#3B7BF6")      # màu nhấn duy nhất
ACCENT_HOVER = ("#1D4ED8", "#2F6AE0")
ACCENT_SOFT = ("#E8EFFE", "#1E2A45")  # nền mục đang chọn
ACCENT_INK = ("#1D4ED8", "#8AB4FF")   # chữ trên nền nhấn nhạt
SUCCESS = ("#15803D", "#6EE7A0")
SUCCESS_SOFT = ("#E6F6EC", "#173324")
WARNING = ("#B45309", "#F5C26B")
WARNING_SOFT = ("#FEF3C7", "#3A2E12")
ERROR = ("#B42318", "#FDA29B")
ERROR_SOFT = ("#FDECEA", "#3B1D1B")


def pick(color):
    """Màu đang dùng của một cặp (sáng, tối), cho widget tk thường như Canvas."""
    if isinstance(color, str):
        return color
    return color[1] if ctk.get_appearance_mode() == "Dark" else color[0]


def font(size=13, bold=False):
    return ctk.CTkFont(family=FONT, size=size, weight="bold" if bold else "normal")
