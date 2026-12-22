import fiona
from shapely.geometry import shape

p = r"..\data-lake\boundaries\India_District.shp"

with fiona.open(p) as c:
    print("Checking", len(c), "features...")

    for i, f in enumerate(c):
        try:
            shape(f["geometry"])
        except Exception as e:
            print("BAD FEATURE:", i)
            print("ID:", f["id"])
            print("TYPE:", f["geometry"]["type"])
            print("PROPERTIES:", dict(f["properties"]))
            print("ERROR:", repr(e))
            break
    else:
        print("ALL GEOMETRIES OK")