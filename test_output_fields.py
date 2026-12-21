# -*- coding: utf-8 -*-
"""Output parcels carry the attribute fields of cauTrucDuLieuDanhSoNha.xlsx, in order."""
import tempfile
import unittest
from pathlib import Path

import geopandas as gpd
from shapely.geometry import Point, Polygon

from app_service import (
    TRUONG_RA_SOAT, TRUONG_SO_NHA, TRUONG_THUA_DAU_RA, chay_danh_so, chuan_hoa_truong_dau_ra,
)
from test_field_mapping import fixtures

CAU_TRUC = [
    "maDinhDanh", "soTo", "soThua", "loaiDat", "dienTich", "tenChuHo", "soNha_ht", "tenNgach",
    "tenHem", "tenDuong", "tenAp", "tenXa", "tenTinh", "maBuuChinh", "maDVHCXa", "maDVHCTinh",
    "tenToaNha", "loaiCongTr", "capDuong", "trucDuong", "viTri", "huongNha", "traiPhai",
    "toaDoX", "toaDoY",
]


class OutputFieldTests(unittest.TestCase):
    def test_spreadsheet_fields_then_direction(self):
        self.assertEqual(TRUONG_THUA_DAU_RA, CAU_TRUC + ["huong"])
        self.assertTrue(all(len(field) <= 10 for field in TRUONG_THUA_DAU_RA))  # Shapefile keeps names

    def test_all_fields_in_order_and_extra_columns_kept(self):
        houses, _ = fixtures()
        houses["ghiChu"] = "x"
        houses["soNhaHienThi"] = ["1", "2", None, None]
        houses["thuTuDiaChi"] = [10, 20, None, None]
        houses["canRaSoat"] = ""
        out = chuan_hoa_truong_dau_ra(houses)
        self.assertEqual(list(out.columns), TRUONG_THUA_DAU_RA + ["canRaSoat", "ghiChu", "geometry"])
        self.assertEqual(out[TRUONG_SO_NHA].tolist()[:2], ["1", "2"])
        plain = chuan_hoa_truong_dau_ra(houses, truong_ra_soat=False)
        self.assertEqual(list(plain.columns), TRUONG_THUA_DAU_RA + ["ghiChu", "geometry"])
        self.assertFalse(set(TRUONG_RA_SOAT) & set(plain.columns))

    def test_source_values_kept_only_blanks_filled(self):
        houses, _ = fixtures()  # box(10, 5, 20, 15) etc.: 100 m² each
        houses["dienTich"] = [250.0, None, None, None]   # legal area differs from geometry
        houses["toaDoX"] = ["123,4", "", None, None]     # text values from source
        houses["maDVHCTinh"] = ["92", None, "92", None]
        out = chuan_hoa_truong_dau_ra(houses)
        self.assertEqual(out.dienTich.tolist(), [250.0, 100.0, 100.0, 100.0])
        self.assertEqual(out.toaDoX.tolist()[:2], ["123,4", "25.000"])
        self.assertEqual(out.toaDoY.tolist(), [10.0, 10.0, 10.0, 10.0])
        self.assertEqual(out.maDVHCTinh.fillna("").tolist(), ["92", "", "92", ""])

    def test_numeric_fields_are_written_as_numbers(self):
        houses, _ = fixtures()
        houses["dienTich"] = ["250.5", None, "", "80"]  # text column holding numbers
        out = chuan_hoa_truong_dau_ra(houses)
        self.assertEqual(out.dienTich.tolist(), [250.5, 100.0, 100.0, 80.0])
        self.assertEqual(str(out.dienTich.dtype), "float64")

    def test_old_field_names_fill_the_new_ones(self):
        houses, _ = fixtures()
        houses["maTinh"] = "56"
        houses["tenThon"] = "Thôn 1"
        houses["tenAp"] = ["Ấp 2", None, None, None]
        out = chuan_hoa_truong_dau_ra(houses)
        self.assertEqual(out.maDVHCTinh.tolist(), ["56"] * 4)
        self.assertEqual(out.tenAp.tolist(), ["Ấp 2", "Thôn 1", "Thôn 1", "Thôn 1"])

    def test_coordinates_are_parcel_centroid_kept_inside(self):
        houses, _ = fixtures()
        # Irregular parcel: centroid (not the bbox centre) and inside the parcel.
        houses.loc[0, "geometry"] = Polygon([(0, 0), (30, 0), (30, 10), (0, 30)])
        # L-shaped parcel whose centroid falls in the notch, outside the parcel.
        houses.loc[1, "geometry"] = Polygon([(0, 0), (40, 0), (40, 2), (2, 2), (2, 40), (0, 40)])
        out = chuan_hoa_truong_dau_ra(houses)
        centroid = houses.geometry[0].centroid
        self.assertAlmostEqual(out.toaDoX[0], round(centroid.x, 3))
        self.assertAlmostEqual(out.toaDoY[0], round(centroid.y, 3))
        self.assertFalse(houses.geometry[1].intersects(houses.geometry[1].centroid))
        self.assertTrue(houses.geometry[1].covers(Point(out.toaDoX[1], out.toaDoY[1])))

    def test_run_writes_standard_fields(self):
        houses, roads = fixtures()
        houses["soNha_ht"] = None  # blank source field is filled by the run
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.gpkg"
            houses.to_file(source, layer="parcels", driver="GPKG")
            roads.to_file(source, layer="roads", driver="GPKG")
            gpkg = Path(tmp) / "out.gpkg"
            chay_danh_so(str(source), "parcels", str(source), "roads", "", str(gpkg))
            saved = gpd.read_file(gpkg)
            self.assertEqual(list(saved.columns[:len(TRUONG_THUA_DAU_RA)]), TRUONG_THUA_DAU_RA)
            self.assertEqual(saved.columns[len(TRUONG_THUA_DAU_RA)], "canRaSoat")
            self.assertEqual(int(saved[TRUONG_SO_NHA].notna().sum()), 3)
            self.assertEqual(int(saved["huong"].notna().sum()), 3)
            self.assertNotIn("thuTuDiaChi", saved.columns)
            self.assertNotIn("soNhaHienThi", saved.columns)
            shp = Path(tmp) / "out.shp"
            chay_danh_so(str(source), "parcels", str(source), "roads", "", str(shp), truong_ra_soat=False)
            saved_shp = gpd.read_file(shp)
            self.assertEqual(list(saved_shp.columns), TRUONG_THUA_DAU_RA + ["geometry"])


if __name__ == "__main__":
    unittest.main()
