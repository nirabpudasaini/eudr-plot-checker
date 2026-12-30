import json, math, sys
from decimal import Decimal
from shapely.geometry import shape
from shapely.validation import explain_validity

def area_ha(geom):
    # Shapely area is in square degrees. Convert using metres per degree,
    # shrinking longitude by cos(latitude). Good enough for plot scale.
    if geom.geom_type != "Polygon":
        return None
    lat = geom.centroid.y
    m_per_deg_lat = 111_320
    m_per_deg_lon = 111_320 * math.cos(math.radians(lat))
    return geom.area * m_per_deg_lat * m_per_deg_lon / 10_000

def decimals(value):
    # Decimal preserves trailing zeros from the file, float does not.
    return -value.as_tuple().exponent if isinstance(value, Decimal) else 0

def all_coords(geom_dict):
    if geom_dict["type"] == "Point":
        yield geom_dict["coordinates"]
    elif geom_dict["type"] == "Polygon":
        for ring in geom_dict["coordinates"]:
            yield from ring

def check(feature, seen):
    props = feature["properties"]
    geom_dict = feature["geometry"]
    geom = shape(geom_dict)
    problems = []

    if not geom.is_valid:
        problems.append(f"invalid geometry: {explain_validity(geom)}")

    key = geom.wkt
    if key in seen:
        problems.append(f"duplicate geometry of {seen[key]}")
    else:
        seen[key] = props["plot_id"]

    for lon, lat in all_coords(geom_dict):
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            problems.append(f"coordinate out of range: {lon}, {lat}")
        if decimals(lon) < 6 or decimals(lat) < 6:
            problems.append(f"precision below 6 decimals: {lon}, {lat}")
            break

    declared = float(props["declared_area_ha"]) if "declared_area_ha" in props else None
    if geom.geom_type == "Point" and declared and declared > 4:
        problems.append(f"point geometry for {declared} ha plot, over 4 ha needs a polygon")

    computed = area_ha(geom)
    if computed and declared and abs(computed - declared) / declared > 0.5:
        problems.append(f"declared {declared} ha but polygon measures {computed:.2f} ha")

    return problems, computed

EXPECTED_BBOX = (-3.3, 4.7, 1.2, 10.2)  # Ghana, lon_min, lat_min, lon_max, lat_max

def cross_checks(features):
    warnings = {}
    geoms = [(f["properties"]["plot_id"], shape(f["geometry"])) for f in features]
    for plot_id, geom in geoms:
        lon, lat = geom.centroid.x, geom.centroid.y
        lon_min, lat_min, lon_max, lat_max = EXPECTED_BBOX
        if not (lon_min <= lon <= lon_max and lat_min <= lat <= lat_max):
            warnings.setdefault(plot_id, []).append(
                f"outside expected Ghana area at {lon:.4f}, {lat:.4f}, check for swapped lat/lon")
    for i, (id_a, geom_a) in enumerate(geoms):
        for id_b, geom_b in geoms[i+1:]:
            if geom_a.geom_type == "Polygon" and geom_b.geom_type == "Polygon" \
               and geom_a.is_valid and geom_b.is_valid and geom_a.intersects(geom_b):
                overlap = geom_a.intersection(geom_b).area
                smaller = min(geom_a.area, geom_b.area)
                if smaller and overlap / smaller > 0.1 and geom_a.wkt != geom_b.wkt:
                    warnings.setdefault(id_b, []).append(
                        f"overlaps {id_a} by {overlap/smaller:.0%} of the smaller plot")
    return warnings

def main(path):
    data = json.load(open(path), parse_float=Decimal)
    seen = {}
    warnings = cross_checks(data["features"])
    for feature in data["features"]:
        problems, computed = check(feature, seen)
        plot = feature["properties"]["plot_id"]
        area_text = f"{computed:.2f} ha" if computed else "point"
        plot_warnings = warnings.get(plot, [])
        if problems:
            print(f"{plot} [{area_text}] FIX")
            for p in problems:
                print(f"   - {p}")
        elif plot_warnings:
            print(f"{plot} [{area_text}] REVIEW")
            for w in plot_warnings:
                print(f"   - {w}")
        else:
            print(f"{plot} [{area_text}] READY")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sample_plots.geojson")
