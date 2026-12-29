# Australian terrain for hillshade and contours

[Latest release and credits](https://github.com/4wdsec/club-terrain-australia/releases/latest) ·
[Download the manifest](https://github.com/4wdsec/club-terrain-australia/releases/latest/download/terrain.json) ·
[All releases](https://github.com/4wdsec/club-terrain-australia/releases)

Show mountains, ridges and valleys on your own map of Australia. The club uses
this terrain for 4WD trip planning. You can use either layer independently in
a web map, an offline mapping application or a GIS workflow that reads PMTiles.

**You supply the basemap.** Use [Australian vector maps](https://github.com/4wdsec/club-maps)
for roads and place names, or choose your own. The [Australian driving graph](https://github.com/4wdsec/club-routing)
is a separate download for routing. You can use the terrain without WordPress,
a club account or a routing engine.

## Choose a layer

| File | What it contains | What you can do with it |
| --- | --- | --- |
| `relief.pmtiles` | Elevation encoded in 256 × 256 Terrarium PNG tiles | Render hillshade, change the light direction, colour elevations or sample approximate heights |
| `contours.pmtiles` | Vector lines with an `elevation` attribute in metres | Draw or label contours, emphasise ridgelines and compare slopes |

Both archives use PMTiles v3, Web Mercator XYZ tiles and zoom levels **8–12**.
The elevation tiles store heights. Your renderer generates the shadows.
For a decoded RGB pixel, height in metres is `256 × R + G + B / 256 − 32768`.

The vector source layer is **`contours`**. It contains positive elevations
at **100 m intervals** at zooms 8–11 and **20 m intervals** at zoom 12.
To style the 100 m index contours, select features where `elevation % 100 == 0`.
Flat areas can have hillshade without any contour lines.

## Get the two archives

The national release is about **5 GB**. Open the
[release assets](https://github.com/4wdsec/club-terrain-australia/releases/latest)
or use the downloader below. GitHub's source ZIP contains only repository files.

> **Using the Club Membership Management plugin?** As a site administrator, set the public terrain repository to `4wdsec/club-terrain-australia` using `FWD_NATIONAL_TERRAIN_RELEASE_REPO`, then choose **Activity Settings → Route planner · Australian terrain → Install Australian terrain**. You can skip the manual steps below.

### Download with Python 3

[**Download the Python script**](https://raw.githubusercontent.com/4wdsec/club-terrain-australia/main/download_terrain.py) · [View the script on GitHub](download_terrain.py)

1. Save `download_terrain.py` in your chosen folder. You can keep all three
   downloaders together. If the link opens as text, use
   **Save Link As** or open the script on GitHub and choose **Download raw file**.
2. Open a terminal in that folder. Run `python3 download_terrain.py` on macOS or Linux,
   or `py -3 download_terrain.py` on Windows. No additional Python packages are needed.
3. The script verifies each part and saves `relief.pmtiles` and `contours.pmtiles` in a subfolder named
   after the release tag.

Run the same command again to resume an interrupted download. Keep
`terrain.json` and the release folder together. Start in a new folder to
download a newer release.

<details>
<summary>Show the Python script</summary>

```python
#!/usr/bin/env python3
"""Download and verify the Australian terrain archives (about 5 GB).

The three Australian data downloaders can share one folder.
Run this script again in the same folder to resume the pinned release.
See https://github.com/4wdsec/club-terrain-australia for data credits and usage.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.request import urlopen

BASE = "https://github.com/4wdsec/club-terrain-australia/releases"


def fetch(tag, name, size, digest):
    print("Downloading", name, flush=True)
    with urlopen(f"{BASE}/download/{tag}/{name}", timeout=120) as response:
        data = response.read(size + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Size or SHA-256 mismatch for {name}")
    return data


def main():
    manifest = Path("terrain.json")
    if not manifest.exists():
        with urlopen(f"{BASE}/latest/download/{manifest}", timeout=60) as response:
            raw = response.read()
        json.loads(raw)
        manifest.write_bytes(raw)

    m = json.loads(manifest.read_bytes())
    tag = m["release"]
    if m["schema"] != 2 or not re.fullmatch(r"terrain-au-[0-9]{14}", tag):
        raise ValueError("Unexpected release or manifest schema")
    folder = Path(tag)
    folder.mkdir(exist_ok=True)

    chunk = 8 * 1024 * 1024
    files = [("relief.pmtiles", m["relief_bytes"]),
             ("contours.pmtiles", m["bytes"] - m["relief_bytes"])]
    digests = m["sha256"]
    if sum((size + chunk - 1) // chunk for _, size in files) != len(digests):
        raise ValueError("Unexpected part count")

    i = 0
    for name, size in files:
        target = folder / name
        partial = folder / (name + ".partial")
        complete = target.exists()
        path = target if complete else partial
        with path.open("rb" if complete else "a+b") as out:
            for offset in range(0, size, chunk):
                n = min(chunk, size - offset)
                out.seek(offset)
                data = out.read(n)
                if len(data) != n or hashlib.sha256(data).hexdigest() != digests[i]:
                    if complete:
                        raise ValueError(f"Existing file failed verification: {path}")
                    data = fetch(tag, f"terrain-{i:04d}.part", n, digests[i])
                    out.truncate(offset)
                    out.seek(offset)
                    out.write(data)
                i += 1
        if path.stat().st_size != size:
            raise ValueError(f"Final verification failed for {path}")
        if not complete:
            partial.rename(target)
        print("Verified", target)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("Stopped. Run again in this folder to resume.") from None
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Download stopped: {error}") from None
```

</details>

### If you already have the parts

Read `terrain.json` (schema 2) and use the tag in `release` for every download.
The list `sha256` covers both files in one continuous sequence. Check each
part against its zero-based entry before appending its raw bytes.

1. Start with `terrain-0000.part` and build **`relief.pmtiles`** until its size
   equals `relief_bytes`.
2. Start **`contours.pmtiles`** with the **next numbered part**. Continue to the
   end of the list. Its size must equal `bytes - relief_bytes`.
3. Each archive can end in a short part. All other parts are 8 MiB.
   To fetch only contours, the first part number is `ceil(relief_bytes / 8388608)`.
   Pad it to four digits. Never restart numbering at zero for contours.

## Try both layers in MapLibre GL JS

Serve the assembled files over HTTPS from a host that supports HTTP byte
ranges. A request for `Range: bytes=0-511` should return **206 Partial Content**
and exactly 512 bytes. Disable whole-file compression for `.pmtiles`. If the
map and data have different origins, enable CORS for your map's origin.

Place both files under `/data/` on your site. In a browser project with
[MapLibre GL JS](https://maplibre.org/maplibre-gl-js/docs/) and
[PMTiles](https://docs.protomaps.com/pmtiles/maplibre) installed, register
the protocol once before creating your map. Skip this step if your basemap
already registers it.

```js
import maplibregl from "maplibre-gl";
import { Protocol } from "pmtiles";

const protocol = new Protocol();
maplibregl.addProtocol("pmtiles", protocol.tile);
```

With an existing MapLibre map named `map`, register this load handler before the
style finishes loading. Pass an existing road or label layer ID as the second argument to keep it above the
terrain. Both sources use the same credits.

```js
function addAustralianTerrain(map, beforeId) {
  const url = file => "pmtiles://" + new URL("/data/" + file, location.href).href;
  const attribution = '<a href="https://github.com/4wdsec/club-terrain-australia#sources-and-credits">Mapzen Terrain Tiles and contributors</a>';
  map.addSource("au-relief", {
    type: "raster-dem", url: url("relief.pmtiles"),
    tileSize: 256, encoding: "terrarium", attribution
  });
  map.addLayer({
    id: "au-hills", type: "hillshade", source: "au-relief",
    paint: { "hillshade-exaggeration": 0.6 }
  }, beforeId);
  map.addSource("au-lines", {
    type: "vector", url: url("contours.pmtiles"), attribution
  });
  map.addLayer({
    id: "au-contours", type: "line", source: "au-lines", "source-layer": "contours",
    paint: {
      "line-color": "#895734",
      "line-width": ["case", ["==", ["%", ["get", "elevation"], 100], 0], 1.3, 0.5]
    }
  }, beforeId);
}

map.on("load", () => {
  addAustralianTerrain(map);
  map.jumpTo({ center: [146.25, -37.02], zoom: 12 }); // Victorian High Country
});
```

## Coverage and limitations

Coverage includes the mainland, Tasmania and selected islands. Generalised
coastlines can omit small islands or shorelines. The Australian Antarctic
Territory is outside the dataset. Applications should handle missing tiles.

Elevations are estimates. A 20 m contour interval describes the height difference
between lines. Actual elevation errors can vary across the map. Check authoritative
sources for surveying, flood assessment, vehicle suitability and safe access.

## Sources and credits

[Terrain Tiles by Mapzen](https://github.com/tilezen/joerd/blob/master/docs/attribution.md)
via [AWS Open Data](https://registry.opendata.aws/terrain-tiles/). SRTM and
GMTED2010 courtesy of the U.S. Geological Survey. ETOPO1 from NOAA.
Australian terrain © Commonwealth of Australia (Geoscience Australia) 2017,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

We repackaged the elevation tiles and derived the contours. Selected offshore
artefacts use coarser zoom-10 samples. A small inland NSW area uses Mapzen
Skadi S33E149. Coverage uses [Natural Earth](https://www.naturalearthdata.com/)
1:10m outlines via [world-atlas 2.0.2](https://github.com/topojson/world-atlas).

Show the terrain credits in your map, identify your own changes and follow
the applicable source licences. Keep the **full attribution and world-atlas
ISC notice** from the [release notes](https://github.com/4wdsec/club-terrain-australia/releases)
with redistributed copies. We aim to publish monthly. Record the tag you
used so others can reproduce your map.
