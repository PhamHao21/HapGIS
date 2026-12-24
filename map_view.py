# -*- coding: utf-8 -*-
"""Màn hình bản đồ xem trước: vẽ thửa và đường lên Canvas của tkinter, không cần thư viện bản đồ."""
import math
import tkinter as tk

import customtkinter as ctk
import numpy as np
import shapely

import theme as T
from app_service import doc_nguon
from route_catalog import FIELD_ALLEY, FIELD_NGACH, normalize_name

TRUONG_SO = "soNha_ht"
TRUONG_RA_SOAT = "canRaSoat"
TRUONG_THONG_TIN = ("soNha_ht", "tenDuong", "tenHem", "tenNgach", "traiPhai", "canRaSoat",
                    "tenHemMoi", "tenNgachMoi", "soTo", "soThua", "soNhaCu")
MAX_NHAN = 20000  # quá số thửa này thì không tạo nhãn số nhà
R = 5  # bán kính chấm điểm nhà (pixel)

# Màu tô theo trạng thái thửa: (nền, viền), mỗi màu là cặp (sáng, tối).
MAU_THUA = {
    "goc": (("#DDE1E7", "#343943"), ("#98A1AE", "#5E6570")),
    "co_so": (("#BFE6CC", "#24543A"), ("#4E9E6B", "#5DB27E")),
    "ra_soat": (("#FADB8C", "#5E4914"), ("#C98A16", "#D9A441")),
    "chua_so": (("#F6BDB6", "#5A2622"), ("#D2574B", "#E07A70")),
}
MAU_DUONG = {"duong": (("#8E97A4", "#77808D"), 3), "hem": (("#BCC3CD", "#575D68"), 2)}
TEN_TRANG_THAI = {"goc": "Thửa", "co_so": "Đã có số", "ra_soat": "Cần rà soát", "chua_so": "Chưa có số"}


def _o_trong(value):
    return value is None or (isinstance(value, float) and math.isnan(value)) or str(value).strip() in ("", "None", "nan")


def _cac_phan(geometry):
    """Tách hình học thành các phần vẽ được: ('poly'|'line'|'point', mảng tọa độ)."""
    if geometry is None or geometry.is_empty:
        return []
    kind = geometry.geom_type
    if kind == "Polygon":
        return [("poly", np.asarray(geometry.exterior.coords)[:, :2])]
    if kind == "LineString":
        return [("line", np.asarray(geometry.coords)[:, :2])]
    if kind == "Point":
        return [("point", np.asarray(geometry.coords)[:, :2])]
    if hasattr(geometry, "geoms"):
        return [part for item in geometry.geoms for part in _cac_phan(item)]
    return []


def _khoang_cach_gan_nhat(points, kx):
    """Trung vị khoảng cách từ mỗi điểm tới điểm gần nhất (lấy mẫu tối đa 1500 điểm)."""
    if len(points) < 2:
        return 0.0
    points = points * np.array([kx, 1.0])
    sample = points[np.linspace(0, len(points) - 1, min(len(points), 1500)).astype(int)]
    nearest = np.full(len(sample), np.inf)
    for start in range(0, len(points), 2000):
        block = points[start:start + 2000]
        dist = np.hypot(sample[:, None, 0] - block[None, :, 0], sample[:, None, 1] - block[None, :, 1])
        dist[dist == 0] = np.inf
        nearest = np.minimum(nearest, dist.min(axis=1))
    nearest = nearest[np.isfinite(nearest)]
    return float(np.median(nearest)) if len(nearest) else 0.0


def doc_ban_do(house_path, house_layer, road_path, road_layer, out_path=None):
    """
    Đọc dữ liệu để vẽ: dữ liệu gốc, hoặc file kết quả nếu có out_path.
    Trả về dữ liệu thuần (không có widget) để chạy trong luồng nền.
    """
    houses = doc_nguon(out_path) if out_path else doc_nguon(house_path, house_layer or None)
    roads = doc_nguon(road_path, road_layer or None)
    if houses.crs is not None and roads.crs is not None and roads.crs != houses.crs:
        roads = roads.to_crs(houses.crs)
    houses = houses[houses.geometry.notna() & ~houses.geometry.is_empty]
    roads = roads[roads.geometry.notna() & ~roads.geometry.is_empty]
    if houses.empty and roads.empty:
        raise ValueError("Dữ liệu không có hình học để vẽ.")

    bounds = np.array([g.total_bounds for g in (houses.geometry, roads.geometry) if len(g)])
    minx, miny = bounds[:, 0].min(), bounds[:, 1].min()
    maxx, maxy = bounds[:, 2].max(), bounds[:, 3].max()
    # Tọa độ độ (kinh, vĩ): co trục x theo vĩ độ để hình không bị bè ngang.
    kx = math.cos(math.radians((miny + maxy) / 2)) if houses.crs is not None and houses.crs.is_geographic else 1.0
    span = max((maxx - minx) * kx, maxy - miny, 1e-9)
    if len(houses) > 20000:
        tolerance = span / 4000
        houses = houses.assign(geometry=houses.geometry.simplify(tolerance))

    ket_qua = bool(out_path)
    co_ra_soat = TRUONG_RA_SOAT in houses.columns
    fields = [f for f in TRUONG_THONG_TIN if f in houses.columns]
    so = houses[TRUONG_SO].tolist() if TRUONG_SO in houses.columns else [None] * len(houses)
    ra_soat = houses[TRUONG_RA_SOAT].tolist() if co_ra_soat else [None] * len(houses)
    records = houses[fields].to_dict("records")
    parcels, sizes = [], []
    for geometry, number, review, info in zip(houses.geometry, so, ra_soat, records):
        if not ket_qua:
            status = "goc"
        elif _o_trong(number):
            status = "chua_so"
        elif not _o_trong(review):
            status = "ra_soat"
        else:
            status = "co_so"
        parts = _cac_phan(geometry)
        if not parts:
            continue
        x0, y0, x1, y1 = geometry.bounds
        sizes.append(max((x1 - x0) * kx, y1 - y0))
        point = geometry.representative_point() if geometry.geom_type != "Point" else geometry
        parcels.append(dict(
            parts=parts, status=status, label="" if _o_trong(number) else str(number),
            anchor=(point.x, point.y), info={k: ("" if _o_trong(v) else str(v)) for k, v in info.items()},
        ))
    size = float(np.median(sizes)) if sizes else span / 50
    if size <= 0:  # lớp điểm: lấy khoảng cách tới nhà gần nhất
        size = _khoang_cach_gan_nhat(np.array([p["anchor"] for p in parcels]), kx) or span / 50

    alley = roads[FIELD_ALLEY].tolist() if FIELD_ALLEY in roads.columns else [None] * len(roads)
    lines = [dict(parts=_cac_phan(g), kind="duong" if _o_trong(a) else "hem")
             for g, a in zip(roads.geometry, alley)]

    stats = {}
    if ket_qua:
        counts = {key: sum(p["status"] == key for p in parcels) for key in ("co_so", "ra_soat", "chua_so")}
        numbered = houses[[not _o_trong(v) for v in so]] if TRUONG_SO in houses.columns else houses.iloc[0:0]
        dup = 0
        if len(numbered) and "tenDuong" in numbered.columns:
            keys = numbered["tenDuong"].map(normalize_name) + "|" + numbered[TRUONG_SO].astype(str).str.strip()
            dup = int((keys.value_counts() > 1).sum())
        stats = {"Đã có số": counts["co_so"], "Cần rà soát": counts["ra_soat"],
                 "Chưa có số": counts["chua_so"], "Số trùng": dup}
    else:
        stats = {"Thửa": len(parcels), "Đoạn đường": sum(l["kind"] == "duong" for l in lines),
                 "Đoạn hẻm": sum(l["kind"] == "hem" for l in lines)}
        if FIELD_NGACH in roads.columns:
            stats["Có tenNgach"] = int(sum(not _o_trong(v) for v in roads[FIELD_NGACH]))
    # Khung nhìn ban đầu ôm lớp thửa: lớp đường thường phủ cả xã, rộng hơn nhiều vùng đánh số.
    fit = tuple(houses.total_bounds) if len(houses) else (minx, miny, maxx, maxy)
    return dict(mode="ket_qua" if ket_qua else "goc", parcels=parcels, roads=lines,
                bounds=(minx, miny, maxx, maxy), fit_bounds=fit, kx=kx, size=size, stats=stats, has_review=co_ra_soat)


class MapView(ctk.CTkFrame):
    """Bản đồ: kéo để di chuyển, cuộn chuột để phóng, bấm vào thửa để xem thông tin."""

    def __init__(self, master, on_mode=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.on_mode = on_mode
        self.data = None
        self.view = None  # (tỉ lệ, gốc x, gốc y)
        self.item_index = {}
        self.selected = None
        self.drag = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        bar.grid_columnconfigure(1, weight=1)
        self.mode = ctk.CTkSegmentedButton(
            bar, values=["Dữ liệu gốc", "Kết quả"], command=self._doi_che_do, height=30,
            font=T.font(12), selected_color=T.ACCENT, selected_hover_color=T.ACCENT_HOVER,
            unselected_color=T.NEUTRAL, unselected_hover_color=T.NEUTRAL_HOVER,
            fg_color=T.NEUTRAL, text_color=T.INK)
        self.mode.set("Dữ liệu gốc")
        self.mode.grid(row=0, column=0, sticky="w")
        tools = ctk.CTkFrame(bar, fg_color="transparent")
        tools.grid(row=0, column=2, sticky="e")
        self.layer_vars = {}
        for name, tag in (("Thửa", "parcel"), ("Đường", "road"), ("Số nhà", "label")):
            var = ctk.BooleanVar(self, True)
            self.layer_vars[tag] = var
            ctk.CTkCheckBox(tools, text=name, variable=var, command=self._an_hien, width=20,
                            checkbox_width=16, checkbox_height=16, border_width=1, font=T.font(12),
                            fg_color=T.ACCENT, hover_color=T.ACCENT_HOVER, border_color=T.MUTED,
                            text_color=T.INK).pack(side="left", padx=(0, 10))
        for text, command in (("+", lambda: self.zoom(1.4)), ("−", lambda: self.zoom(1 / 1.4)),
                              ("⤢", self.fit)):
            ctk.CTkButton(tools, text=text, width=30, height=30, corner_radius=8, command=command,
                          fg_color=T.NEUTRAL, hover_color=T.NEUTRAL_HOVER, text_color=T.INK,
                          font=T.font(15)).pack(side="left", padx=(4, 0))

        holder = ctk.CTkFrame(self, fg_color=T.CARD, corner_radius=12, border_width=1, border_color=T.BORDER)
        holder.grid(row=1, column=0, sticky="nsew")
        holder.grid_columnconfigure(0, weight=1)
        holder.grid_rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(holder, highlightthickness=0, bd=0, cursor="fleur")
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
        self.message = ctk.CTkLabel(holder, text="Chọn hai lớp dữ liệu để xem bản đồ.", font=T.font(13),
                                    text_color=T.MUTED, fg_color=T.CARD)
        self.message.place(relx=.5, rely=.5, anchor="center")
        self.legend = ctk.CTkFrame(holder, fg_color=T.CARD, corner_radius=8)
        self.legend.place(x=10, rely=1.0, y=-10, anchor="sw")

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        bottom.grid_columnconfigure(0, weight=3, uniform="map_bottom")
        bottom.grid_columnconfigure(1, weight=2, uniform="map_bottom")
        self.info = ctk.CTkFrame(bottom, fg_color=T.CARD, corner_radius=12, border_width=1, border_color=T.BORDER)
        self.info.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.info.configure(height=150)
        self.info.pack_propagate(False)  # giữ cố định để bản đồ không co giãn khi chọn thửa
        self.stats = ctk.CTkFrame(bottom, fg_color=T.CARD, corner_radius=12, border_width=1, border_color=T.BORDER)
        self.stats.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self.stats.configure(height=150)
        self.stats.pack_propagate(False)
        self._hien_thong_tin(None)
        self._hien_thong_ke({})

        self.canvas.bind("<Configure>", self._doi_kich_thuoc)
        self.canvas.bind("<ButtonPress-1>", self._bat_dau_keo)
        self.canvas.bind("<B1-Motion>", self._keo)
        self.canvas.bind("<ButtonRelease-1>", self._tha)
        self.canvas.bind("<MouseWheel>", self._cuon)
        self.apply_theme()

    # ---- trạng thái ----
    def set_mode(self, mode):
        self.mode.set("Kết quả" if mode == "ket_qua" else "Dữ liệu gốc")

    def set_result_available(self, available):
        self.mode.configure(state="normal")
        if not available and self.mode.get() == "Kết quả":
            self.mode.set("Dữ liệu gốc")
        self.result_available = available

    def _doi_che_do(self, value):
        if value == "Kết quả" and not getattr(self, "result_available", False):
            self.mode.set("Dữ liệu gốc")
            self.set_message("Chưa có kết quả. Bấm Bắt đầu đánh số trước.", keep=self.data is not None)
            return
        if self.on_mode:
            self.on_mode("ket_qua" if value == "Kết quả" else "goc")

    def set_message(self, text, keep=False):
        if not keep:
            self.data = None
            self.canvas.delete("all")
            self._hien_thong_tin(None)
            self._hien_thong_ke({})
            self._hien_chu_giai(None)
        self.message.configure(text=text)
        self.message.place(relx=.5, rely=.5, anchor="center")
        if keep:
            self.after(2500, lambda: self.data is not None and self.message.place_forget())

    def show(self, data):
        self.data = data
        self.selected = None
        self.message.place_forget()
        self.set_mode(data["mode"])
        self._hien_thong_tin(None)
        self._hien_thong_ke(data["stats"])
        self._hien_chu_giai(data)
        self.fit()

    # ---- vẽ ----
    def fit(self):
        if not self.data:
            return
        width, height = max(self.canvas.winfo_width(), 50), max(self.canvas.winfo_height(), 50)
        minx, miny, maxx, maxy = self.data.get("fit_bounds", self.data["bounds"])
        x0, _, _, y1 = self.data["bounds"]
        kx = self.data["kx"]
        dx, dy = max((maxx - minx) * kx, 1e-9), max(maxy - miny, 1e-9)
        scale = min(width / dx, height / dy) * 0.92
        # Gốc vẽ là góc trái trên của toàn bộ dữ liệu; dời để khung thửa nằm giữa.
        self.view = (scale, (width - dx * scale) / 2 - (minx - x0) * kx * scale,
                     (height - dy * scale) / 2 - (y1 - maxy) * scale)
        self.redraw()

    def _screen(self, coords):
        scale, ox, oy = self.view
        minx, _, _, maxy = self.data["bounds"]
        xs = ox + (coords[:, 0] - minx) * self.data["kx"] * scale
        ys = oy + (maxy - coords[:, 1]) * scale
        return np.column_stack((xs, ys)).ravel().tolist()

    def redraw(self):
        canvas = self.canvas
        canvas.delete("all")
        self.item_index = {}
        if not self.data or not self.view:
            return
        canvas.configure(bg=T.pick(T.CARD))
        for index, parcel in enumerate(self.data["parcels"]):
            fill, outline = (T.pick(c) for c in MAU_THUA[parcel["status"]])
            for kind, coords in parcel["parts"]:
                flat = self._screen(coords)
                if kind == "poly" and len(flat) >= 6:
                    item = canvas.create_polygon(flat, fill=fill, outline=outline, width=1, tags=("parcel",))
                elif kind == "point":
                    x, y = flat[:2]
                    item = canvas.create_oval(x - R, y - R, x + R, y + R, fill=fill, outline=outline,
                                              width=1.5, tags=("parcel", "point"))
                elif len(flat) >= 4:
                    item = canvas.create_line(flat, fill=outline, width=2, tags=("parcel",))
                else:
                    continue
                self.item_index[item] = index
        for road in self.data["roads"]:
            color, width = MAU_DUONG[road["kind"]]
            color = T.pick(color)
            for kind, coords in road["parts"]:
                flat = self._screen(coords)
                if kind == "poly" and len(flat) >= 6:
                    canvas.create_polygon(flat, fill="", outline=color, width=1.5, tags=("road",))
                elif len(flat) >= 4:
                    canvas.create_line(flat, fill=color, width=width, capstyle="round", tags=("road",))
        if len(self.data["parcels"]) <= MAX_NHAN:
            ink = T.pick(T.INK)
            for parcel in self.data["parcels"]:
                if parcel["label"]:
                    x, y = self._screen(np.array([parcel["anchor"]]))
                    if parcel["parts"][0][0] == "point":
                        # Nhãn của điểm nhà nằm bên phải chấm. Khoảng lùi bằng dấu cách để
                        # giữ nguyên cỡ khi phóng to (Canvas.scale dời cả tọa độ nhãn).
                        canvas.create_text(x, y, text="\u2002\u2002" + parcel["label"], fill=ink, anchor="w",
                                           font=(T.FONT, 9), tags=("label",))
                    else:
                        canvas.create_text(x, y, text=parcel["label"], fill=ink, font=(T.FONT, 9), tags=("label",))
        canvas.tag_raise("label")
        if self.selected is not None:
            self._to_dam(self.selected)
        self._an_hien()

    def _an_hien(self):
        if not self.data:
            return
        for tag, var in self.layer_vars.items():
            show = var.get()
            if tag == "label" and self.view:
                # Nhãn chỉ hiện khi thửa đủ lớn trên màn hình, tránh chữ đè nhau.
                show = show and self.view[0] * self.data["size"] >= 26
            self.canvas.itemconfigure(tag, state="normal" if show else "hidden")

    def apply_theme(self):
        self.canvas.configure(bg=T.pick(T.CARD))
        if self.data:
            self.redraw()

    # ---- tương tác ----
    def zoom(self, factor, cx=None, cy=None):
        if not self.view:
            return
        cx = self.canvas.winfo_width() / 2 if cx is None else cx
        cy = self.canvas.winfo_height() / 2 if cy is None else cy
        scale, ox, oy = self.view
        self.view = (scale * factor, cx + (ox - cx) * factor, cy + (oy - cy) * factor)
        self.canvas.scale("all", cx, cy, factor, factor)
        for item in self.canvas.find_withtag("point"):  # giữ chấm nhà cùng cỡ
            x0, y0, x1, y1 = self.canvas.coords(item)
            x, y = (x0 + x1) / 2, (y0 + y1) / 2
            self.canvas.coords(item, x - R, y - R, x + R, y + R)
        self._an_hien()

    def _cuon(self, event):
        self.zoom(1.25 if event.delta > 0 else 1 / 1.25, event.x, event.y)

    def _bat_dau_keo(self, event):
        self.drag = (event.x, event.y, event.x, event.y)

    def _keo(self, event):
        if not self.drag or not self.view:
            return
        x0, y0, last_x, last_y = self.drag
        dx, dy = event.x - last_x, event.y - last_y
        self.canvas.move("all", dx, dy)
        scale, ox, oy = self.view
        self.view = (scale, ox + dx, oy + dy)
        self.drag = (x0, y0, event.x, event.y)

    def _tha(self, event):
        if not self.drag:
            return
        x0, y0, _, _ = self.drag
        self.drag = None
        if abs(event.x - x0) + abs(event.y - y0) > 4:
            return
        hits = [item for item in self.canvas.find_overlapping(event.x - 2, event.y - 2, event.x + 2, event.y + 2)
                if item in self.item_index]
        if hits:
            self.selected = self.item_index[hits[-1]]
            self.canvas.delete("selected")
            self._to_dam(self.selected)
            self._hien_thong_tin(self.data["parcels"][self.selected])

    def _to_dam(self, index):
        accent = T.pick(T.ACCENT)
        for item, value in self.item_index.items():
            if value == index:
                coords = self.canvas.coords(item)
                if self.canvas.type(item) == "oval":
                    self.canvas.create_oval(coords, outline=accent, width=2, tags=("selected",))
                else:
                    self.canvas.create_line(coords + coords[:2], fill=accent, width=2.5, tags=("selected",))
        self.canvas.tag_raise("label")

    def _doi_kich_thuoc(self, _event):
        if self.data and self.view:
            if getattr(self, "_fit_after", None):
                self.after_cancel(self._fit_after)
            self._fit_after = self.after(200, self.fit)

    # ---- bảng phụ ----
    def _hien_thong_tin(self, parcel):
        for child in self.info.winfo_children():
            child.destroy()
        if parcel is None:
            ctk.CTkLabel(self.info, text="Bấm vào một thửa để xem thông tin.", font=T.font(12),
                         text_color=T.MUTED, anchor="w").pack(fill="x", padx=14, pady=12)
            return
        info = parcel["info"]
        title = info.get(TRUONG_SO) or TEN_TRANG_THAI[parcel["status"]]
        ctk.CTkLabel(self.info, text=f"Thửa đang chọn · {title}", font=T.font(13, True),
                     text_color=T.INK, anchor="w").pack(fill="x", padx=14, pady=(10, 4))
        route = " › ".join(v for v in (info.get("tenDuong"), info.get("tenHem"), info.get("tenNgach")) if v)
        rows = [("Tuyến", route or "—")]
        rows += [(name, info[name]) for name in ("traiPhai", "tenHemMoi", "tenNgachMoi", "canRaSoat",
                                                 "soTo", "soThua") if info.get(name)]
        rows = rows[:5]
        for index, (name, value) in enumerate(rows):
            line = ctk.CTkFrame(self.info, fg_color="transparent")
            line.pack(fill="x", padx=14, pady=(1, 10 if index == len(rows) - 1 else 1))
            ctk.CTkLabel(line, text=name, font=T.font(12), text_color=T.MUTED, width=90, anchor="w").pack(side="left")
            ctk.CTkLabel(line, text=value, font=T.font(12), text_color=T.INK, anchor="w",
                         wraplength=440, justify="left").pack(side="left", fill="x", expand=True)

    def _hien_thong_ke(self, stats):
        for child in self.stats.winfo_children():
            child.destroy()
        if not stats:
            ctk.CTkLabel(self.stats, text="Thống kê hiện sau khi đọc bản đồ.", font=T.font(12),
                         text_color=T.MUTED, anchor="w").pack(fill="x", padx=14, pady=12)
            return
        colors = {"Cần rà soát": T.WARNING, "Chưa có số": T.ERROR, "Số trùng": T.ERROR}
        for index, (name, value) in enumerate(stats.items()):
            line = ctk.CTkFrame(self.stats, fg_color="transparent")
            line.pack(fill="x", padx=14, pady=(10 if index == 0 else 1, 10 if index == len(stats) - 1 else 0))
            ctk.CTkLabel(line, text=name, font=T.font(12), text_color=T.MUTED, anchor="w").pack(side="left")
            color = colors.get(name, T.INK) if value else T.INK
            ctk.CTkLabel(line, text=f"{value:,}", font=T.font(12, True), text_color=color).pack(side="right")

    def _hien_chu_giai(self, data):
        for child in self.legend.winfo_children():
            child.destroy()
        if not data:
            self.legend.place_forget()
            return
        self.legend.place(x=10, rely=1.0, y=-10, anchor="sw")
        keys = ["goc"] if data["mode"] == "goc" else ["co_so", "ra_soat", "chua_so"]
        if data["mode"] == "ket_qua" and not data["has_review"]:
            keys.remove("ra_soat")
        for key in keys:
            fill, outline = MAU_THUA[key]
            ctk.CTkFrame(self.legend, width=12, height=12, corner_radius=3, fg_color=fill,
                         border_width=1, border_color=outline).pack(side="left", padx=(8, 4), pady=6)
            ctk.CTkLabel(self.legend, text=TEN_TRANG_THAI[key], font=T.font(11), text_color=T.MUTED).pack(side="left")
        for key, name in (("duong", "Đường"), ("hem", "Hẻm")):
            ctk.CTkLabel(self.legend, text="━━", font=T.font(11, True),
                         text_color=MAU_DUONG[key][0]).pack(side="left", padx=(10, 4))
            ctk.CTkLabel(self.legend, text=name, font=T.font(11), text_color=T.MUTED).pack(side="left", padx=(0, 8))
