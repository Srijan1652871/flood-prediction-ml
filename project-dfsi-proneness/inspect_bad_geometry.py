import fiona

p = r"..\data-lake\boundaries\India_District.shp"

with fiona.open(p) as c:
    feature = list(c)[2]

    geometry = feature["geometry"]

    print("Geometry type:", geometry["type"])
    print("Number of polygons:", len(geometry["coordinates"]))

    for i, polygon in enumerate(geometry["coordinates"]):
        print(f"\nPolygon {i}:")
        print("  Number of rings:", len(polygon))

        for j, ring in enumerate(polygon):
            print(f"  Ring {j}: {len(ring)} coordinate points")
            print("  First coordinate:", ring[0])
            print("  Coordinate type:", type(ring[0]))