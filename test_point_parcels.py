# -*- coding: utf-8 -*-
"""Parcels given as points (one point per house) are numbered like polygon parcels."""
import tempfile
import unittest
from pathlib import Path

import geopandas as gpd
from shapely.geometry import LineString, Point, box

from app_service import COT_RA_SOAT, chay_danh_so, kiem_tra_du_lieu
from core_housenumber import COL_BEN, COL_SONHA, process
from test_alley_numbering import alley_fixture

CRS = "EPSG:3405"
LANE = LineString([(0, 200), (0, 0)])
STREET = box(-3, 0, 3, 200)


def lane_parcels():
    """10 parcels each side of a north-south road, north to south."""
    rows = []
    for i in range(10):
        y = 190 - 18 * i
        rows.append(("e%d" % i, box(4, y - 15, 20, y)))
        rows.append(("w%d" % i, box(-20, y - 15, -4, y)))
    return gpd.GeoDataFrame({"tenDuong": ["A"] * len(rows), "ten": [r[0] for r in rows]},
                            geometry=[r[1] for r in rows], crs=CRS)


def as_points(houses):
    points = houses.copy()
    points.geometry = houses.geometry.representative_point()
    return points


def numbers(out, key="ten"):
    return dict(zip(out[key], out[COL_SONHA])), dict(zip(out[key], out[COL_BEN]))


class PointParcelTests(unittest.TestCase):
    def check_same_as_polygons(self, road_geometry):
        houses = lane_parcels()
        roads = gpd.GeoDataFrame({"tenDuong": ["A"]}, geometry=[road_geometry], crs=CRS)
        so_poly, ben_poly = numbers(process(houses, roads, verbose=False))
        out = process(as_points(houses), roads, verbose=False)
        so_diem, ben_diem = numbers(out)
        self.assertEqual(so_diem, so_poly)
        self.assertEqual(ben_diem, ben_poly)
        self.assertEqual(set(out.geom_type), {"Point"})
        self.assertEqual([so_diem[f"e{i}"] for i in range(10)], [str(n) for n in range(1, 20, 2)])

    def test_points_match_polygons_on_street_polygon(self):
        self.check_same_as_polygons(STREET)

    def test_points_match_polygons_on_centerline(self):
        self.check_same_as_polygons(LANE)

    def test_alley_points_match_polygons(self):
        houses, roads = alley_fixture()
        out = process(as_points(houses), roads, verbose=False)
        self.assertEqual(list(out[COL_SONHA]), list(houses["expected"]))

    def test_mixed_points_and_polygons_rejected(self):
        houses = lane_parcels()
        houses.loc[0, "geometry"] = Point(12, 180)
        roads = gpd.GeoDataFrame({"tenDuong": ["A"]}, geometry=[STREET], crs=CRS)
        errors = kiem_tra_du_lieu(houses, roads)["errors"]
        self.assertTrue(any("lẫn" in e and "điểm" in e for e in errors), errors)

    def test_point_on_the_road_rejected(self):
        houses = as_points(lane_parcels())
        houses.loc[0, "geometry"] = Point(0, 180)
        roads = gpd.GeoDataFrame({"tenDuong": ["A"]}, geometry=[STREET], crs=CRS)
        errors = kiem_tra_du_lieu(houses, roads)["errors"]
        self.assertTrue(any("nằm trong polygon" in e for e in errors), errors)

    def test_run_from_files_keeps_points(self):
        houses = as_points(lane_parcels())
        roads = gpd.GeoDataFrame({"tenDuong": ["A"]}, geometry=[STREET], crs=CRS)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.gpkg"
            houses.to_file(source, layer="nha", driver="GPKG")
            roads.to_file(source, layer="duong", driver="GPKG")
            for name in ("out.gpkg", "out.shp"):
                out_path = Path(tmp) / name
                chay_danh_so(str(source), "nha", str(source), "duong", "", str(out_path))
                saved = gpd.read_file(out_path)
                self.assertEqual(set(saved.geom_type), {"Point"})
                self.assertEqual(len(saved), 20)
                self.assertTrue(saved["dienTich"].isna().all())
                self.assertEqual(sorted(saved["toaDoX"].round(3)), sorted(houses.geometry.x.round(3)))
                self.assertTrue((saved[COT_RA_SOAT].fillna("") == "").all())


if __name__ == "__main__":
    unittest.main()
