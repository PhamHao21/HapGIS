# -*- coding: utf-8 -*-
"""Ngách (tenNgach): a branch of a hẻm, numbered from its mouth on the hẻm as 18/5/1, 18/5/2…"""
import tempfile
import unittest
from pathlib import Path

import geopandas as gpd
from shapely.geometry import LineString, Point

from alley_numbering import route_preview
from app_service import TRUONG_SO_NHA, COT_RA_SOAT, chay_danh_so, kiem_tra_du_lieu, loc_tuyen
from core_housenumber import COL_LY_DO_SO_HEM, COL_SONHA, COL_TEN_NGACH_MOI, process
from route_catalog import build_route_catalog

CRS = "EPSG:3405"


def scene(hem="18", ngach="5", polygon=False, ngach_road=None):
    """
    Road A runs west-east on y=0; the hẻm goes north from x=100; the ngách leaves the
    hẻm eastwards at y=60. East-side hẻm houses hP12…hP42 stand before the ngách mouth.
    """
    lines = [("A", "", "", LineString([(0, 0), (300, 0)])),
             ("A", hem, "", LineString([(100, 0), (100, 120)])),
             ("A", hem, ngach if ngach_road is None else ngach_road, LineString([(100, 60), (180, 60)]))]
    roads = gpd.GeoDataFrame(lines, columns=["tenDuong", "tenHem", "tenNgach", "geometry"], crs=CRS)
    if polygon:
        roads["geometry"] = [
            LineString([(0, 0), (300, 0)]).buffer(3, cap_style=2),
            LineString([(100, -3), (100, 120)]).buffer(3, cap_style=2),
            LineString([(103, 60), (180, 60)]).buffer(3, cap_style=2),
        ]
    rows = []
    for x in range(20, 300, 20):
        if abs(x - 100) > 8:
            rows += [("A", "", "", f"dN{x}", (x, 8)), ("A", "", "", f"dS{x}", (x, -8))]
    for y in range(12, 120, 10):
        rows.append(("A", hem, "", f"hT{y}", (92, y)))
        if abs(y - 60) > 8:
            rows.append(("A", hem, "", f"hP{y}", (108, y)))
    for x in range(115, 180, 10):
        rows += [("A", hem, ngach, f"nN{x}", (x, 68)), ("A", hem, ngach, f"nS{x}", (x, 52))]
    houses = gpd.GeoDataFrame([row[:4] + (Point(row[4]),) for row in rows],
                              columns=["tenDuong", "tenHem", "tenNgach", "ten", "geometry"], crs=CRS)
    return houses, roads


def run(houses, roads, tu_so_hem=False):
    report = kiem_tra_du_lieu(houses, roads, tu_so_hem=tu_so_hem)
    if report["errors"]:
        raise AssertionError(report["errors"])
    out = process(houses, roads, verbose=False, alley_contexts=report["_alley_contexts"], tu_so_hem=tu_so_hem)
    return dict(zip(out["ten"], out[COL_SONHA])), out.set_index("ten"), report


class NgachTests(unittest.TestCase):
    def test_numbered_ngach_follows_the_hem_number(self):
        for polygon in (False, True):
            for ngach in ("5", 5, "Ngách 5", "ngach5"):
                so, _, report = run(*scene(ngach=ngach, polygon=polygon))
                self.assertEqual((so["hP12"], so["hP42"], so["hP72"]), ("18/2", "18/8", "18/10"))
                # From the mouth eastwards: north (left) odd, south (right) even.
                self.assertEqual((so["nN115"], so["nN125"], so["nS115"], so["nS175"]),
                                 ("18/5/1", "18/5/3", "18/5/2", "18/5/14"))
                rows = {row["route"]: row for row in report["alley_routes"]}
                self.assertEqual(rows["A › Hẻm 18 › Ngách 5"]["prefix"], "18/5")
                self.assertEqual(rows["A › Hẻm 18 › Ngách 5"]["parent"], "A › Hẻm 18")

    def test_unnumbered_ngach_takes_the_hem_house_before_its_mouth(self):
        for polygon in (False, True):
            so, out, report = run(*scene(ngach="Ngách Hoa", polygon=polygon), tu_so_hem=True)
            self.assertEqual((so["nN115"], so["nS115"]), ("18/8/1", "18/8/2"))
            self.assertEqual(out.loc["nN115", COL_TEN_NGACH_MOI], "Ngách 18/8")
            self.assertEqual(set(out[COL_LY_DO_SO_HEM]), {""})
            rows = {row["route"]: row["prefix"] for row in report["alley_routes"]}
            self.assertEqual(rows["A › Hẻm 18 › Ngách Hoa"], "Theo căn đầu ngách")

    def test_ngach_waits_for_the_automatic_hem_number(self):
        so, out, _ = run(*scene(hem="Hẻm Hoa"), tu_so_hem=True)
        hem = so["hP12"].split("/")[0]
        self.assertEqual(so["nN115"], f"{hem}/5/1")
        self.assertEqual(out.loc["hP12", "tenHemMoi"], f"Hẻm {hem}")

    def test_unnumbered_hem_without_automatic_numbers_is_flagged(self):
        so, out, _ = run(*scene(hem="Hẻm Hoa"))
        self.assertEqual((so["hP12"], so["nN115"]), ("2", "5/1"))
        self.assertIn("Hẻm Hoa chưa có số", out.loc["nN115", COL_LY_DO_SO_HEM])

    def test_ngach_without_its_hem_road_is_an_error(self):
        houses, roads = scene()
        roads = roads.iloc[[0, 2]]
        report = kiem_tra_du_lieu(houses, roads)
        self.assertTrue(any("thiếu hẻm cha" in error for error in report["errors"]), report["errors"])

    def test_ngach_without_hem_is_an_error(self):
        houses, roads = scene()
        houses.loc[houses["ten"] == "nN115", "tenHem"] = ""
        report = kiem_tra_du_lieu(houses, roads)
        self.assertTrue(any("tenNgach nhưng trống tenHem" in error for error in report["errors"]), report["errors"])

    def test_tenngach_in_one_layer_only(self):
        houses, roads = scene()
        with self.assertRaisesRegex(ValueError, "thiếu trường 'tenNgach'"):
            build_route_catalog(houses, roads.drop(columns="tenNgach"))
        houses["tenNgach"] = ""
        build_route_catalog(houses, roads.drop(columns="tenNgach"))  # blank column: no ngách

    def test_automatic_ngach_needs_its_hem_selected(self):
        houses, roads = scene(ngach="Ngách Hoa")
        report = kiem_tra_du_lieu(houses, roads, route_keys=[("a", ""), ("a", "hẻm 18 › ngách hoa")],
                                  tu_so_hem=True)
        self.assertTrue(any("cần chọn cả hẻm" in error for error in report["errors"]), report["errors"])

    def test_catalog_and_preview(self):
        catalog = build_route_catalog(*scene())
        self.assertEqual([item["label"] for item in catalog["items"]],
                         ["A", "A › Hẻm 18", "A › Hẻm 18 › Ngách 5"])
        self.assertEqual(route_preview("Hẻm 18 › Ngách 5"), "Ngách 18/5 · Mẫu số: 18/5/1, 18/5/2…")
        self.assertIn("căn đầu ngách", route_preview("Hẻm 18 › Ngách Hoa", tu_so_hem=True))

    def test_houses_without_a_matching_road_stay_in_the_output(self):
        houses, roads = scene()
        houses.loc[houses["ten"] == "nN115", "tenNgach"] = "6"
        catalog = build_route_catalog(houses, roads)
        kept, _ = loc_tuyen(houses, roads, route_keys=catalog["keys"])
        self.assertIn("nN115", set(kept["ten"]))
        with tempfile.TemporaryDirectory() as folder:
            source = str(Path(folder) / "in.gpkg")
            houses.to_file(source, layer="nha")
            roads.to_file(source, layer="duong")
            log = []
            out = chay_danh_so(source, "nha", source, "duong", "", str(Path(folder) / "out.gpkg"),
                               log=log.append, route_keys=catalog["keys"])
        self.assertTrue(any("1 thửa không khớp tên tuyến" in line for line in log), log)
        row = out.set_index("ten").loc["nN115"]
        self.assertEqual(row[COT_RA_SOAT], "Không có đường cùng tên")
        self.assertFalse(isinstance(row[TRUONG_SO_NHA], str))


if __name__ == "__main__":
    unittest.main()
