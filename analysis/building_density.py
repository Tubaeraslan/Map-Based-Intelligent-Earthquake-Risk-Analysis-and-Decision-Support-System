"""Compute neighbourhood building footprint counts per km²; NOT building safety."""
import argparse
from pathlib import Path
import geopandas as gpd

METRIC_CRS = "EPSG:32635"  # Istanbul UTM 35N


def calculate_density(neighbourhoods, buildings, name_column="name"):
    if name_column not in neighbourhoods:
        raise ValueError(f"Missing name column: {name_column}")
    if neighbourhoods.crs is None or buildings.crs is None:
        raise ValueError("Both datasets require a defined CRS")
    if neighbourhoods.empty:
        raise ValueError("No neighbourhoods")
    n = neighbourhoods.to_crs(METRIC_CRS).copy()
    b = buildings.to_crs(METRIC_CRS).copy()
    if not n.geometry.geom_type.isin(["Polygon", "MultiPolygon"]).all():
        raise ValueError("Neighbourhoods must be polygons")
    b = b[b.geometry.geom_type.isin(["Polygon", "MultiPolygon"]) & b.geometry.notna()].copy()
    points = b.set_geometry(b.geometry.representative_point())
    matches = gpd.sjoin(points[["geometry"]], n[[name_column, "geometry"]], predicate="within", how="inner")
    if matches.index.duplicated().any():
        raise ValueError("Overlapping neighbourhoods cause duplicate building matches")
    counts = matches.groupby("index_right").size()
    result = n[[name_column]].copy()
    result["area_km2"] = n.geometry.area / 1_000_000
    if (result.area_km2 <= 0).any():
        raise ValueError("Zero-area neighbourhood")
    result["building_count_osm"] = [int(counts.get(i, 0)) for i in n.index]
    result["buildings_per_km2_osm"] = result.building_count_osm / result.area_km2
    return result.reset_index(drop=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--neighbourhoods", type=Path, required=True)
    p.add_argument("--buildings", type=Path, required=True)
    p.add_argument("--name-column", default="name")
    p.add_argument("--output", type=Path, default=Path("data/processed/building_density.csv"))
    args = p.parse_args()
    result = calculate_density(gpd.read_file(args.neighbourhoods), gpd.read_file(args.buildings), args.name_column)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, encoding="utf-8-sig", index=False)
    print(f"Saved {len(result)} neighbourhoods to {args.output}")


if __name__ == "__main__":
    main()
