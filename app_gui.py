# -*- coding: utf-8 -*-
"""Desktop workflow: sources → tenDuong values → house numbering."""
import ctypes
import os
import sys
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from datetime import datetime

import customtkinter as ctk
from app_service import (
    chay_danh_so, co_nhieu_layer, la_gdb, liet_ke_layer,
    liet_ke_truong, kiem_tra_nguon, la_hem, lap_danh_muc_tuyen, mo_ta_kieu_lop, xem_huong_nguon,
)

from ui_widgets import DirectionDialog, RouteMultiSelect, SearchableCombo, StableScrollableFrame
from data_rules import RULES, format_report
from core_housenumber import FIELD_ROUTE, TEN_HUONG
from route_catalog import FIELD_ALLEY, FIELD_NGACH
from alley_numbering import route_preview
from map_view import MapView, doc_ban_do
from theme import (
    ACCENT, ACCENT_HOVER, ACCENT_INK, ACCENT_SOFT, BG, BORDER, CARD, ERROR, INK, INPUT, MUTED,
    NEUTRAL, NEUTRAL_HOVER, SIDEBAR, SUCCESS, SUCCESS_SOFT, WARNING, font,
)

APP_NAME = "HAPGIS"
APP_VERSION = "1.6.3"
APP_FULL_NAME = f"{APP_NAME} v{APP_VERSION}"
ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")

BUOC = (("du_lieu", "1", "Dữ liệu"), ("tuyen", "2", "Chọn tuyến"), ("luu", "3", "Lưu kết quả"))


def resource_path(relative_path):
    return os.path.join(
        getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))),
        relative_path,
    )


def rut_gon_loi(error, toi_da=6):
    """Hộp thoại chỉ hiện vài lỗi đầu để không tràn màn hình; Nhật ký có đủ."""
    lines = [line for line in str(error).split("\n") if line.strip()]
    text = "\n\n".join(lines[:toi_da])
    if len(lines) > toi_da:
        text += f"\n\n… còn {len(lines) - toi_da} lỗi nữa, xem đủ trong Nhật ký hoặc bấm Kiểm tra dữ liệu."
    return text


class AppDanhSoNha(ctk.CTk):
    def __init__(self):
        ctk.set_widget_scaling(1)
        ctk.set_window_scaling(1)
        super().__init__()
        self.title(f"{APP_FULL_NAME} · Đánh số nhà tự động")
        # Keep the workflow inside small screens even with Windows DPI scaling.
        dpi = self._get_window_scaling()
        scale = min(1.0, (self.winfo_screenwidth() - 80) / (1040 * dpi),
                    (self.winfo_screenheight() - 100) / (660 * dpi))
        ctk.set_widget_scaling(scale)
        ctk.set_window_scaling(scale)
        effective = dpi * scale
        width = min(1180, int((self.winfo_screenwidth() - 80) / effective))
        height = min(800, int((self.winfo_screenheight() - 100) / effective))
        self.geometry(f"{width}x{height}")
        self.minsize(960, 600)
        self.configure(fg_color=BG)
        try:
            self.iconbitmap(resource_path("assets/hapgis.ico"))
        except Exception:
            pass
        self.hang_doi = queue.Queue()
        self.dang_chay = False
        self.output_hien_tai = ""
        self.sources = {}
        self.value_generation = 0
        self.value_loading = False
        self.controls = []
        self.check_generation = 0
        self.check_loading = False
        self.check_report = None
        self.log_lines = []
        self.rules_window = None
        self.report_window = None
        self.direction_window = None
        self.huong_tuyen = {}  # {khóa tuyến: hướng người dùng chọn}
        self.huong_tu_dong = None  # hướng tool tự chọn, đọc khi mở cửa sổ Hướng
        self.so_hem_var = ctk.BooleanVar(self, False)  # hẻm chưa có số lấy số căn đầu hẻm
        self.ra_soat_var = ctk.BooleanVar(self, True)  # thêm canRaSoat, tenHemMoi, tenNgachMoi
        self.theme_var = ctk.BooleanVar(self, False)
        self.output_var = tk.StringVar()
        self.value_var = tk.StringVar()
        self.page = "form"
        self.map_generation = 0
        self.map_key = None
        self.ket_qua_ban_do = ""  # file kết quả khớp với nguồn đang chọn, để xem trên bản đồ
        self.tao_giao_dien()
        self.output_var.trace_add("write", lambda *_: self.cap_nhat_san_sang())
        self.queue_after = self.after(100, self.doc_hang_doi)

    # ---- khối dựng giao diện ----
    def label(self, parent, text, size=13, bold=False, **kwargs):
        return ctk.CTkLabel(parent, text=text, text_color=INK, anchor="w", font=font(size, bold), **kwargs)

    def hint(self, parent, text, size=11, **kwargs):
        widget = self.label(parent, text, size, justify="left", **kwargs)
        widget.configure(text_color=MUTED)
        return widget

    def card(self, parent, row, number, title, description):
        frame = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER)
        frame.grid(row=row, column=0, sticky="ew", pady=(0, 12), padx=(0, 6))
        frame.grid_columnconfigure(0, weight=1)
        heading = ctk.CTkFrame(frame, fg_color="transparent")
        heading.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 0))
        heading.grid_columnconfigure(2, weight=1)
        badge = ctk.CTkLabel(heading, text=number, width=24, height=24, corner_radius=12,
                             fg_color=ACCENT_SOFT, text_color=ACCENT_INK, font=font(12, True))
        badge.grid(row=0, column=0, padx=(0, 10))
        self.label(heading, title, 15, True).grid(row=0, column=1, sticky="w")
        chip = ctk.CTkLabel(heading, text="", height=22, corner_radius=11, font=font(11),
                            fg_color="transparent", text_color=MUTED)
        chip.grid(row=0, column=3, sticky="e")
        note = self.hint(frame, description, 12, wraplength=620)
        note.grid(row=1, column=0, sticky="w", padx=(52, 18), pady=(2, 12))
        frame.chip, frame.badge = chip, badge
        return frame

    def button(self, parent, text, command, secondary=False, **kwargs):
        widget = ctk.CTkButton(
            parent, text=text, command=command, height=kwargs.pop("height", 32), corner_radius=8,
            fg_color=NEUTRAL if secondary else ACCENT,
            text_color=INK if secondary else "#FFFFFF",
            hover_color=NEUTRAL_HOVER if secondary else ACCENT_HOVER,
            border_width=0, font=font(12), **kwargs,
        )
        self.controls.append(widget)
        return widget

    def switch(self, parent, text, variable, command=None):
        widget = ctk.CTkSwitch(
            parent, text=text, variable=variable, command=command, height=24,
            switch_width=36, switch_height=18, progress_color=ACCENT, button_color="#FFFFFF",
            button_hover_color="#F1F5FF", fg_color=("#CDD2DA", "#454A53"), text_color=INK, font=font(12),
        )
        self.controls.append(widget)
        return widget

    def combo(self, parent, **kwargs):
        return SearchableCombo(
            parent, fg_color=CARD, border_color=BORDER, text_color=INK,
            button_color=NEUTRAL, button_hover_color=NEUTRAL_HOVER, font=font(12), **kwargs,
        )

    def nav_item(self, parent, badge_text, title, command):
        row = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=8, height=36)
        row.pack(fill="x", padx=10, pady=1)
        row.pack_propagate(False)
        badge = ctk.CTkLabel(row, text=badge_text, width=22, height=22, corner_radius=11,
                             fg_color=NEUTRAL, text_color=MUTED, font=font(11, True))
        badge.pack(side="left", padx=(8, 10))
        text = ctk.CTkLabel(row, text=title, font=font(13), text_color=INK, anchor="w")
        text.pack(side="left", fill="x", expand=True)
        for widget in (row, badge, text):
            widget.bind("<Button-1>", lambda _e: command())
        return dict(frame=row, badge=badge, text=text)

    def tao_giao_dien(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.tao_thanh_ben()

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)
        header = ctk.CTkFrame(main, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(18, 10))
        self.page_title = self.label(header, "Đánh số nhà theo tuyến", 22, True)
        self.page_title.pack(anchor="w")
        self.page_sub = self.hint(header, "Chọn dữ liệu, chọn tuyến rồi bấm Bắt đầu đánh số.", 12)
        self.page_sub.pack(anchor="w")

        pages = ctk.CTkFrame(main, fg_color="transparent")
        pages.grid(row=1, column=0, sticky="nsew", padx=(24, 18))
        pages.grid_columnconfigure(0, weight=1)
        pages.grid_rowconfigure(0, weight=1)
        self.form = StableScrollableFrame(pages, fg_color="transparent", corner_radius=0,
                                          scrollbar_button_color=BORDER, scrollbar_button_hover_color=MUTED)
        self.form.grid(row=0, column=0, sticky="nsew")
        self.form.grid_columnconfigure(0, weight=1)
        self.map_view = MapView(pages, on_mode=self.tai_ban_do)
        self.map_view.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=(0, 4))
        self.map_view.grid_remove()
        self.map_view.set_result_available(False)

        self.tao_the_du_lieu()
        self.tao_the_tuyen()
        self.tao_the_luu()

        self.log_panel = ctk.CTkFrame(main, fg_color=CARD, corner_radius=12, border_width=1, border_color=BORDER)
        self.log_panel.grid(row=2, column=0, sticky="ew", padx=24, pady=(4, 8))
        self.log_panel.grid_columnconfigure(0, weight=1)
        logbar = ctk.CTkFrame(self.log_panel, fg_color="transparent")
        logbar.grid(row=0, column=0, sticky="ew", padx=14, pady=(8, 2))
        self.summary = self.hint(logbar, "Chọn hai lớp có tenDuong.", 11, wraplength=600)
        self.summary.pack(side="left")
        ctk.CTkButton(logbar, text="Lưu log", width=70, height=28, fg_color=NEUTRAL, text_color=INK,
                      hover_color=NEUTRAL_HOVER, font=font(12), command=self.luu_nhat_ky).pack(side="right")
        self.txt_log = ctk.CTkTextbox(self.log_panel, height=96, fg_color=INPUT, text_color=INK, corner_radius=8,
                                      font=font(11), wrap="word", state="disabled")
        self.txt_log.grid(row=1, column=0, sticky="ew", padx=12, pady=(4, 10))
        self.log_panel.grid_remove()

        self.tao_thanh_hanh_dong(main)
        self.chon_trang("form")
        self.ghi_log("Sẵn sàng. Chọn nguồn dữ liệu để bắt đầu.")

    def tao_thanh_ben(self):
        side = ctk.CTkFrame(self, fg_color=SIDEBAR, corner_radius=0, width=200)
        side.grid(row=0, column=0, sticky="ns")
        side.pack_propagate(False)
        brand = ctk.CTkFrame(side, fg_color="transparent")
        brand.pack(fill="x", padx=18, pady=(20, 18))
        try:
            from PIL import Image
            self.logo = ctk.CTkImage(Image.open(resource_path("assets/hapgis_logo.png")), size=(36, 36))
            ctk.CTkLabel(brand, text="", image=self.logo, width=36, height=36).pack(side="left", padx=(0, 10))
        except Exception:
            # Thiếu Pillow hoặc file logo: dùng ô chữ H.
            ctk.CTkLabel(brand, text="H", width=36, height=36, corner_radius=10, fg_color=ACCENT,
                         text_color="#FFFFFF", font=font(18, True)).pack(side="left", padx=(0, 10))
        names = ctk.CTkFrame(brand, fg_color="transparent")
        names.pack(side="left")
        self.label(names, APP_NAME, 17, True).pack(anchor="w")
        self.hint(names, f"v{APP_VERSION} · Đánh số nhà", 11).pack(anchor="w")

        self.hint(side, "QUY TRÌNH", 10).pack(anchor="w", padx=22, pady=(0, 4))
        self.nav = {}
        for key, number, title in BUOC:
            self.nav[key] = self.nav_item(side, number, title, lambda k=key: self.den_buoc(k))
        self.hint(side, "XEM", 10).pack(anchor="w", padx=22, pady=(16, 4))
        self.nav["ban_do"] = self.nav_item(side, "◎", "Bản đồ", lambda: self.chon_trang("map"))

        bottom = ctk.CTkFrame(side, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", pady=(0, 16))
        self.nav_item(bottom, "?", "Quy tắc dữ liệu", self.hien_quy_tac)
        self.nav_log = self.nav_item(bottom, "≡", "Nhật ký", self.bat_tat_nhat_ky)
        theme = ctk.CTkSwitch(bottom, text="Giao diện tối", variable=self.theme_var, command=self.doi_theme,
                              switch_width=32, switch_height=16, progress_color=ACCENT, font=font(12),
                              fg_color=("#CDD2DA", "#454A53"), text_color=INK)
        theme.pack(anchor="w", padx=20, pady=(8, 0))

    def tao_the_du_lieu(self):
        self.card_data = self.card(self.form, 0, "1", "Dữ liệu bản đồ",
                                   "Lớp thửa và lớp đường · SHP, GPKG, GeoJSON hoặc GDB")
        sources = ctk.CTkFrame(self.card_data, fg_color="transparent")
        sources.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 16))
        sources.grid_columnconfigure((0, 1), weight=1, uniform="source")
        for col, (kind, title) in enumerate((("thua", "Lớp thửa đất"), ("duong", "Lớp đường"))):
            self.tao_nguon(sources, col, kind, title)

    def tao_the_tuyen(self):
        self.card_route = self.card(self.form, 1, "2", "Chọn tuyến",
                                    "Chọn đường, hẻm, ngách cần đánh số theo cây hoặc nhập trực tiếp.")
        body = ctk.CTkFrame(self.card_route, fg_color="transparent")
        body.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 16))
        body.grid_columnconfigure(0, weight=3, uniform="route")
        body.grid_columnconfigure(1, weight=2, uniform="route")
        left = ctk.CTkFrame(body, fg_color="transparent")
        left.grid(row=0, column=0, sticky="new", padx=(0, 16))
        left.grid_columnconfigure(0, weight=1)
        self.field_hint = self.hint(left, "Chọn đủ hai lớp để tải danh sách tuyến.", 11, wraplength=400)
        self.field_hint.grid(row=0, column=0, sticky="w", pady=(0, 6))
        values = ctk.CTkFrame(left, fg_color="transparent")
        values.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        values.grid_columnconfigure(0, weight=1)
        self.entry_tuyen = RouteMultiSelect(
            values, variable=self.value_var, command=self.doi_gia_tri, height=36, state="disabled",
            fg_color=INPUT, border_color=BORDER, text_color=INK, font=font(12),
        )
        self.entry_tuyen.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.btn_all = self.button(values, "Tất cả", self.entry_tuyen.select_all, secondary=True, width=64)
        self.btn_all.grid(row=0, column=1)
        self.btn_all.configure(state="disabled")
        self.route_hint = self.label(left, route_preview(""), 11, wraplength=400, justify="left")
        self.route_hint.configure(text_color=ACCENT_INK)
        self.route_hint.grid(row=2, column=0, sticky="w", pady=(0, 4))
        self.route_chips = ctk.CTkFrame(left, fg_color="transparent")
        self.route_chips.grid(row=3, column=0, sticky="ew", pady=(0, 4))
        self.hint(left, "Nhập tay: Đường cha › Hẻm 1 · Nhiều tuyến cách nhau bằng dấu ;", 11,
                  wraplength=400).grid(row=4, column=0, sticky="w")

        right = ctk.CTkFrame(body, fg_color=INPUT, corner_radius=10)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        self.check_so_hem = self.switch(right, "Tự lấy số hẻm theo căn đầu hẻm", self.so_hem_var, self.doi_gia_tri)
        self.check_so_hem.grid(row=0, column=0, sticky="w", padx=14, pady=(12, 2))
        self.hint(right, "Dùng khi tên hẻm không có số (A1, B, Hẻm A1.1…): căn trước miệng hẻm là 18 "
                         "thì nhà trong hẻm ra 18/1, 18/2…", 11, wraplength=250).grid(
            row=1, column=0, sticky="w", padx=(56, 14), pady=(0, 10))
        huong = ctk.CTkFrame(right, fg_color="transparent")
        huong.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 12))
        huong.grid_columnconfigure(1, weight=1)
        self.btn_huong = self.button(huong, "⇄  Đảo chiều…", self.mo_chon_huong, secondary=True, width=112)
        self.btn_huong.grid(row=0, column=0, padx=(0, 10))
        self.btn_huong.configure(state="disabled")
        self.huong_hint = self.hint(huong, "", 11, wraplength=150)
        self.huong_hint.grid(row=0, column=1, sticky="w")
        self.cap_nhat_huong()

    def tao_the_luu(self):
        self.card_out = self.card(self.form, 2, "3", "Lưu kết quả", "Chọn vị trí và tên tệp đầu ra.")
        body = ctk.CTkFrame(self.card_out, fg_color="transparent")
        body.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 16))
        body.grid_columnconfigure(0, weight=1)
        outrow = ctk.CTkFrame(body, fg_color="transparent")
        outrow.grid(row=0, column=0, sticky="ew")
        outrow.grid_columnconfigure(0, weight=1)
        self.entry_output = ctk.CTkEntry(outrow, textvariable=self.output_var, height=36, fg_color=INPUT,
                                         border_color=BORDER, text_color=INK, border_width=1, font=font(12),
                                         placeholder_text="D:\\ketqua\\danhso.gpkg")
        self.entry_output.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.controls.append(self.entry_output)
        self.button(outrow, "Chọn nơi lưu", self.chon_output, secondary=True, width=100).grid(row=0, column=1, padx=(0, 8))
        self.format_seg = ctk.CTkSegmentedButton(
            outrow, values=["GPKG", "SHP"], command=self.doi_dinh_dang, height=34, font=font(12),
            selected_color=ACCENT, selected_hover_color=ACCENT_HOVER, unselected_color=NEUTRAL,
            unselected_hover_color=NEUTRAL_HOVER, fg_color=NEUTRAL, text_color=INK)
        self.format_seg.set("GPKG")
        self.format_seg.grid(row=0, column=2)
        self.controls.append(self.format_seg)
        self.hint(body, "Khuyên dùng GeoPackage: giữ đầy đủ tên trường dữ liệu.", 11).grid(
            row=1, column=0, sticky="w", pady=(6, 12))
        self.check_ra_soat = self.switch(body, "Thêm trường rà soát", self.ra_soat_var)
        self.check_ra_soat.grid(row=2, column=0, sticky="w")
        self.hint(body, "canRaSoat ghi lý do thửa cần xem lại; tenHemMoi, tenNgachMoi ghi tên theo số mới. "
                        "Tắt thì file kết quả chỉ có các trường theo cấu trúc.", 11, wraplength=620).grid(
            row=3, column=0, sticky="w", padx=(42, 0), pady=(2, 0))

    def tao_thanh_hanh_dong(self, main):
        action = ctk.CTkFrame(main, fg_color=CARD, corner_radius=0, border_width=0, height=72)
        action.grid(row=3, column=0, sticky="ew")
        action.grid_columnconfigure(2, weight=1)
        ctk.CTkFrame(action, fg_color=BORDER, height=1, corner_radius=0).grid(row=0, column=0, columnspan=8, sticky="ew")
        self.progress = ctk.CTkProgressBar(action, mode="determinate", progress_color=ACCENT,
                                           fg_color=CARD, height=3, corner_radius=0)
        self.progress.grid(row=1, column=0, columnspan=8, sticky="ew")
        self.progress.set(0)
        self.status_dot = ctk.CTkFrame(action, width=10, height=10, corner_radius=5, fg_color=MUTED)
        self.status_dot.grid(row=2, column=0, rowspan=2, padx=(24, 10))
        self.status_label = self.label(action, "Chờ dữ liệu", 14, True)
        self.status_label.grid(row=2, column=1, sticky="sw", pady=(8, 0))
        self.check_label = self.hint(action, "○  Chưa kiểm tra dữ liệu", 11, wraplength=360)
        self.check_label.grid(row=3, column=1, sticky="nw", pady=(0, 10))
        self.btn_open = ctk.CTkButton(action, text="Mở thư mục", width=96, height=36, state="disabled",
                                      fg_color="transparent", hover_color=NEUTRAL, text_color=INK,
                                      font=font(12), command=self.mo_thu_muc_ket_qua)
        self.btn_open.grid(row=2, column=3, rowspan=2, padx=(0, 4))
        self.btn_map = ctk.CTkButton(action, text="Xem bản đồ", width=104, height=36,
                                     fg_color="transparent", hover_color=NEUTRAL, text_color=INK,
                                     font=font(12), command=lambda: self.chon_trang("map"))
        self.btn_map.grid(row=2, column=4, rowspan=2, padx=(0, 8))
        self.btn_check = ctk.CTkButton(action, text="Kiểm tra dữ liệu", width=140, height=38,
                                       fg_color=NEUTRAL, text_color=INK, hover_color=NEUTRAL_HOVER,
                                       corner_radius=9, font=font(13), command=self.kiem_tra, state="disabled")
        self.btn_check.grid(row=2, column=5, rowspan=2, padx=(0, 10))
        self.btn_run = ctk.CTkButton(action, text="Bắt đầu đánh số  →", width=190, height=40,
                                     fg_color=ACCENT, text_color="#FFFFFF", text_color_disabled=("#C9D7F8", "#5A6F9C"),
                                     hover_color=ACCENT_HOVER, font=font(14, True), corner_radius=9,
                                     command=self.bat_dau, state="disabled")
        self.btn_run.grid(row=2, column=6, rowspan=2, padx=(0, 24))

    # ---- điều hướng ----
    def chon_trang(self, page):
        self.page = page
        if page == "map":
            self.form.grid_remove()
            self.map_view.grid()
            self.page_title.configure(text="Bản đồ xem trước")
            self.page_sub.configure(text="Kéo để di chuyển, cuộn chuột để phóng to, bấm vào thửa để xem thông tin.")
            self.tai_ban_do("ket_qua" if self.ket_qua_ban_do else "goc")
        else:
            self.map_view.grid_remove()
            self.form.grid()
            self.page_title.configure(text="Đánh số nhà theo tuyến")
            self.page_sub.configure(text="Chọn dữ liệu, chọn tuyến rồi bấm Bắt đầu đánh số.")
        self.cap_nhat_buoc()

    def den_buoc(self, key):
        if self.page != "form":
            self.chon_trang("form")
        card = {"du_lieu": self.card_data, "tuyen": self.card_route, "luu": self.card_out}[key]
        self.update_idletasks()
        height = max(self.form.winfo_height(), 1)
        self.form._parent_canvas.yview_moveto(max(0.0, (card.winfo_y() - 4) / height))

    def cap_nhat_buoc(self):
        if not hasattr(self, "nav"):
            return
        valid = self.truong_hop_le()
        done = {
            "du_lieu": valid,
            "tuyen": valid and not self.value_loading and bool(self.entry_tuyen.catalog.get("items"))
                     and self.entry_tuyen.get_route_keys() != [],
            "luu": bool(self.output_var.get().strip()),
        }
        active = next((key for key, _, _ in BUOC if not done[key]), None)
        cards = {"du_lieu": self.card_data, "tuyen": self.card_route, "luu": self.card_out}
        for key, number, _ in BUOC:
            item = self.nav[key]
            on_form = self.page == "form"
            if done[key]:
                item["badge"].configure(text="✓", fg_color=SUCCESS, text_color="#FFFFFF")
            elif key == active:
                item["badge"].configure(text=number, fg_color=ACCENT, text_color="#FFFFFF")
            else:
                item["badge"].configure(text=number, fg_color=NEUTRAL, text_color=MUTED)
            item["frame"].configure(fg_color=ACCENT_SOFT if on_form and key == active else "transparent")
            card = cards[key]
            card.configure(border_color=ACCENT if key == active else BORDER)
            card.badge.configure(text="✓" if done[key] else number,
                                 fg_color=SUCCESS_SOFT if done[key] else ACCENT_SOFT,
                                 text_color=SUCCESS if done[key] else ACCENT_INK)
            card.chip.configure(text="  Xong  " if done[key] else "",
                                fg_color=SUCCESS_SOFT if done[key] else "transparent", text_color=SUCCESS)
        nav_map = self.nav["ban_do"]
        nav_map["frame"].configure(fg_color=ACCENT_SOFT if self.page == "map" else "transparent")
        nav_map["badge"].configure(fg_color=ACCENT if self.page == "map" else NEUTRAL,
                                   text_color="#FFFFFF" if self.page == "map" else MUTED)

    def bat_tat_nhat_ky(self):
        if self.log_panel.winfo_manager():
            self.log_panel.grid_remove()
            self.nav_log["frame"].configure(fg_color="transparent")
        else:
            self.log_panel.grid()
            self.nav_log["frame"].configure(fg_color=ACCENT_SOFT)

    def doi_theme(self, value=None):
        active = getattr(self, "_active_dropdown", None)
        if active:
            active.close_popup()
        if value is None:
            value = "Tối" if self.theme_var.get() else "Sáng"
        mode = {"Hệ thống": "System", "Sáng": "Light", "Tối": "Dark"}[value]
        # Hơn 300 thành phần đổi màu lần lượt mất gần nửa giây: phủ ảnh giao diện cũ lên trên,
        # đổi màu phía dưới rồi gỡ ảnh để giao diện mới hiện ra một lần, không chớp từng ô.
        overlay = self.phu_anh_cua_so()
        try:
            ctk.set_appearance_mode(mode)
            self.map_view.apply_theme()
            self.update_idletasks()
        finally:
            if overlay is not None:
                self.after(15, overlay.destroy)

    def _dang_hien(self):
        return getattr(self, "_window_exists", False) and self.state() == "normal"

    def _hwnd(self):
        return ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()

    def phu_anh_cua_so(self):
        """Chụp vùng nội dung của chính cửa sổ HAPGIS và phủ lên trên; None nếu không chụp được."""
        if sys.platform != "win32" or not self._dang_hien():
            return None
        try:
            from PIL import Image, ImageTk
            user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
            hwnd = self.winfo_id()  # vùng nội dung Tk, không gồm thanh tiêu đề
            width, height = self.winfo_width(), self.winfo_height()
            if width < 10 or height < 10:
                return None
            hdc = user32.GetDC(hwnd)
            mdc = gdi32.CreateCompatibleDC(hdc)
            bitmap = gdi32.CreateCompatibleBitmap(hdc, width, height)
            gdi32.SelectObject(mdc, bitmap)
            ok = user32.PrintWindow(hwnd, mdc, 2)  # PW_RENDERFULLCONTENT

            class BITMAPINFOHEADER(ctypes.Structure):
                _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32), ("biHeight", ctypes.c_int32),
                            ("biPlanes", ctypes.c_uint16), ("biBitCount", ctypes.c_uint16),
                            ("biCompression", ctypes.c_uint32), ("biSizeImage", ctypes.c_uint32),
                            ("biXPelsPerMeter", ctypes.c_int32), ("biYPelsPerMeter", ctypes.c_int32),
                            ("biClrUsed", ctypes.c_uint32), ("biClrImportant", ctypes.c_uint32)]

            header = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
            buffer = ctypes.create_string_buffer(width * height * 4)
            gdi32.GetDIBits(mdc, bitmap, 0, height, buffer, ctypes.byref(header), 0)
            gdi32.DeleteObject(bitmap)
            gdi32.DeleteDC(mdc)
            user32.ReleaseDC(hwnd, hdc)
            if not ok:
                return None
            image = Image.frombuffer("RGBA", (width, height), buffer, "raw", "BGRA", 0, 1).convert("RGB")
            photo = ImageTk.PhotoImage(image, master=self)
            overlay = tk.Label(self, image=photo, bd=0, highlightthickness=0)
            overlay.image = photo
            overlay.place(x=0, y=0, width=width, height=height)
            overlay.lift()
            overlay.update_idletasks()
            return overlay
        except Exception:
            return None

    def _windows_set_titlebar_color(self, color_mode):
        # customtkinter ẩn rồi hiện lại cả cửa sổ để đổi màu thanh tiêu đề, gây chớp.
        # Khi cửa sổ đã hiện thì đổi thẳng thuộc tính DWM và vẽ lại khung là đủ.
        if sys.platform != "win32" or not self._dang_hien():
            return super()._windows_set_titlebar_color(color_mode)
        try:
            hwnd = self._hwnd()
            value = ctypes.c_int(1 if color_mode.lower() == "dark" else 0)
            for attribute in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (bản mới, bản trước 20H1)
                if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                        hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                    break
            # SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED
            ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x1 | 0x2 | 0x4 | 0x10 | 0x20)
        except Exception:
            super()._windows_set_titlebar_color(color_mode)

    # ---- bản đồ ----
    def tai_ban_do(self, mode):
        if not self.truong_hop_le():
            self.map_key = None
            self.map_view.set_message("Chọn hai lớp dữ liệu có tenDuong để xem bản đồ.")
            return
        house, road = self.sources["thua"], self.sources["duong"]
        params = (house["path"].get().strip(), house["layer"].get(), road["path"].get().strip(), road["layer"].get())
        out = self.ket_qua_ban_do if mode == "ket_qua" else None
        key = (mode, params, out)
        if key == self.map_key:
            self.map_view.set_mode(mode)
            return
        self.map_key = key
        self.map_generation += 1
        self.map_view.set_message("Đang đọc kết quả…" if out else "Đang đọc bản đồ…")
        self.chay_nen("map", self.map_generation, lambda: doc_ban_do(*params, out_path=out))

    def doi_dinh_dang(self, value):
        path = self.output_var.get().strip()
        if path:
            self.output_var.set(os.path.splitext(path)[0] + (".shp" if value == "SHP" else ".gpkg"))

    # ---- nguồn dữ liệu ----
    def tao_nguon(self, parent, col, kind, title):
        frame = ctk.CTkFrame(parent, fg_color=INPUT, corner_radius=10, border_width=1, border_color=BORDER)
        frame.grid(row=0, column=col, sticky="nsew", padx=(0, 6) if col == 0 else (6, 0))
        frame.grid_columnconfigure(0, weight=1)
        titlebar = ctk.CTkFrame(frame, fg_color="transparent")
        titlebar.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 6))
        self.label(titlebar, title, 13, True).pack(side="left")
        if kind == "duong":
            self.button(titlebar, "Dùng nguồn thửa", self.dung_nguon_thua, secondary=True,
                        width=112, height=26).pack(side="right")
        else:
            self.button(titlebar, "Nạp lại", self.nap_lai, secondary=True, width=65, height=26).pack(side="right")
        pathrow = ctk.CTkFrame(frame, fg_color="transparent")
        pathrow.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 6))
        pathrow.grid_columnconfigure(0, weight=1)
        var = tk.StringVar()
        entry = ctk.CTkEntry(pathrow, textvariable=var, height=32, border_width=1, fg_color=CARD,
                             border_color=BORDER, text_color=INK, font=font(12),
                             placeholder_text="Đường dẫn dữ liệu")
        entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.controls.append(entry)
        self.button(pathrow, "File…", lambda: self.chon_nguon(kind, False), width=54).grid(row=0, column=1, padx=(0, 5))
        self.button(pathrow, "GDB…", lambda: self.chon_nguon(kind, True), secondary=True, width=54).grid(row=0, column=2)
        combo = self.combo(frame, values=[], height=32, state="disabled", command=lambda _: self.tai_truong(kind))
        combo.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 4))
        hint = self.hint(frame, "Layer · Chưa chọn nguồn", 11, wraplength=330)
        hint.grid(row=4, column=0, sticky="w", padx=12, pady=(0, 10))
        self.sources[kind] = dict(path=var, entry=entry, layer=combo, hint=hint,
                                  fields=[], layers=[], generation=0, pending=None, ready=False)
        var.trace_add("write", lambda *_: self.doi_nguon(kind))

    def dung_nguon_thua(self):
        path = self.sources["thua"]["path"].get().strip()
        if path:
            self.sources["duong"]["path"].set(path)

    def nap_lai(self):
        for kind in self.sources:
            if self.sources[kind]["path"].get().strip():
                self.doi_nguon(kind)

    def chon_nguon(self, kind, gdb):
        if gdb:
            path = filedialog.askdirectory(title="Chọn File Geodatabase (.gdb)")
            if path and not la_gdb(path):
                messagebox.showerror("Sai dữ liệu", "Hãy chọn thư mục có phần mở rộng .gdb.")
                return
        else:
            path = filedialog.askopenfilename(title="Chọn dữ liệu GIS", filetypes=[
                ("Dữ liệu GIS", "*.shp *.gpkg *.geojson"), ("Tất cả", "*.*")])
        if path:
            self.sources[kind]["path"].set(path)

    def cua_so_noi_dung(self, title, subtitle):
        window = ctk.CTkToplevel(self)
        window.withdraw()
        window.title(f"HAPGIS · {title}")
        window.configure(fg_color=BG)
        window.transient(self)
        scale = window._get_window_scaling()
        width = min(650, int((self.winfo_screenwidth() - 60) / scale))
        height = min(620, int((self.winfo_screenheight() - 100) / scale))
        window.geometry(f"{width}x{height}")
        window.minsize(min(480, width), min(380, height))
        window.grid_columnconfigure(0, weight=1)
        window.grid_rowconfigure(2, weight=1)
        self.label(window, title, 21, True).grid(row=0, column=0, sticky="w", padx=24, pady=(22, 2))
        self.hint(window, subtitle, 12, wraplength=540).grid(row=1, column=0, sticky="w", padx=24, pady=(0, 12))
        content = StableScrollableFrame(window, fg_color="transparent")
        content.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 10))
        content.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(window, text="Đã hiểu", width=110, height=34, fg_color=ACCENT, font=font(13),
                      hover_color=ACCENT_HOVER, command=window.destroy).grid(row=3, column=0, sticky="e", padx=24, pady=(0, 18))
        window.deiconify()
        window.lift()
        return window, content

    def hien_quy_tac(self):
        if self.rules_window and self.rules_window.winfo_exists():
            self.rules_window.lift()
            return
        self.rules_window, content = self.cua_so_noi_dung(
            "Quy tắc dữ liệu", "Các điều kiện đầu vào của HAPGIS · Kiểm tra trước khi đánh số")
        for row, (number, title, description) in enumerate(RULES):
            frame = self.card(content, row, number, title, description)
            # The rules need readable full paragraphs, not shortened captions.
            for child in frame.winfo_children():
                if isinstance(child, ctk.CTkLabel):
                    child.configure(font=font(13), wraplength=510)
                    frame.bind("<Configure>", lambda e, label=child: label.configure(
                        wraplength=max(260, e.width / self._get_widget_scaling() - 70)), add="+")

    def doi_gia_tri(self):
        self.check_generation += 1
        self.check_loading = False
        self.check_report = None
        if hasattr(self, "check_label"):
            self.check_label.configure(text="○  Chưa kiểm tra dữ liệu", text_color=MUTED)
        if hasattr(self, "route_hint"):
            selected = self.entry_tuyen.selected_items()
            value = self.entry_tuyen.get_manual_text()
            if len(selected) == 1:
                text = route_preview(selected[0]["alley"] if selected[0]["alley"] else selected[0]["parent"],
                                     self.so_hem_var.get())
            elif selected:
                text = f"{len(selected)} tuyến · Nhận diện chi tiết trong Kiểm tra dữ liệu."
            else:
                exact = any(value.casefold() == str(item).casefold() for item in self.entry_tuyen.cget("values"))
                text = ("Nhiều tuyến · Xem nhận diện hẻm trong Kiểm tra dữ liệu."
                        if ";" in value and not exact else route_preview(value, self.so_hem_var.get()))
            self.route_hint.configure(text=text)
            self.hien_the_tuyen()
        self.cap_nhat_san_sang()

    def hien_the_tuyen(self):
        if not hasattr(self, "route_chips"):
            return
        for child in self.route_chips.winfo_children():
            child.destroy()
        items = self.entry_tuyen.selected_items()
        visible = items[:1] if len(items) > 3 else items
        for col, item in enumerate(visible):
            text = item["alley"] or item["parent"]
            chip = ctk.CTkButton(
                self.route_chips, text=f"{text}  ×", height=24, width=20,
                fg_color=ACCENT_SOFT, hover_color=NEUTRAL_HOVER, text_color=ACCENT_INK,
                corner_radius=12, command=lambda key=item["key"]: self.entry_tuyen.remove_key(key),
                font=font(11),
            )
            chip.grid(row=0, column=col, padx=(0, 5), pady=2)
        if len(items) > 3:
            more = ctk.CTkButton(
                self.route_chips, text=f"+{len(items) - 1} tuyến khác · Xem/sửa", height=24, width=20,
                fg_color="transparent", hover_color=NEUTRAL, text_color=ACCENT_INK,
                command=self.entry_tuyen.open_popup,
                font=ctk.CTkFont(family="Segoe UI", size=11, underline=True),
            )
            more.grid(row=0, column=1, padx=2)

    def tuyen_duong_chinh(self):
        """Các đường chính trong phạm vi đang chọn; nhập tay hoặc để trống thì lấy cả danh mục."""
        items = (self.entry_tuyen.selected_items() if self.entry_tuyen.get_route_keys() is not None
                 else self.entry_tuyen.catalog.get("items", []))
        return [item for item in items if not la_hem(tuple(item["key"]), item["label"])]

    def mo_chon_huong(self):
        if self.direction_window and self.direction_window.winfo_exists():
            self.direction_window.lift()
            return
        items = self.tuyen_duong_chinh()
        if not items:
            messagebox.showinfo("Hướng đánh số", "Phạm vi đang chọn chỉ có hẻm. Hẻm luôn đánh từ miệng hẻm vào.")
            return
        self.direction_window = DirectionDialog(self, items, self.huong_tuyen, self.ap_dung_huong)
        if self.huong_tu_dong is not None:
            self.direction_window.set_auto(self.huong_tu_dong)
            return
        house, road = self.sources["thua"], self.sources["duong"]
        params = (house["path"].get().strip(), house["layer"].get(),
                  road["path"].get().strip(), road["layer"].get())
        self.chay_nen("directions", self.value_generation, lambda: xem_huong_nguon(*params))

    def ap_dung_huong(self, huong_tuyen):
        self.huong_tuyen = huong_tuyen
        self.cap_nhat_huong()
        self.doi_gia_tri()

    def cap_nhat_huong(self):
        names = [f"{item['label']}: {TEN_HUONG[self.huong_tuyen[tuple(item['key'])]]}"
                 for item in self.entry_tuyen.catalog.get("items", []) if tuple(item["key"]) in self.huong_tuyen]
        self.huong_hint.configure(text="Hướng tự động cho mọi tuyến" if not names else names[0]
                                  if len(names) == 1 else f"{len(names)} tuyến đã đổi hướng",
                                  text_color=ACCENT_INK if names else MUTED)

    def cau_hinh_kiem_tra(self):
        house, road = self.sources["thua"], self.sources["duong"]
        return dict(house_path=house["path"].get().strip(), house_layer=house["layer"].get(),
                    road_path=road["path"].get().strip(), road_layer=road["layer"].get(),
                    tuyen=self.entry_tuyen.get_manual_text(),
                    route_keys=self.entry_tuyen.get_route_keys(),
                    huong_tuyen=dict(self.huong_tuyen), tu_so_hem=self.so_hem_var.get())

    def kiem_tra(self):
        if self.dang_chay or self.check_loading or not self.truong_hop_le():
            return
        self.check_generation += 1
        self.check_loading = True
        params = self.cau_hinh_kiem_tra()
        self.check_label.configure(text="Đang kiểm tra CRS và dữ liệu…", text_color=ACCENT_INK)
        self.chay_nen("check", self.check_generation, lambda: kiem_tra_nguon(**params))
        self.cap_nhat_san_sang()

    def hien_bao_cao(self, report):
        if self.report_window and self.report_window.winfo_exists():
            self.report_window.destroy()
        self.report_window, content = self.cua_so_noi_dung(
            "Kiểm tra dữ liệu", "Kết quả phạm vi đường–hẻm và tuyến cha cần tham chiếu")
        routes = report.get("alley_routes", [])
        if routes:
            self.label(content, "Nhận diện hẻm và chiều đánh số", 14, True).grid(
                row=0, column=0, sticky="w", padx=6, pady=(0, 6))
            self.route_table = StableScrollableFrame(content, height=165, fg_color=CARD, corner_radius=10)
            self.route_table.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 10))
            for col, weight in enumerate((2, 1, 2, 3)):
                self.route_table.grid_columnconfigure(col, weight=weight, uniform="route_table")
            entries = [["Tuyến", "Số hẻm", "Đường gốc", "Chiều / kiểm tra"]]
            entries += [[r["route"], r["prefix"], r["parent"], r["status"]] for r in routes]
            for row, values in enumerate(entries):
                for col, value in enumerate(values):
                    cell = self.label(self.route_table, value, 11, bold=row == 0,
                                      width=1, wraplength=(115, 60, 115, 190)[col], justify="left",
                                      fg_color=NEUTRAL if row == 0 else CARD)
                    cell.grid(row=row, column=col, sticky="nsew", padx=3, pady=4)
        text = self.label(content, format_report(report), 13, wraplength=540, justify="left")
        text.grid(row=2, column=0, sticky="nw", padx=6, pady=6)
        content.bind("<Configure>", lambda e: text.configure(
            wraplength=max(260, e.width / self._get_widget_scaling() - 24)), add="+")

    def luu_nhat_ky(self):
        path = filedialog.asksaveasfilename(title="Lưu nhật ký phiên", defaultextension=".log",
                                            initialfile=f"HAPGIS_{datetime.now():%Y%m%d_%H%M%S}.log",
                                            filetypes=[("Nhật ký", "*.log"), ("Văn bản", "*.txt")])
        if path:
            try:
                with open(path, "w", encoding="utf-8") as stream:
                    stream.write("\n".join(self.log_lines) + "\n")
                self.ghi_log(f"Đã lưu nhật ký: {path}")
            except OSError as exc:
                messagebox.showerror("Không lưu được nhật ký", str(exc))

    def chay_nen(self, event, token, task):
        def work():
            try:
                self.hang_doi.put((event, token, task(), None))
            except Exception as exc:
                self.hang_doi.put((event, token, None, str(exc)))
        threading.Thread(target=work, daemon=True).start()

    def doi_nguon(self, kind):
        source = self.sources[kind]
        source["generation"] += 1
        if source["pending"]:
            self.after_cancel(source["pending"])
        source["ready"] = False
        source["fields"] = []
        source["layers"] = []
        for name in ("layer",):
            source[name].configure(values=[], state="normal")
            source[name].set("")
            source[name].configure(state="disabled")
        source["hint"].configure(text="Đang chờ đọc nguồn…", text_color=MUTED)
        self.xoa_gia_tri()
        source["pending"] = self.after(450, lambda: self.tai_nguon(kind))

    def tai_nguon(self, kind):
        source = self.sources[kind]
        source["pending"] = None
        path = source["path"].get().strip()
        if not path:
            source["hint"].configure(text="Chưa chọn nguồn dữ liệu")
            return
        if co_nhieu_layer(path):
            source["hint"].configure(text="Đang đọc danh sách layer…")
            self.chay_nen("layers", (kind, source["generation"]), lambda: liet_ke_layer(path))
        else:
            self.tai_truong(kind)

    def tai_truong(self, kind):
        source = self.sources[kind]
        source["generation"] += 1
        source["ready"] = False
        source["fields"] = []
        self.xoa_gia_tri()
        path, layer = source["path"].get().strip(), source["layer"].get()
        if co_nhieu_layer(path) and not layer:
            source["hint"].configure(text="Hãy chọn layer trong danh sách.")
            return
        source["hint"].configure(text="Đang kiểm tra trường tenDuong…", text_color=MUTED)
        self.chay_nen("fields", (kind, source["generation"]),
                      lambda: (liet_ke_truong(path, layer), mo_ta_kieu_lop(path, layer)))

    def xoa_gia_tri(self):
        self.value_generation += 1
        self.value_loading = False
        self.schema_hierarchical = None
        if self.direction_window and self.direction_window.winfo_exists():
            self.direction_window.destroy()
        self.huong_tuyen, self.huong_tu_dong = {}, None
        self.entry_tuyen.configure(values=[], state="disabled")
        self.entry_tuyen.set("")
        self.cap_nhat_huong()
        self.field_hint.configure(text="Chọn đủ hai lớp có tenDuong.")
        # Nguồn đổi thì kết quả cũ không còn khớp để xem trên bản đồ.
        self.ket_qua_ban_do = ""
        self.map_key = None
        self.map_generation += 1
        self.map_view.set_result_available(False)
        self.map_view.set_message("Chọn hai lớp dữ liệu có tenDuong để xem bản đồ.")
        self.cap_nhat_san_sang()

    def tai_gia_tri(self):
        self.xoa_gia_tri()
        if not self.truong_hop_le():
            return
        self.value_loading = True
        self.entry_tuyen.configure(state="normal")
        self.field_hint.configure(text="Đang lập cây đường chính và hẻm có ở cả hai lớp…")
        house, road = self.sources["thua"], self.sources["duong"]
        params = (house["path"].get().strip(), house["layer"].get(),
                  road["path"].get().strip(), road["layer"].get())
        self.chay_nen("values", self.value_generation,
                      lambda: lap_danh_muc_tuyen(*params))
        self.cap_nhat_san_sang()

    def truong_hop_le(self):
        # Whether tenHem is usable depends on its values (a blank column in only
        # one layer is ignored), so that is decided when the catalog loads.
        return bool(self.sources) and all(s["ready"] and FIELD_ROUTE in s["fields"] for s in self.sources.values())

    def cap_nhat_tom_tat(self):
        if not hasattr(self, "summary") or self.dang_chay:
            return
        hierarchical = getattr(self, "schema_hierarchical", None)
        if self.truong_hop_le() and hierarchical is not None:
            schema = f"{FIELD_ROUTE} + {FIELD_ALLEY}" if hierarchical else FIELD_ROUTE
            if hierarchical and getattr(self, "schema_ngach", False):
                schema += f" + {FIELD_NGACH}"
            self.summary.configure(text=f"Khóa tuyến: {schema} · Hai lớp đã có schema đồng nhất · "
                                        f"Phạm vi: {self.value_var.get().strip() or 'Tất cả giá trị'}")
        else:
            self.summary.configure(text="1. Chọn hai lớp có tenDuong · 2. Chọn tuyến · 3. Chọn nơi lưu kết quả")

    def cap_nhat_san_sang(self):
        if not hasattr(self, "btn_run") or self.dang_chay:
            return
        valid = self.truong_hop_le()
        route_ready = self.entry_tuyen.get_route_keys() != []
        ready = valid and route_ready and bool(self.output_var.get().strip()) and not self.value_loading and not self.check_loading
        self.btn_run.configure(state="normal" if ready else "disabled")
        self.btn_check.configure(state="normal" if valid and not self.check_loading and not self.value_loading else "disabled")
        self.btn_all.configure(state="normal" if valid else "disabled")
        self.btn_huong.configure(state="normal" if valid and not self.value_loading
                                 and self.entry_tuyen.catalog.get("items") else "disabled")
        self.status_label.configure(text="Sẵn sàng" if ready else "Đang tải giá trị" if self.value_loading else "Chờ cấu hình")
        self.status_dot.configure(fg_color=SUCCESS if ready else ACCENT if self.value_loading else MUTED)
        self.cap_nhat_tom_tat()
        self.cap_nhat_buoc()

    def doc_hang_doi(self):
        try:
            while True:
                event, token, data, error = self.hang_doi.get_nowait()
                if event == "log":
                    self.ghi_log(data)
                elif event == "run":
                    self.ket_thuc(data, error)
                elif event == "map":
                    if token != self.map_generation:
                        continue
                    if error:
                        self.map_key = None
                        self.map_view.set_message(f"Không đọc được bản đồ: {error}")
                        self.ghi_log(f"Bản đồ: {error}")
                    else:
                        self.map_view.show(data)
                elif event == "check":
                    if token != self.check_generation:
                        continue
                    self.check_loading = False
                    if error:
                        self.check_label.configure(text="!  Không đọc được dữ liệu", text_color=ERROR)
                        self.ghi_log(error)
                        messagebox.showerror("Kiểm tra dữ liệu", error)
                    else:
                        self.check_report = data
                        if data["errors"]:
                            text = f"!  {len(data['errors'])} lỗi cần sửa"
                        else:
                            text = f"✓  {data['matched_count']:,}/{data['house_count']:,} thửa khớp tuyến"
                            if data["warnings"]:
                                text += f" · {len(data['warnings'])} lưu ý"
                        self.check_label.configure(text=text, text_color=ERROR if data["errors"] else
                                                   WARNING if data["warnings"] else SUCCESS)
                        self.ghi_log(text)
                        self.hien_bao_cao(data)
                    self.cap_nhat_san_sang()
                elif event == "directions":
                    if token != self.value_generation:
                        continue
                    window = self.direction_window
                    is_open = window is not None and window.winfo_exists()
                    if error:
                        self.ghi_log(f"Không đọc được hướng của các tuyến: {error}")
                        if is_open:
                            window.set_error(error)
                    else:
                        self.huong_tu_dong = data
                        if is_open:
                            window.set_auto(data)
                elif event == "values":
                    if token != self.value_generation:
                        continue
                    self.value_loading = False
                    if error:
                        self.field_hint.configure(text=f"Không tải được danh sách tuyến: {error}")
                        self.ghi_log(error)
                    else:
                        self.schema_hierarchical = data["hierarchical"]
                        self.schema_ngach = any(" › " in item["alley"] for item in data["items"])
                        self.entry_tuyen.configure(catalog=data)
                        self.entry_tuyen.select_all()
                        count = len(data["items"])
                        schema = ("tenDuong + tenHem" + (" + tenNgach" if self.schema_ngach else "")
                                  if data["hierarchical"] else "tenDuong (dữ liệu cũ)")
                        self.field_hint.configure(text=f"{count} tuyến chung · Schema {schema}." if count else "Không có khóa tuyến chung. Hãy kiểm tra lại tên ở hai lớp.")
                        if self.page == "map":
                            self.tai_ban_do("goc")
                    self.cap_nhat_san_sang()
                else:
                    kind, generation = token
                    source = self.sources[kind]
                    if generation != source["generation"]:
                        continue
                    if error:
                        source["hint"].configure(text=f"Không đọc được dữ liệu: {error}", text_color=ERROR)
                        self.ghi_log(error)
                    elif event == "layers":
                        source["layers"] = data
                        source["layer"].configure(values=data, state="readonly" if data else "disabled")
                        keys = ("thua", "parcel") if kind == "thua" else ("duong", "road")
                        matches = [name for name in data if any(key in name.casefold() for key in keys)]
                        selected = data[0] if len(data) == 1 else matches[0] if len(matches) == 1 else ""
                        source["layer"].set(selected)
                        source["hint"].configure(text="Hãy chọn layer trong danh sách." if data else "Không đọc được layer. Kiểm tra đường dẫn và định dạng dữ liệu.")
                        if selected:
                            self.tai_truong(kind)
                    elif event == "fields":
                        data, geometry_text = data
                        source["fields"] = data
                        source["ready"] = FIELD_ROUTE in data
                        if source["ready"]:
                            suffix = "".join(f" + {field}" for field in (FIELD_ALLEY, FIELD_NGACH)
                                             if field in data)
                            kind_text = f" · {geometry_text}" if geometry_text else ""
                            source["hint"].configure(text=f"✓ Sẵn sàng · tenDuong{suffix}{kind_text}",
                                                     text_color=SUCCESS)
                        else:
                            message = "Thiếu trường bắt buộc 'tenDuong'. Hãy chuẩn hóa dữ liệu trước khi chạy."
                            source["hint"].configure(text=message, text_color=ERROR)
                            self.field_hint.configure(text=message)
                            self.ghi_log(f"Lớp {'thửa' if kind == 'thua' else 'đường'}: {message}")
                        if self.truong_hop_le():
                            self.tai_gia_tri()
                    self.cap_nhat_san_sang()
        except queue.Empty:
            pass
        self.queue_after = self.after(100, self.doc_hang_doi)

    def chon_output(self):
        shp = self.format_seg.get() == "SHP"
        path = filedialog.asksaveasfilename(
            title="Lưu kết quả đánh số nhà", defaultextension=".shp" if shp else ".gpkg",
            filetypes=[("Shapefile", "*.shp"), ("GeoPackage", "*.gpkg")] if shp else
            [("GeoPackage", "*.gpkg"), ("Shapefile", "*.shp")])
        if path:
            self.format_seg.set("SHP" if path.lower().endswith(".shp") else "GPKG")
            self.output_var.set(path)

    def bat_dau(self):
        if self.dang_chay or self.value_loading or self.check_loading:
            return
        if not self.truong_hop_le():
            messagebox.showerror("Thiếu cấu hình", "Hãy chọn hai lớp có trường bắt buộc 'tenDuong'.")
            return
        house, road = self.sources["thua"], self.sources["duong"]
        params = dict(
            house_path=house["path"].get().strip(), house_layer=house["layer"].get(),
            road_path=road["path"].get().strip(), road_layer=road["layer"].get(),
            tuyen=self.entry_tuyen.get_manual_text(),
            route_keys=self.entry_tuyen.get_route_keys(),
            huong_tuyen=dict(self.huong_tuyen),
            tu_so_hem=self.so_hem_var.get(),
            truong_ra_soat=self.ra_soat_var.get(),
            out_path=self.output_var.get().strip(),
        )
        out = params["out_path"]
        if os.path.splitext(out)[1].lower() not in (".shp", ".gpkg"):
            messagebox.showerror("Sai nơi lưu", "Chọn file kết quả .gpkg hoặc .shp.")
            return
        normalize = lambda path: os.path.normcase(os.path.realpath(path))
        for kind in ("house", "road"):
            source_path = params[f"{kind}_path"]
            if not os.path.exists(source_path):
                messagebox.showerror("Sai dữ liệu", f"Không tìm thấy dữ liệu:\n{source_path}")
                return
            if normalize(out) == normalize(source_path) or (la_gdb(source_path) and normalize(out).startswith(normalize(source_path) + os.sep)):
                messagebox.showerror("Sai nơi lưu", "File kết quả không được ghi đè hoặc nằm trong nguồn đầu vào.")
                return
        if normalize(params["house_path"]) == normalize(params["road_path"]) and params["house_layer"] == params["road_layer"]:
            messagebox.showerror("Chọn sai layer", "Lớp thửa và lớp đường đang trỏ đến cùng một layer.")
            return
        self.dang_chay = True
        self.btn_run.configure(state="disabled", text="Đang xử lý…")
        self.btn_check.configure(state="disabled")
        self.status_label.configure(text="Đang đánh số")
        self.status_dot.configure(fg_color=ACCENT)
        self.btn_open.configure(state="disabled")
        self.saved_states = [(w, w.cget("state")) for w in self.controls + [self.entry_tuyen] +
                             [s["layer"] for s in self.sources.values()]]
        for widget, _ in self.saved_states:
            widget.configure(state="disabled")
        self.progress.configure(mode="indeterminate")
        self.progress.start()
        schema = "".join([FIELD_ROUTE] + [f" + {field}" for field in (FIELD_ALLEY, FIELD_NGACH)
                                          if field in house["fields"]])
        self.ghi_log(f"Trường chuẩn: {schema} ở cả hai lớp")
        self.ghi_log(f"Phạm vi: {self.value_var.get().strip() or 'Tất cả'}")
        def run():
            chay_danh_so(**params, log=lambda text: self.hang_doi.put(("log", None, text, None)))
            return out
        self.chay_nen("run", None, run)

    def ket_thuc(self, out_path, error):
        self.dang_chay = False
        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress.set(0 if error else 1)
        for widget, state in self.saved_states:
            widget.configure(state=state)
        self.btn_run.configure(text="Bắt đầu đánh số  →")
        self.cap_nhat_san_sang()
        self.status_label.configure(text="Cần kiểm tra" if error else "Hoàn thành")
        self.status_dot.configure(fg_color=ERROR if error else SUCCESS)
        if error:
            self.ghi_log(f"Lỗi: {error}")
            messagebox.showerror("Lỗi xử lý", rut_gon_loi(error))
        else:
            self.output_hien_tai = out_path
            self.ket_qua_ban_do = out_path
            self.map_view.set_result_available(True)
            self.btn_open.configure(state="normal")
            self.ghi_log(f"Đã lưu: {out_path}")
            if self.page == "map":
                self.tai_ban_do("ket_qua")
            messagebox.showinfo("Hoàn thành", "Đã đánh số nhà và xuất dữ liệu thành công.\n"
                                              "Bấm Xem bản đồ để xem kết quả.")

    def ghi_log(self, text):
        line = f"{datetime.now():%H:%M:%S}  {text}"
        self.log_lines.append(line)
        self.txt_log.configure(state="normal")
        self.txt_log.insert(tk.END, line + "\n")
        self.txt_log.see(tk.END)
        self.txt_log.configure(state="disabled")

    def mo_thu_muc_ket_qua(self):
        if self.output_hien_tai:
            try:
                os.startfile(os.path.dirname(os.path.abspath(self.output_hien_tai)))
            except OSError as exc:
                messagebox.showerror("Không mở được thư mục", str(exc))

    def destroy(self):
        if getattr(self, "queue_after", None):
            self.after_cancel(self.queue_after)
            self.queue_after = None
        for source in self.sources.values():
            if source["pending"]:
                self.after_cancel(source["pending"])
                source["pending"] = None
        super().destroy()


if __name__ == "__main__":
    AppDanhSoNha().mainloop()
