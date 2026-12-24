# -*- coding: utf-8 -*-
"""Alleys and their parent roads given as centerlines (LineString)."""
import unittest

import geopandas as gpd
from shapely.affinity import rotate
from shapely.geometry import LineString, MultiLineString, box

from app_service import kiem_tra_du_lieu
from core_housenumber import COL_BEN, COL_SONHA, process
from test_alley_numbering import alley_fixture
from test_route_hierarchy import hierarchy_fixture

MAIN_TIM = LineString([(-20, -4), (20, -4)])  # centerline of box(-20, -8, 20, 0)
STRAIGHT = LineString([(0, 0), (0, 60)])


def as_centerlines(roads, alley_tim, main_tim=MAIN_TIM, angle=0):
    """Replace alley_fixture's polygons (row 0 alley, row 1 main road) with centerlines."""
    roads = roads.copy()
    roads.loc[0, "geometry"] = rotate(alley_tim, angle, origin=(0, 0))
    roads.loc[1, "geometry"] = rotate(main_tim, angle, origin=(0, 0))
    return roads


def errors_of(houses, roads):
    return kiem_tra_du_lieu(houses, roads)["errors"]


class AlleyCenterlineTests(unittest.TestCase):
    def assert_expected(self, houses, roads):
        self.assertEqual(errors_of(houses, roads), [])
        out = process(houses, roads, verbose=False)
        self.assertEqual(out[COL_SONHA].tolist(), houses.expected.tolist())
        self.assertEqual(out[COL_BEN].tolist(), houses.side.tolist())

    def test_all_entrance_directions_match_polygon_expectations(self):
        for angle in (0, 90, 180, 270, 37):
            with self.subTest(angle=angle):
                houses, roads = alley_fixture(angle=angle)
                self.assert_expected(houses, as_centerlines(roads, STRAIGHT, angle=angle))

    def test_bent_and_u_bend_alleys(self):
        houses, roads = alley_fixture(bent=True)
        self.assert_expected(houses, as_centerlines(roads, LineString([(0, 0), (0, 30), (30, 30)])))
        path = LineString([(0, 0), (0, 40), (30, 40), (30, 10)])
        houses, roads = alley_fixture(path=path, samples=[8, 20, 32, 48, 58, 78, 90])
        self.assert_expected(houses, as_centerlines(roads, path))

    def test_centerline_alley_with_polygon_parent(self):
        houses, roads = alley_fixture()
        roads.loc[0, "geometry"] = STRAIGHT
        self.assert_expected(houses, roads)

    def test_tenhem_schema(self):
        houses, roads = hierarchy_fixture()
        roads = as_centerlines(roads, STRAIGHT)
        self.assertEqual(errors_of(houses, roads), [])
        out = process(houses, roads, verbose=False)
        self.assertEqual(out[COL_SONHA].tolist(), houses.expected.tolist())

    def test_branched_alley_network(self):
        name = "Hẻm 8 đường A"
        alley = MultiLineString([[(0, 0), (0, 30)], [(-20, 30), (20, 30)]])
        roads = gpd.GeoDataFrame({"tenDuong": [name, "Đường A"]},
                                 geometry=[alley, MAIN_TIM], crs="EPSG:3857")
        geometries = [box(-6, 8, -2, 12), box(2, 8, 6, 12),
                      box(-12, 32, -8, 36), box(-12, 24, -8, 28),
                      box(12, 32, 16, 36), box(12, 24, 16, 28)]
        houses = gpd.GeoDataFrame({"tenDuong": [name] * len(geometries)},
                                  geometry=geometries, crs=roads.crs)
        report = kiem_tra_du_lieu(houses, roads)
        self.assertEqual(report["errors"], [])
        self.assertTrue(any("Mạng hẻm phân nhánh" in w for w in report["warnings"]))
        out = process(houses, roads, verbose=False)
        self.assertEqual(out[COL_BEN].tolist(), ["TRAI", "PHAI", "PHAI", "TRAI", "TRAI", "PHAI"])
        numbers = out[COL_SONHA].str.split("/").str[-1].astype(int)
        self.assertTrue(out[COL_SONHA].str.startswith("8/").all())
        self.assertTrue(all((n % 2 == 1) == (side == "TRAI") for n, side in zip(numbers, out[COL_BEN])))

    def test_unresolvable_entrances_are_errors(self):
        cases = (
            (LineString([(0, 30), (0, 60)]), "không tìm thấy miệng hẻm"),            # 34 m from parent
            (LineString([(-10, 0), (-10, 30), (10, 30), (10, 0)]), "nhiều đầu tim"),  # both ends at parent
            (MultiLineString([[(0, 0), (0, 25)], [(0, 35), (0, 60)]]), "đoạn rời"),
        )
        for tim, text in cases:
            with self.subTest(text=text):
                houses, roads = alley_fixture()
                errors = errors_of(houses, as_centerlines(roads, tim))
                self.assertTrue(any(text in e for e in errors), errors)

    def test_t_branch_with_gap_under_tolerance_is_joined(self):
        """A branch drawn 5 cm short of the middle of the alley body is the same alley."""
        name = "Hẻm 8 đường A"
        ket_qua = []
        for x in (0, 0.05):
            alley = MultiLineString([[(0, 0), (0, 60)], [(x, 30), (30, 30)]])
            roads = gpd.GeoDataFrame({"tenDuong": [name, "Đường A"]},
                                     geometry=[alley, MAIN_TIM], crs="EPSG:3857")
            houses = gpd.GeoDataFrame({"tenDuong": [name] * 4}, geometry=[
                box(-6, 8, -2, 12), box(2, 8, 6, 12), box(12, 32, 16, 36), box(12, 24, 16, 28)], crs=roads.crs)
            report = kiem_tra_du_lieu(houses, roads)
            self.assertEqual(report["errors"], [])
            self.assertEqual(any("tự nối 1 đầu nhánh" in w for w in report["warnings"]), x > 0)
            ket_qua.append(process(houses, roads, verbose=False)[COL_SONHA].tolist())
        self.assertEqual(ket_qua[0], ket_qua[1])

    def test_broken_centerline_messages_name_place_and_cause(self):
        main = [(0, 0), (0, 60)]
        cases = (
            ([main, [(0.3, 30), (30, 30)]], ("hở 30 cm tại X=0.3, Y=30.0", "vẽ chưa dính")),
            ([[(0, 0), (0, 25)], [(0, 35), (0, 60)]], ("hở 10.0 m tại X=0.0, Y=35.0", "thiếu đoạn tim")),
            ([main, [(15, 0), (15, 40)]], ("miệng riêng ra đường cha", "trùng tên")),
            ([main, [(5, 30), (5.4, 30)]], ("mẩu tim thừa",)),
            ([main, [(0, 60), (30, 60), (30, 20), (0, 20)]], ("có vòng", "khép kín")),
            ([main, [(0, 10), (0.3, 12), (0.3, 48), (0, 50)]], ("có vòng", "gần trùng nhau")),
            ([[(0, 30), (0, 60)]], ("không tìm thấy miệng hẻm", "tại X=0.0, Y=30.0")),
            ([[(-10, 0), (-10, 30), (10, 30), (10, 0)]], ("nhiều đầu tim", "X=-10.0", "X=10.0")),
        )
        for parts, texts in cases:
            with self.subTest(texts=texts):
                houses, roads = alley_fixture()
                errors = errors_of(houses, as_centerlines(roads, MultiLineString(parts)))
                for text in texts:
                    self.assertTrue(any(text in e for e in errors), (text, errors))

    def test_parcels_at_the_same_place_are_named_with_the_cause(self):
        name = "Hẻm 8 đường A"
        cases = (
            ([box(2, 50, 6, 54), box(2, 62, 6, 66), box(2, 62, 6, 66)], "chồng hoặc trùng", ("65", "66")),
            ([box(2, 8, 6, 12), box(2, 20, 6, 24), box(2, 20, 6, 24)], "chồng hoặc trùng", ("65", "66")),
            ([box(2, 8, 6, 12), box(2, 20, 6, 24), box(8, 20, 12, 24)], "cùng chiếu vào điểm", ("65", "66")),
        )
        for geometries, text, thua in cases:
            with self.subTest(text=text):
                roads = gpd.GeoDataFrame({"tenDuong": [name, "Đường A"]},
                                         geometry=[STRAIGHT, MAIN_TIM], crs="EPSG:3857")
                houses = gpd.GeoDataFrame({"tenDuong": [name] * 3, "soThua": ["64", "65", "66"], "soTo": [7.0] * 3},
                                          geometry=geometries, crs=roads.crs)
                errors = errors_of(houses, roads)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(text, errors[0])
                self.assertIn("2 thửa bên PHẢI cùng vị trí", errors[0])
                for so in thua:
                    self.assertIn(f"thửa {so} tờ 7 (X=", errors[0])
                self.assertNotIn("thửa 64", errors[0])
                with self.assertRaisesRegex(ValueError, "cùng vị trí dọc hẻm"):
                    process(houses, roads, verbose=False)

    def test_parcels_around_a_dead_end_are_ordered_from_the_end(self):
        name = "Hẻm 8 đường A"
        # Rows given farthest first: beyond the end of the line, and across a dead end.
        for geometries in ([box(2, 68, 6, 72), box(2, 62, 6, 66), box(2, 50, 6, 54)],
                           [box(12, 60, 20, 80), box(0, 60, 12, 80), box(2, 50, 6, 54)]):
            roads = gpd.GeoDataFrame({"tenDuong": [name, "Đường A"]},
                                     geometry=[STRAIGHT, MAIN_TIM], crs="EPSG:3857")
            houses = gpd.GeoDataFrame({"tenDuong": [name] * 3}, geometry=geometries, crs=roads.crs)
            report = kiem_tra_du_lieu(houses, roads)
            self.assertEqual(report["errors"], [])
            self.assertTrue(any("2 thửa quanh điểm cuối" in w for w in report["warnings"]), report["warnings"])
            self.assertEqual(process(houses, roads, verbose=False)[COL_SONHA].tolist(), ["8/6", "8/4", "8/2"])

    def test_centerlines_with_z_give_the_same_numbers(self):
        """ArcGIS PolylineZ: heights differ at the joints and a branch stops 5 cm short."""
        name = "Hẻm 8 đường A"
        flat = MultiLineString([[(0, 0), (0, 40)], [(0, 40), (0, 60)], [(0.05, 30), (30, 30)]])
        tall = MultiLineString([[(0, 0, 0), (0, 40, 2)], [(0, 40, 5), (0, 60, 5)], [(0.05, 30, 9), (30, 30, 9)]])
        ket_qua = []
        for alley, main in ((flat, MAIN_TIM), (tall, LineString([(-20, -4, 1), (20, -4, 3)]))):
            roads = gpd.GeoDataFrame({"tenDuong": [name, "Đường A"]}, geometry=[alley, main], crs="EPSG:3857")
            houses = gpd.GeoDataFrame({"tenDuong": [name] * 4}, geometry=[
                box(-6, 8, -2, 12), box(2, 8, 6, 12), box(12, 32, 16, 36), box(12, 24, 16, 28)], crs=roads.crs)
            self.assertEqual(errors_of(houses, roads), [])
            ket_qua.append(process(houses, roads, verbose=False)[COL_SONHA].tolist())
        self.assertEqual(ket_qua[0], ket_qua[1])

    def test_centerline_crossing_alley_parcel_is_error(self):
        houses, roads = alley_fixture()
        errors = errors_of(houses, as_centerlines(roads, LineString([(4, 0), (4, 60)])))
        self.assertTrue(any("cắt qua" in e for e in errors), errors)

    def test_polygon_alley_needs_polygon_parent(self):
        houses, roads = hierarchy_fixture()
        roads.loc[1, "geometry"] = MAIN_TIM
        errors = errors_of(houses, roads)
        self.assertTrue(any("cần đường cha polygon" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
