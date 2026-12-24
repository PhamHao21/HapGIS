# -*- coding: utf-8 -*-
"""Màn hình bản đồ: đọc dữ liệu gốc, đọc kết quả và thao tác trên Canvas."""
import gc
import tempfile
import unittest
from pathlib import Path

import customtkinter as ctk

from app_service import chay_danh_so
from map_view import MapView, doc_ban_do
from test_field_mapping import fixtures


class MapDataTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.source = Path(self.tmp.name) / "src.gpkg"
        houses, roads = fixtures()
        houses.to_file(self.source, layer="parcels", driver="GPKG")
        roads.to_file(self.source, layer="roads", driver="GPKG")

    def tearDown(self):
        self.tmp.cleanup()

    def test_source_view_draws_every_parcel_and_road(self):
        data = doc_ban_do(str(self.source), "parcels", str(self.source), "roads")
        self.assertEqual(data["mode"], "goc")
        self.assertEqual(len(data["parcels"]), 4)
        self.assertEqual({p["status"] for p in data["parcels"]}, {"goc"})
        self.assertEqual(len(data["roads"]), 3)
        self.assertEqual(data["stats"]["Thửa"], 4)
        self.assertEqual(data["bounds"], (0.0, -5.0, 90.0, 15.0))

    def test_result_view_colors_by_number_and_review(self):
        out = Path(self.tmp.name) / "out.gpkg"
        chay_danh_so(str(self.source), "parcels", str(self.source), "roads", "", str(out))
        data = doc_ban_do(str(self.source), "parcels", str(self.source), "roads", out_path=str(out))
        self.assertEqual(data["mode"], "ket_qua")
        statuses = [p["status"] for p in data["parcels"]]
        self.assertEqual(len(statuses), 4)
        self.assertEqual(statuses.count("co_so") + statuses.count("ra_soat") + statuses.count("chua_so"), 4)
        numbered = [p for p in data["parcels"] if p["status"] != "chua_so"]
        self.assertTrue(numbered and all(p["label"] for p in numbered))
        self.assertEqual(sum(data["stats"][k] for k in ("Đã có số", "Cần rà soát", "Chưa có số")), 4)
        self.assertEqual(data["stats"]["Số trùng"], 0)
        self.assertTrue(data["has_review"])


class MapWidgetTests(unittest.TestCase):
    def tearDown(self):
        gc.collect()

    def test_draw_zoom_pan_and_select(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "src.gpkg"
            houses, roads = fixtures()
            houses.to_file(source, layer="parcels", driver="GPKG")
            roads.to_file(source, layer="roads", driver="GPKG")
            data = doc_ban_do(str(source), "parcels", str(source), "roads")
        root = ctk.CTk()
        root.geometry("800x600")
        try:
            view = MapView(root)
            view.pack(fill="both", expand=True)
            root.update()
            view.show(data)
            root.update()
            self.assertEqual(len(set(view.item_index.values())), 4)
            scale = view.view[0]
            view.zoom(2)
            self.assertAlmostEqual(view.view[0], scale * 2)
            # Bấm giữa thửa đầu tiên (box 10..20 x 5..15) phải chọn được nó.
            item = next(i for i, index in view.item_index.items() if index == 0)
            x0, y0, x1, y1 = view.canvas.bbox(item)
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            event = type("E", (), {"x": cx, "y": cy})
            view._bat_dau_keo(event)
            view._tha(event)
            self.assertEqual(view.selected, 0)
            self.assertTrue(view.canvas.find_withtag("selected"))
            # Kéo thì không đổi thửa đang chọn, chỉ dời gốc.
            ox = view.view[1]
            view._bat_dau_keo(event)
            view._keo(type("E", (), {"x": cx + 30, "y": cy})())
            view._tha(type("E", (), {"x": cx + 30, "y": cy})())
            self.assertAlmostEqual(view.view[1], ox + 30)
            self.assertEqual(view.selected, 0)
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
