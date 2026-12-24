# -*- coding: utf-8 -*-
"""tenHem given as a bare number (text or numeric column) means that alley number."""
import tempfile
import unittest
from pathlib import Path

import geopandas as gpd

from app_service import TRUONG_SO_NHA, chay_danh_so, kiem_tra_du_lieu
from core_housenumber import COL_SONHA, process
from route_catalog import alley_name, build_route_catalog, resolve_manual_selection
from test_mouth_number import EAST_GAP, WEST_GAP, scene
from test_point_parcels import LANE, STREET

ALLEY = "Hẻm Y"


def tables(house_value, road_value, blank=""):
    houses, roads = scene({ALLEY: (-1, WEST_GAP)}, LANE)
    for table, value in ((houses, house_value), (roads, road_value)):
        table["tenHem"] = [value if name else blank for name in table["tenHem"]]
    return houses, roads


class NumericAlleyTests(unittest.TestCase):
    def check(self, houses, roads, **kwargs):
        report = kiem_tra_du_lieu(houses, roads, **kwargs)
        self.assertEqual(report["errors"], [])
        out = process(houses, roads, verbose=False, alley_contexts=report["_alley_contexts"], **kwargs)
        so = dict(zip(out["ten"], out[COL_SONHA]))
        self.assertEqual((so["w0"], so[f"{ALLEY}-trai"], so[f"{ALLEY}-phai"]), ("2", "18/1", "18/2"))

    def test_names(self):
        for value in (18, 18.0, "18", " 18 ", "18.0", "018", "Hẻm18", "hem 18", "HẺM  18",
                      "Ngõ 18", "Kiệt 18", "Đường 1A Hẻm 18", "Hẻm 18, Đường 1A", "Đường 1A, hẻm 18"):
            self.assertEqual(alley_name(value), "Hẻm 18", value)
        for value in (None, float("nan"), "", 0, 0.0, "0"):
            self.assertEqual(alley_name(value), "", value)
        for value in ("Hẻm Nam Long", "Hẻm A1.4", "18A", "Hẻm 18/2", "Hẻm 18 5", "Đường 1A"):
            self.assertEqual(alley_name(value), value)

    def test_words_beside_the_number_tell_alleys_apart(self):
        for value in ("hẻm 6 ấp Bắc", "Hẻm 6 - ấp Bắc", "Hẻm 6 (ấp Bắc)", "ấp Bắc hẻm 6", "Ngõ 6, ấp Bắc",
                      "Huyện 07 hẻm 6 ấp Bắc", "Hẻm 6 ấp Bắc Huyện 07", "Hẻm 6 ấp Bắc, đường 1A"):
            self.assertEqual(alley_name(value, "Huyện 07"), "Hẻm 6 ấp Bắc", value)
        self.assertEqual(alley_name("Hẻm 6 ấp Nam", "Huyện 07"), "Hẻm 6 ấp Nam")
        for value in ("Huyện 07 Hẻm 6", "Hẻm 6 Huyện 07", "Hẻm 6 trên đường Huyện 07"):
            self.assertEqual(alley_name(value, "Huyện 07"), "Hẻm 6", value)
        self.assertEqual(alley_name("Hẻm 6 ấp A", "Đường A"), "Hẻm 6 ấp A")
        self.assertEqual(alley_name(alley_name("ấp Bắc hẻm 6")), "Hẻm 6 ấp Bắc")

    def test_two_alleys_with_the_same_number_on_one_road(self):
        for road in (LANE, STREET):
            for bac, nam in (("hẻm 6 ấp bắc", "hẻm 6 ấp nam"), ("ấp bắc hẻm 6", "ấp nam hẻm 6")):
                houses, roads = scene({bac: (1, EAST_GAP), nam: (-1, WEST_GAP)}, road)
                for tick in (False, True):
                    report = kiem_tra_du_lieu(houses, roads, tu_so_hem=tick)
                    self.assertEqual(report["errors"], [])
                    self.assertTrue(any("cùng số 6" in w for w in report["warnings"]), report["warnings"])
                    out = process(houses, roads, verbose=False, tu_so_hem=tick)
                    so = dict(zip(out["ten"], out[COL_SONHA]))
                    self.assertEqual([so[f"{ten}-{ben}"] for ten in (bac, nam) for ben in ("trai", "phai")],
                                     ["6/1", "6/2", "6/1", "6/2"])

    def test_alley_named_differently_in_the_two_layers_is_explained(self):
        houses, roads = tables("Hẻm 6", "Hẻm 6 ấp Bắc")
        warnings = kiem_tra_du_lieu(houses, roads)["warnings"]
        self.assertTrue(any("thửa ghi 'hẻm 6', đường ghi 'hẻm 6 ấp bắc'" in w for w in warnings), warnings)

    def test_same_numbers_however_the_alley_is_written(self):
        for house_value, road_value in (("18", "18"), ("18", "Hẻm 18"), ("HẺM 18", "Hẻm18"), ("hem 18", 18)):
            for tick in (False, True):  # A numbered alley keeps its number in both modes.
                self.check(*tables(house_value, road_value), tu_so_hem=tick)

    def test_numeric_columns(self):
        self.check(*tables(18, 18, blank=0))
        self.check(*tables(18.0, "18", blank=None))

    def test_manual_selection_accepts_the_number(self):
        catalog = build_route_catalog(*tables("18", "Hẻm 18"))
        self.assertEqual([item["label"] for item in catalog["items"]], ["A", "A › Hẻm 18"])
        self.assertEqual(resolve_manual_selection(catalog, "A › 18"), [("a", "hẻm 18")])

    def test_zero_only_column_in_one_layer_is_blank(self):
        houses, roads = tables("", "")
        houses["tenHem"] = 0
        self.assertFalse(build_route_catalog(houses, roads.drop(columns="tenHem"))["hierarchical"])

    def test_numeric_shapefile_keeps_source_values(self):
        houses, roads = tables(18, 18, blank=0)
        with tempfile.TemporaryDirectory() as folder:
            paths = [str(Path(folder) / name) for name in ("nha.shp", "duong.shp", "ra.gpkg")]
            houses.to_file(paths[0])
            roads.to_file(paths[1])
            chay_danh_so(paths[0], None, paths[1], None, "", paths[2])
            out = gpd.read_file(paths[2]).set_index("ten")
        self.assertEqual(out.loc[f"{ALLEY}-trai", TRUONG_SO_NHA], "18/1")
        self.assertEqual((int(out.loc["w0", "tenHem"]), int(out.loc[f"{ALLEY}-trai", "tenHem"])), (0, 18))


if __name__ == "__main__":
    unittest.main()
