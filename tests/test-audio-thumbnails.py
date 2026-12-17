"""Validate the actual WebP files and PWA pre-cache manifest, without production calls."""
from pathlib import Path
from PIL import Image,ImageOps,ImageChops
site=Path(__file__).resolve().parents[1]/'site'
models='hexa d02 ew300 zero-red ea500lm delci shp9500 r30x k361 jt1 m40x sr850'.split()
for model in models:
    original=Image.open(site/'audio-gear'/f'{model}.webp').convert('RGB')
    for size in (256,512):
        path=site/'audio-gear'/f'{model}-{size}.webp'
        thumb=Image.open(path)
        assert thumb.format=='WEBP' and thumb.size==(size,size)
        target=ImageOps.fit(original,(size,size),method=Image.Resampling.LANCZOS,centering=(.5,.3 if model in ('r30x','shp9500') else .5))
        assert ImageChops.difference(thumb.convert('RGB'),target).getbbox() is None,path
print('PASS: 24 square WebP thumbnails match Lanczos reference pixel-for-pixel')
sw=(site/'sw.js').read_text()
assert "needle-v0.6.1" in sw
for model in models:
    for size in (256,512):
        assert f"'./audio-gear/{model}-{size}.webp?v=0.6.1'" in sw
print('PASS: all 24 assets present in versioned PWA pre-cache manifest')
