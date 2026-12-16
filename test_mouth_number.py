# -*- coding: utf-8 -*-
"""Unnumbered alleys take the number of the house just before their mouth."""
import tempfile
import unittest
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.affinity import rotate
from shapely.geometry import LineString, Point, box

from alley_numbering import route_preview
from app_service import COT_RA_SOAT, chay_danh_so, kiem_tra_du_lieu
from core_housenumber import COL_LY_DO_SO_HEM, COL_SO_CU, COL_SONHA, COL_TEN_HEM_MOI, process
from test_point_parcels import CRS, LANE, STREET, as_points, lane_parcels

# Main road runs north to south: e0..e9 are 1, 3…19 and w0..w9 are 2, 4…20.
EAST_GAP = 173.5  # between e0 and e1
WEST_GAP = 101.5  # between w4 and w5


def scene(alleys, road=STREET, points=True):
    """alleys: {name: (side +1 east / -1 west, y)}; two houses each, 1 on the left and 2 on the right."""
    houses = lane_parcels()
    houses["tenHem"] = ""
    rows, lines = [], [("A", "", road)]
    for name, (side, y) in alleys.items():
        for ten, offset in (("trai", 6 * side), ("phai", -6 * side)):
            rows.append(("A", f"{name}-{ten}", name, box(side * 50 - 3, y + offset - 3, side * 50 + 3, y + offset + 3)))
        lines.append(("A", name, LineString([(0, y), (side * 100, y)]) if road is LANE
                      else box(min(side * 3, side * 100), y - 1, max(side * 3, side * 100), y + 1)))
    extra = gpd.GeoDataFrame(rows, columns=["tenDuong", "ten", "tenHem", "geometry"], crs=CRS)
    houses = gpd.GeoDataFrame(pd.concat([houses, extra], ignore_index=True), crs=CRS)
    roads = gpd.GeoDataFrame(lines, columns=["tenDuong", "tenHem", "geometry"], crs=CRS)
    return (as_points(houses) if points else houses), roads


def run(houses, roads, **kwargs):
    out = process(houses, roads, verbose=False, tu_so_hem=True, **kwargs)
    return dict(zip(out["ten"], out[COL_SONHA])), out.set_index("ten")


class MouthNumberTests(unittest.TestCase):
    def test_house_before_the_mouth_on_the_alley_side(self):
        for road in (LANE, STREET):
            for points in (True, False):
                so, out = run(*scene({"Hẻm X": (1, EAST_GAP), "Hẻm Y": (-1, WEST_GAP)}, road, points))
                self.assertEqual((so["e0"], so["w4"]), ("1", "10"))
                self.assertEqual((so["Hẻm X-trai"], so["Hẻm X-phai"]), ("1/1", "1/2"))
                self.assertEqual((so["Hẻm Y-trai"], so["Hẻm Y-phai"]), ("10/1", "10/2"))
                self.assertEqual(out.loc["Hẻm Y-trai", COL_TEN_HEM_MOI], "Hẻm 10")
                self.assertTrue(pd.isna(out.loc["w4", COL_TEN_HEM_MOI]))
                self.assertEqual(set(out[COL_LY_DO_SO_HEM]), {""})

    def test_reversed_road_uses_the_house_on_the_other_side_of_the_mouth(self):
        for road in (LANE, STREET):
            so, _ = run(*scene({"Hẻm X": (1, EAST_GAP), "Hẻm Y": (-1, WEST_GAP)}, road),
                        huong_chon={("a", ""): "N-B"})
            self.assertEqual((so["e1"], so["w5"]), ("18", "9"))
            self.assertEqual((so["Hẻm X-trai"], so["Hẻm Y-trai"]), ("18/1", "9/1"))

    def test_every_road_angle(self):
        for road in (LANE, STREET):
            houses, roads = scene({"Hẻm X": (1, EAST_GAP), "Hẻm Y": (-1, WEST_GAP)}, road)
            for angle in range(0, 360, 30):
                turned = [table.set_geometry([rotate(g, angle, origin=(0, 0)) for g in table.geometry], crs=CRS)
                          for table in (houses, roads)]
                so, _ = run(*turned)
                from_north = int(so["e0"]) < int(so["e9"])
                self.assertEqual(so["Hẻm X-trai"], so["e0" if from_north else "e1"] + "/1", angle)
                self.assertEqual(so["Hẻm Y-trai"], so["w4" if from_north else "w5"] + "/1", angle)

    def test_road_drawn_in_pieces_and_around_a_corner(self):
        corner = LineString([(0, 200), (0, 0), (300, 0)])
        pieces = [LineString([(300, 0), (90, 0)]), LineString([(0, 120), (0, 200)]),
                  LineString([(0, 120), (0, 0), (90, 0)])]
        rows = [("A", f"n{i}", "", Point(10, 180 - 30 * i)) for i in range(5)]
        rows += [("A", f"s{i}", "", Point(60 + 40 * i, 10)) for i in range(5)]
        rows += [("A", "hem", "Hẻm X", Point(124, 60)), ("A", "goc", "Hẻm G", Point(-40, 5))]
        rows += [("A", f"t{i}", "", Point(-10, 150 - 60 * i)) for i in range(2)]
        houses = gpd.GeoDataFrame(rows, columns=["tenDuong", "ten", "tenHem", "geometry"], crs=CRS)
        alleys = [("A", "Hẻm X", LineString([(120, 0), (120, 90)])), ("A", "Hẻm G", LineString([(0, 0), (-90, 0)]))]
        for lines in ([corner], pieces):
            roads = gpd.GeoDataFrame([("A", "", line) for line in lines] + alleys,
                                     columns=["tenDuong", "tenHem", "geometry"], crs=CRS)
            so, _ = run(houses, roads)
            forward = int(so["n0"]) < int(so["n4"])
            self.assertEqual(so["hem"].split("/")[0], so["s1" if forward else "s2"])
            if forward:
                self.assertEqual(so["goc"].split("/")[0], so["t1"])

    def test_no_house_before_the_mouth_falls_back_to_the_next_one(self):
        for road in (LANE, STREET):
            so, out = run(*scene({"Hẻm X": (1, 196)}, road))
            self.assertEqual(so["Hẻm X-trai"], "1/1")
            self.assertIn("đứng sau miệng hẻm", out.loc["Hẻm X-trai", COL_LY_DO_SO_HEM])

    def test_no_house_on_that_side_keeps_plain_numbers(self):
        houses, roads = scene({"Hẻm X": (1, EAST_GAP)}, LANE)
        so, out = run(houses[~houses["ten"].str.startswith("e")], roads)
        self.assertEqual(so["Hẻm X-trai"], "1")
        self.assertTrue(pd.isna(out.loc["Hẻm X-trai", COL_TEN_HEM_MOI]))
        self.assertIn("không có căn nào cùng phía", out.loc["Hẻm X-trai", COL_LY_DO_SO_HEM])

    def test_two_alleys_with_the_same_number_are_flagged(self):
        so, out = run(*scene({"Hẻm X": (1, EAST_GAP), "Hẻm 1": (1, 119.5)}, LANE))
        self.assertEqual((so["Hẻm X-trai"], so["Hẻm 1-trai"]), ("1/1", "1/1"))
        self.assertIn("Trùng số hẻm 1 với Hẻm 1", out.loc["Hẻm X-trai", COL_LY_DO_SO_HEM])
        self.assertEqual(out.loc["Hẻm 1-trai", COL_LY_DO_SO_HEM], "")

    def test_numbered_alley_keeps_its_number(self):
        so, out = run(*scene({"Hẻm 236": (-1, WEST_GAP)}))
        self.assertEqual(so["Hẻm 236-trai"], "236/1")
        self.assertTrue(pd.isna(out.loc["Hẻm 236-trai", COL_TEN_HEM_MOI]))

    def test_existing_numbers_on_the_road_and_in_the_alley(self):
        houses, roads = scene({"Hẻm Y": (-1, WEST_GAP)}, LANE)
        houses[COL_SO_CU] = houses["ten"].map({"w4": "60", "Hẻm Y-trai": "60/7"})
        so, _ = run(houses, roads)
        self.assertEqual((so["w4"], so["Hẻm Y-trai"], so["Hẻm Y-phai"]), ("60", "60/7", "60/2"))

    def test_names_without_the_alley_field(self):
        houses, roads = scene({"Hẻm Xanh": (-1, WEST_GAP)}, LANE)
        for table in (houses, roads):
            hem = table["tenHem"] != ""
            table["tenDuong"] = "Đường A"
            table.loc[hem, "tenDuong"] = "Hẻm Đường A"
        so, _ = run(houses.drop(columns="tenHem"), roads.drop(columns="tenHem"))
        self.assertEqual(so["Hẻm Xanh-trai"], "10/1")

    def test_switched_off_changes_nothing(self):
        houses, roads = scene({"Hẻm X": (1, EAST_GAP)})
        out = process(houses, roads, verbose=False)
        self.assertEqual(dict(zip(out["ten"], out[COL_SONHA]))["Hẻm X-trai"], "1")
        self.assertNotIn(COL_TEN_HEM_MOI, out.columns)
        on = process(houses, roads, verbose=False, tu_so_hem=True)
        self.assertEqual(list(on["ten"]), list(out["ten"]))

    def test_main_road_must_be_in_the_selected_scope(self):
        houses, roads = scene({"Hẻm X": (1, EAST_GAP)})
        only_alley = [("a", "hẻm x")]
        report = kiem_tra_du_lieu(houses, roads, route_keys=only_alley, tu_so_hem=True)
        self.assertIn("cần chọn cả đường chính", "\n".join(report["errors"]))
        self.assertEqual(kiem_tra_du_lieu(houses, roads, route_keys=only_alley)["errors"], [])
        report = kiem_tra_du_lieu(houses, roads, tu_so_hem=True)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["alley_routes"][0]["prefix"], "Theo căn đầu hẻm")

    def test_full_run_writes_names_reasons_and_log(self):
        houses, roads = scene({"Hẻm X": (1, 196), "Hẻm Y": (-1, WEST_GAP)}, LANE)
        with tempfile.TemporaryDirectory() as folder:
            source = str(Path(folder) / "nguon.gpkg")
            houses.to_file(source, layer="nha", driver="GPKG")
            roads.to_file(source, layer="duong", driver="GPKG")
            for name in ("ra.gpkg", "ra.shp"):
                log = []
                target = str(Path(folder) / name)
                chay_danh_so(source, "nha", source, "duong", "", target, log=log.append, tu_so_hem=True)
                out = gpd.read_file(target).set_index("ten")
                self.assertEqual(out.loc["Hẻm Y-trai", COL_TEN_HEM_MOI], "Hẻm 10")
                self.assertIn("đứng sau miệng hẻm", out.loc["Hẻm X-trai", COT_RA_SOAT])
                self.assertNotIn(COL_LY_DO_SO_HEM, out.columns)
                self.assertIn("Số hẻm · A › Hẻm Y → Hẻm 10", log)

    def test_preview_text(self):
        self.assertIn("căn đầu hẻm", route_preview("Hẻm A1.4", True))
        self.assertIn("18/1", route_preview("Hẻm 18", True))


if __name__ == "__main__":
    unittest.main()
