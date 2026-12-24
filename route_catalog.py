# -*- coding: utf-8 -*-
"""Route identity, schema validation and parent/alley catalog helpers."""
from __future__ import annotations

import re
import unicodedata

import pandas as pd

FIELD_ROUTE = "tenDuong"
FIELD_ALLEY = "tenHem"
FIELD_NGACH = "tenNgach"
ROUTE_SEPARATOR = " › "
# Words that mark an alley number in tenHem: Hẻm 18, Ngõ 18, Kiệt 18 (accents optional).
_ALLEY_WORD = r"(?:hẻm|hem|ngõ|ngo|kiệt|kiet)"


def normalize_name(value):
    """Normalize identity without changing accents, spelling or inner spaces."""
    if value is None or pd.isna(value):
        return ""
    return unicodedata.normalize("NFC", str(value).strip()).casefold()


def display_name(value):
    if value is None or pd.isna(value):
        return ""
    return unicodedata.normalize("NFC", str(value).strip())


_ROAD_WORD = r"(?:đường|duong|quốc lộ|quoc lo|tỉnh lộ|tinh lo|hương lộ|huong lo)"


def _alley_qualifier(text, parent):
    """
    Words written beside an alley number that tell two alleys apart: "ấp Bắc" in "Hẻm 6 ấp Bắc".

    The road itself (tenDuong, or anything from "Đường …" on) is not a qualifier.
    """
    text = " ".join(re.sub(r"[\s,;()\-–]+", " ", text or "").split())
    road = " ".join(re.sub(r"[\s,;()\-–]+", " ", re.sub(
        rf"^{_ROAD_WORD}\s+", "", display_name(parent), flags=re.IGNORECASE)).split())
    if road:
        # "ấp A" on road A names the hamlet, not the road.
        text = re.sub(rf"(?<!\w)(?:(?:của|trên|thuộc)\s+)?(?:{_ROAD_WORD}\s+)?(?<!ấp )(?<!thôn )(?<!xóm )(?<!khu )(?<!tổ ){re.escape(road)}(?!\w)",
                      " ", text, flags=re.IGNORECASE)
    text = re.sub(rf"(?<!\w)(?:(?:của|trên|thuộc)\s+)?{_ROAD_WORD}(?!\w).*$", " ", text, flags=re.IGNORECASE)
    return " ".join(text.split())


def alley_name(value, parent=""):
    """
    tenHem for display and identity: a bare number means that alley number.

    18, 18.0, "18", "Hẻm18" and "hem 18" are all "Hẻm 18". 0 counts as blank, because
    numeric Shapefile columns store empty cells as 0. Other names are left as they are.
    Words other than the road (tenDuong in `parent`) are kept, whichever side they are written:
    "Hẻm 6 ấp Bắc" and "ấp Bắc hẻm 6" are one alley, "Hẻm 6 ấp Nam" is another.
    """
    text = display_name(value)
    match = re.fullmatch(rf"(?:{_ALLEY_WORD}\s*)?([0-9]+)(?:\.0+)?", text, re.IGNORECASE)
    if not match:
        # tenHem may repeat the road: "Đường 1A Hẻm 18", "Hẻm 18, Đường 1A" are Hẻm 18.
        match = re.fullmatch(
            rf"([^,]*?\S[\s,]+)?{_ALLEY_WORD}\s*([0-9]+)([\s,]+(?![\d/])\S.*)?",
            text, re.IGNORECASE)
        if not match or ROUTE_SEPARATOR.strip() in text:
            return text
        number = int(match.group(2))
        extra = [_alley_qualifier(match.group(i), parent) for i in (1, 3)]
        return " ".join([f"Hẻm {number}", *filter(None, extra)]) if number else ""
    number = int(match.group(1))
    return f"Hẻm {number}" if number else ""


def ngach_name(value):
    """tenNgach for display and identity: 5, 5.0, "Ngách 5", "ngach5" are all "Ngách 5"; 0 is blank."""
    text = display_name(value)
    match = re.fullmatch(r"(?:(?:ngách|ngach)\s*)?([0-9]+)(?:\.0+)?", text, re.IGNORECASE)
    if not match:
        return text
    number = int(match.group(1))
    return f"Ngách {number}" if number else ""


def alley_path(alley, ngach="", parent=""):
    """Alley part of a route: "Hẻm 18", or "Hẻm 18 › Ngách 5" for a ngách (branch of the hẻm)."""
    text = display_name(alley)
    if not display_name(ngach) and ROUTE_SEPARATOR.strip() in text:
        text, ngach = (part.strip() for part in text.split(ROUTE_SEPARATOR.strip(), 1))
    alley, ngach = alley_name(text, parent), ngach_name(ngach)
    return f"{alley}{ROUTE_SEPARATOR}{ngach}" if ngach else alley


def split_alley_path(path):
    """("hẻm 18", "ngách 5") from an alley key part; the ngách part is "" for a hẻm."""
    alley, _, ngach = str(path or "").partition(ROUTE_SEPARATOR.strip())
    return alley.strip(), ngach.strip()


def _ngach_values(table):
    if FIELD_NGACH in table.columns:
        return table[FIELD_NGACH]
    return pd.Series("", index=table.index, dtype="object")


def validate_route_schema(houses, roads):
    for table, label in ((houses, "thửa"), (roads, "đường")):
        if FIELD_ROUTE not in table.columns:
            raise ValueError(f"Lớp {label} thiếu trường bắt buộc '{FIELD_ROUTE}'.")
    house_alley = FIELD_ALLEY in houses.columns
    road_alley = FIELD_ALLEY in roads.columns
    if house_alley != road_alley:
        present = houses if house_alley else roads
        # A tenHem column left entirely blank in only one layer carries no
        # alley information: fall back to the tenDuong-only schema.
        if not present[FIELD_ALLEY].map(alley_name).astype(bool).any():
            return False
        missing = "đường" if house_alley else "thửa"
        raise ValueError(
            f"Schema tenHem không đồng nhất: lớp {missing} thiếu trường '{FIELD_ALLEY}' trong khi lớp kia "
            "có giá trị tenHem. Hãy thêm tenHem vào cả hai lớp, hoặc bỏ/để trống trường này ở lớp kia."
        )
    has_ngach = {label: FIELD_NGACH in table.columns and table[FIELD_NGACH].map(ngach_name).astype(bool).any()
                 for table, label in ((houses, "thửa"), (roads, "đường"))}
    if any(has_ngach.values()):
        if not house_alley:
            raise ValueError(f"Có giá trị '{FIELD_NGACH}' nhưng thiếu trường '{FIELD_ALLEY}': ngách phải "
                             "ghi kèm hẻm cha ở tenHem.")
        for table, label in ((houses, "thửa"), (roads, "đường")):
            if FIELD_NGACH not in table.columns:
                other = "đường" if label == "thửa" else "thửa"
                raise ValueError(
                    f"Lớp {label} thiếu trường '{FIELD_NGACH}' trong khi lớp {other} có giá trị tenNgach. "
                    "Hãy thêm tenNgach vào cả hai lớp, hoặc bỏ/để trống trường này ở lớp kia.")
    return house_alley


def route_key(parent, alley="", ngach=""):
    return normalize_name(parent), normalize_name(alley_path(alley, ngach, parent))


def route_key_series(table, hierarchical):
    parents = table[FIELD_ROUTE].map(normalize_name)
    if hierarchical:
        alleys = [normalize_name(alley_path(alley, ngach, parent))
                  for alley, ngach, parent in zip(table[FIELD_ALLEY], _ngach_values(table), table[FIELD_ROUTE])]
    else:
        alleys = [""] * len(table)
    return pd.Series(list(zip(parents, alleys)), index=table.index, dtype="object")


def route_label(parent, alley="", ngach=""):
    parent = display_name(parent)
    alley = alley_path(alley, ngach, parent)
    return f"{parent}{ROUTE_SEPARATOR}{alley}" if alley else parent


def _natural_key(value):
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", normalize_name(value))]


def build_route_catalog(houses, roads):
    """Return common leaf routes grouped by parent road."""
    hierarchical = validate_route_schema(houses, roads)
    house_keys = route_key_series(houses, hierarchical)
    road_keys = route_key_series(roads, hierarchical)
    common = (set(house_keys) & set(road_keys)) - {("", "")}

    displays = {}
    for table, keys in ((roads, road_keys), (houses, house_keys)):
        for key, parent, alley, ngach in zip(
            keys,
            table[FIELD_ROUTE],
            table[FIELD_ALLEY] if hierarchical else [""] * len(table),
            _ngach_values(table) if hierarchical else [""] * len(table),
        ):
            if key in common:
                displays.setdefault(key, (display_name(parent), alley_path(alley, ngach, parent)))

    grouped = {}
    for key in common:
        parent, alley = displays[key]
        group = grouped.setdefault(key[0], {"parent": parent, "items": []})
        group["items"].append({
            "key": key,
            "parent": parent,
            "alley": alley,
            "label": route_label(parent, alley),
            "is_main": not bool(key[1]),
        })

    groups = []
    for parent_key, group in grouped.items():
        group["items"].sort(key=lambda item: (not item["is_main"], _natural_key(item["alley"])))
        groups.append({"key": parent_key, **group})
    groups.sort(key=lambda group: _natural_key(group["parent"]))
    items = [item for group in groups for item in group["items"]]
    return {
        "hierarchical": hierarchical,
        "groups": groups,
        "items": items,
        "keys": [item["key"] for item in items],
    }


def resolve_manual_selection(catalog, text):
    """Resolve legacy semicolon text or the qualified ``parent › alley`` form."""
    text = str(text or "").strip()
    if not text:
        return None
    known = {tuple(item["key"]): item for item in catalog["items"]}
    by_label = {normalize_name(item["label"]): tuple(item["key"]) for item in catalog["items"]}

    # A plain parent in the two-field schema means its main road and all alleys.
    if catalog["hierarchical"] and "›" not in text:
        parent_match = [tuple(key) for key in known if key[0] == normalize_name(text)]
        if parent_match:
            return parent_match
    # Preserve old values which contain a semicolon when the exact label exists.
    if normalize_name(text) in by_label:
        return [by_label[normalize_name(text)]]
    tokens = [token.strip() for token in text.split(";") if token.strip()]
    if not tokens:
        raise ValueError("Hãy chọn ít nhất một tuyến hoặc để trống để chạy tất cả.")

    selected = []
    missing = []
    for token in tokens:
        if catalog["hierarchical"] and "›" in token:
            parent, alley = [part.strip() for part in token.split("›", 1)]
            key = route_key(parent, alley)
            if key in known:
                selected.append(key)
            else:
                missing.append(token)
            continue
        parent_key = normalize_name(token)
        matches = [key for key in known if key[0] == parent_key]
        if matches:
            selected.extend(matches)
        else:
            missing.append(token)
    if missing:
        raise ValueError(
            "Tuyến không có trong cả hai lớp: " + "; ".join(missing)
            + (f". Với schema {FIELD_ALLEY}, nhập theo dạng Đường cha › Hẻm." if catalog["hierarchical"] else "")
        )
    return list(dict.fromkeys(selected))


def normalize_selected_keys(catalog, selected):
    if selected is None:
        return None
    known = {tuple(key) for key in catalog["keys"]}
    result = []
    for value in selected:
        if isinstance(value, (tuple, list)) and len(value) == 2:
            key = route_key(value[0], value[1])
        else:
            key = route_key(value)
        if key not in known:
            raise ValueError(f"Tuyến đã chọn không còn tồn tại trong cả hai lớp: {value}")
        result.append(key)
    result = list(dict.fromkeys(result))
    if not result:
        raise ValueError("Chưa chọn tuyến nào. Hãy chọn ít nhất một tuyến.")
    return result


def selection_text(catalog, keys):
    if keys is None:
        return "Tất cả tuyến"
    lookup = {tuple(item["key"]): item["label"] for item in catalog["items"]}
    labels = [lookup.get(tuple(key), route_label(*key)) for key in keys]
    return labels[0] if len(labels) == 1 else f"{len(labels)} tuyến đã chọn"
