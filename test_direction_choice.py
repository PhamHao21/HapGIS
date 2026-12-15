# -*- coding: utf-8 -*-
"""Numbering direction chosen by the user for single main roads."""
import tempfile
import unittest
from pathlib import Path

import customtkinter as ctk
import geopandas as gpd
import pandas as pd
from shapely.affinity import rotate
from shapely.geometry import LineString, box

from app_service import chay_danh_so, huong_cac_tuyen, kiem_tra_du_lieu
from core_housenumber import (
    COL_HUONG, COL_SO_CU, COL_SONHA, HUONG_NGUOC, TEN_HUONG, huong_dung_duoc, process,
)
from test_route_hierarchy import hierarchy_fixture
from test_point_parcels import CRS, LANE, STREET, as_points, lane_parcels
from ui_widgets import DirectionDialog

A = ("a", "")


def lane(road=STREET):
    return lane_parcels(), gpd.GeoDataFrame({"tenDuong": ["A"]}, geometry=[road], crs=CRS)


def so_nha(out):
    return dict(zip(out["ten"], out[COL_SONHA].astype(int)))


class DirectionChoiceTests(unittest.TestCase):
    def check_reversed(self, houses, roads):
        out = process(houses, roads, verbose=False, huong_chon={A: "N-B"})
        so = so_nha(out)
        # South to north: the west row is on the left hand, so it becomes odd.
        self.assertEqual([so[f"w{i}"] for i in reversed(range(10))], list(range(1, 20, 2)))
        self.assertEqual([so[f"e{i}"] for i in reversed(range(10))], list(range(2, 21, 2)))
        self.assertEqual(set(out[COL_HUONG]), {"N-B"})

    def test_reverse_on_polygon_centerline_and_points(self):
        for road in (STREET, LANE):
            houses, roads = lane(road)
            self.check_reversed(houses, roads)
            self.check_reversed(as_points(houses), roads)

    def test_choosing_the_automatic_direction_changes_nothing(self):
        houses, roads = lane()
        self.assertEqual(huong_cac_tuyen(houses, roads)[A][0], "B-N")
        auto = process(houses, roads, verbose=False)
        chosen = process(houses, roads, verbose=False, huong_chon={A: "B-N"})
        pd.testing.assert_frame_equal(pd.DataFrame(auto), pd.DataFrame(chosen))

    def test_every_direction_starts_at_its_own_end(self):
        # Road axis 0..170 degrees; the first house must be on the side the name starts from.
        toward_start = {"T-D": (-1, 0), "D-T": (1, 0), "B-N": (0, 1), "N-B": (0, -1),
                        "DB-TN": (1, 1), "TN-DB": (-1, -1), "DN-TB": (1, -1), "TB-DN": (-1, 1)}
        for turn in range(0, 180, 10):
            houses, roads = lane(LANE)
            for table in (houses, roads):
                table.geometry = [rotate(g, turn, origin=(0, 100)) for g in table.geometry]
            goc = huong_cac_tuyen(houses, roads)[A][1]
            for huong in huong_dung_duoc(goc):
                out = process(houses, roads, verbose=False, huong_chon={A: huong}).set_index(COL_SONHA)
                dau, cuoi = (out.geometry.loc[n].centroid for n in ("1", "19"))
                x, y = toward_start[huong]
                self.assertGreater((dau.x - cuoi.x) * x + (dau.y - cuoi.y) * y, 0, (turn, huong))

    def test_each_road_keeps_its_own_direction(self):
        houses, roads = lane()
        other_h, other_r = houses.copy(), roads.copy()
        for table in (other_h, other_r):
            table["tenDuong"] = "B"
            table.geometry = table.geometry.translate(500, 0)
        both_h = pd.concat([houses, other_h], ignore_index=True)
        both_r = pd.concat([roads, other_r], ignore_index=True)
        out = process(both_h, both_r, verbose=False, huong_chon={A: "N-B"})
        self.assertEqual(so_nha(out[out.tenDuong == "A"])["w9"], 1)
        self.assertEqual(so_nha(out[out.tenDuong == "B"])["e0"], 1)

    def test_existing_numbers_follow_the_chosen_direction(self):
        houses, roads = lane()
        houses[COL_SO_CU] = None
        houses.loc[houses.ten == "w7", COL_SO_CU] = "21"
        houses.loc[houses.ten == "w4", COL_SO_CU] = "65"
        so = so_nha(process(houses, roads, verbose=False, huong_chon={A: "N-B"}))
        self.assertEqual([so[f"w{i}"] for i in (9, 8, 7, 6, 5, 4, 3)], [1, 3, 21, 23, 25, 65, 67])

    def test_perpendicular_direction_is_an_error(self):
        houses, roads = lane()
        errors = kiem_tra_du_lieu(houses, roads, huong_tuyen={A: "T-D"})["errors"]
        self.assertTrue(any("vuông góc" in e and "Bắc → Nam" in e for e in errors), errors)
        with self.assertRaises(ValueError):
            process(houses, roads, verbose=False, huong_chon={A: "T-D"})

    def test_alley_direction_is_an_error_and_alleys_are_not_listed(self):
        houses, roads = hierarchy_fixture()
        alley = next(key for key in kiem_tra_du_lieu(houses, roads)["_alley_contexts"])
        self.assertNotIn(alley, huong_cac_tuyen(houses, roads))
        errors = kiem_tra_du_lieu(houses, roads, huong_tuyen={alley: "N-B"})["errors"]
        self.assertTrue(any("miệng hẻm" in e for e in errors), errors)

    def test_run_from_files_writes_chosen_direction(self):
        houses, roads = lane()
        with tempfile.TemporaryDirectory() as tmp:
            source, out_path, log = Path(tmp) / "s.gpkg", Path(tmp) / "out.shp", []
            houses.to_file(source, layer="nha", driver="GPKG")
            roads.to_file(source, layer="duong", driver="GPKG")
            chay_danh_so(str(source), "nha", str(source), "duong", "", str(out_path),
                         log=log.append, huong_tuyen={A: "N-B"})
            self.assertEqual(set(gpd.read_file(out_path)[COL_HUONG]), {"N-B"})
            self.assertTrue(any("Nam → Bắc (tự động: Bắc → Nam)" in line for line in log), log)


class DirectionDialogTests(unittest.TestCase):
    def test_reverse_pick_and_reset(self):
        root = ctk.CTk()
        root.withdraw()
        try:
            items = [{"key": (name, ""), "label": name.upper()} for name in ("a", "b")]
            applied = []
            dialog = DirectionDialog(root, items, {}, applied.append)
            self.assertEqual(str(dialog.btn_reverse["state"]), "disabled")
            dialog.set_auto({("a", ""): ("B-N", 90.0), ("b", ""): ("D-T", 0.0)})
            dialog.tree.selection_set("0")
            dialog.update()
            self.assertNotIn(TEN_HUONG["T-D"], dialog.direction["values"])
            dialog.reverse()
            self.assertEqual(dialog.chosen, {("a", ""): "N-B"})
            dialog.reverse()  # Back to the automatic direction.
            self.assertEqual(dialog.chosen, {})
            dialog.tree.selection_set("0", "1")
            dialog.update()
            # Only the diagonals suit both a north-south and an east-west road.
            self.assertEqual(list(dialog.direction["values"]),
                             [TEN_HUONG[c] for c in ("DB-TN", "TN-DB", "DN-TB", "TB-DN")])
            dialog.reverse()
            dialog.tree.selection_set("1")
            dialog.update()
            dialog.direction.set(TEN_HUONG["TB-DN"])
            dialog._pick()
            dialog.apply()
            self.assertEqual(applied, [{("a", ""): "N-B", ("b", ""): "TB-DN"}])
        finally:
            for timer in root.tk.call("after", "info"):
                root.after_cancel(timer)
            root.destroy()

    def test_every_direction_has_an_opposite(self):
        self.assertEqual({HUONG_NGUOC[HUONG_NGUOC[code]] for code in TEN_HUONG}, set(TEN_HUONG))


if __name__ == "__main__":
    unittest.main()
