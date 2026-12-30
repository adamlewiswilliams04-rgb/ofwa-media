"""Reads one clear map in several ways and prints its white share, to compare machines."""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, rasterio, overlay as O
from rasterio.vrt import WarpedVRT; from rasterio.transform import from_origin; from rasterio.enums import Resampling
lon, lat = 18.0, 59.35; crs = f'+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m'
day = [v for v in O.scenes(lon, lat) if '20250922' in v[0]][0]; print(rasterio.__version__, rasterio.__gdal_version__, day, flush=True)
f3 = lambda a: [round(float(x), 4) for x in O.quality(a)] + [round(float(x), 1) for x in a.reshape(-1, 3).mean(0)]
print('preview', f3(O.read(crs, day, 8)), flush=True)
for k in range(2): t = time.time(); a = O.read(crs, day, 1); print('full', f3(a[::4, ::4]), f3(a), round(time.time() - t), flush=True)
h_, w_ = a.shape[:2]
for i in day[:2]:
    with rasterio.open(f'{O.S3}{i}TCI.tif') as r:
        n = r.read(window=((4000, 6000), (4000, 6000))).transpose(1, 2, 0); print('raw', i[-30:], f3(n), flush=True)
        for m in ('nearest', 'bilinear', 'cubic'):
            with WarpedVRT(r, crs=crs, transform=from_origin(-O.WK / 2, O.HK / 2, O.RES, O.RES), width=w_, height=h_, resampling=getattr(Resampling, m), nodata=0) as w: b = w.read().transpose(1, 2, 0); g = b.max(2) > 0; print(m, round(float((b.min(2) > 205).sum() / max(g.sum(), 1)), 4), b[g].mean(0).round(1), flush=True)
