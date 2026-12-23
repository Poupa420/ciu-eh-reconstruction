#!/usr/bin/env python3
"""List and fetch panoramas of the CIU-hosted 3DVista virtual tour (https://www.ciu.edu.tr/virtualtour/).
Use ONLY under CIU's authorisation (claimed by the project owner 2026-12-21; permission document to be filed).
Output goes to data/raw/ciu_tour/ (gitignored; never redistribute). No Google content is touched.

  .venv/bin/python scripts/ciu_tour_fetch.py --list
  .venv/bin/python scripts/ciu_tour_fetch.py --thumbs
  .venv/bin/python scripts/ciu_tour_fetch.py --fetch <panorama_id> [...]   # level-1 cube (2560 px faces) -> equirect
"""
import argparse, io, json, pathlib, re, sys, time, urllib.error, urllib.request
import numpy as np
from PIL import Image

P = pathlib.Path(__file__).resolve().parents[1]
OUT = P / "data" / "raw" / "ciu_tour"
BASE = "https://www.ciu.edu.tr/virtualtour/"
UA = {"User-Agent": "ciu-eh-reconstruction/0.1 (authorised by CIU; research)"}
FACES = "f r b l u d"  # 3DVista folder names
LEVEL, TILES, TILE = 0, 5, 512  # level 0 = 5x5 tiles of 512 px per face (2560 px); level 1 is 3x3
DELAY = 0.25


def get(url):
    """Polite sequential GET; stop the run on 403/429 (we must not hammer CIU's server)."""
    time.sleep(DELAY)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            sys.exit(f"stopping: HTTP {e.code} on {url}")
        raise


def tour():
    for name in ("script_general.js", "locale/en.txt"):
        f = OUT / pathlib.Path(name).name
        if not f.exists():
            f.write_bytes(get(BASE + name))
    s = (OUT / "script_general.js").read_text()
    labels = dict(re.findall(r"(panorama_\S+)\.label = (.*)", (OUT / "en.txt").read_text()))
    panos = []
    for m in re.finditer(r'"id":"(panorama_[0-9A-F_]{36})"', s):
        pid = m.group(1)
        blk = s[m.start():m.start() + 4000]
        if '"class":"Panorama"' not in blk[:3000] and "hfov" not in blk:
            continue
        adj = re.findall(r'"panorama":"this\.(panorama_[0-9A-F_]+)"[^}]*?"yaw":(-?[\d.]+)', blk)
        panos.append({"id": pid, "label": labels.get(pid, "?").strip(),
                      "hfov": (re.search(r'"hfov":([\d.]+)', blk) or [None, None])[1],
                      "adjacent": [{"to": a, "yaw": float(y)} for a, y in adj]})
    uniq = {p["id"]: p for p in panos}
    return list(uniq.values())


def thumbs(panos):
    for p in panos:
        f = OUT / f"{p['id']}_t.webp"
        if not f.exists():
            f.write_bytes(get(f"{BASE}media/{p['id']}_t.webp"))
        Image.open(f).convert("RGB").save(f.with_suffix(".jpg"))
        print("thumb", f.with_suffix(".jpg").name, p["label"])


def fetch(pid):
    import py360convert
    faces = {}
    for fc in FACES.split():
        img = Image.new("RGB", (TILES * TILE, TILES * TILE))
        for r in range(TILES):
            for c in range(TILES):
                t = OUT / "tiles" / pid / fc / f"{r}_{c}.webp"
                if not t.exists():
                    t.parent.mkdir(parents=True, exist_ok=True)
                    data = get(f"{BASE}media/{pid}_0/{fc}/{LEVEL}/{r}_{c}.webp")
                    if not data.startswith(b"RIFF"):
                        sys.exit(f"not an image (HTML fallback?): {pid} {fc} {r}_{c}")
                    t.write_bytes(data)
                img.paste(Image.open(t).convert("RGB"), (c * TILE, r * TILE))
        faces[fc] = np.asarray(img)
        img.save(OUT / f"{pid}_face_{fc}.jpg", quality=92)
    # py360convert dict order: F R B L U D
    eq = py360convert.c2e({"F": faces["f"], "R": faces["r"], "B": faces["b"], "L": faces["l"],
                           "U": faces["u"], "D": faces["d"]}, h=4096, w=8192, cube_format="dict")
    Image.fromarray(eq.astype(np.uint8)).save(OUT / f"{pid}_equirect.jpg", quality=92)
    print("equirect", f"{pid}_equirect.jpg")


def fetch_flat(pid, level, n, rows=None, cols=None):
    """Flat (non-cube) 3DVista image, e.g. 'start12' aerial: level grid n x n tiles of 512 px; optional tile window."""
    rows, cols = rows or range(n), cols or range(n)
    img = Image.new("RGB", (len(cols) * TILE, len(rows) * TILE))
    for i, r in enumerate(rows):
        for j, c in enumerate(cols):
            t = OUT / "tiles" / pid / f"f{level}" / f"{r}_{c}.webp"
            if not t.exists():
                t.parent.mkdir(parents=True, exist_ok=True)
                data = get(f"{BASE}media/{pid}_0/f/{level}/{r}_{c}.webp")
                if not data.startswith(b"RIFF"):
                    continue  # edge tile beyond image
                t.write_bytes(data)
            img.paste(Image.open(t).convert("RGB"), (j * TILE, i * TILE))
    name = OUT / f"{pid}_flat_L{level}_r{rows[0]}-{rows[-1]}_c{cols[0]}-{cols[-1]}.jpg"
    img.save(name, quality=92); print("flat", name.name)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true"); ap.add_argument("--thumbs", action="store_true")
    ap.add_argument("--fetch", nargs="*")
    ap.add_argument("--flat", nargs="+", metavar="PID LEVEL N [R0 R1 C0 C1]", help="flat image: id level grid [tile window]")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    ps = tour()
    json.dump(ps, open(OUT / "panoramas.json", "w"), indent=1)
    if a.list or not (a.thumbs or a.fetch):
        for p in ps:
            print(p["id"], "|", p["label"], "| hfov", p["hfov"], "| adjacent:", [(x["to"][9:17], x["yaw"]) for x in p["adjacent"]])
    if a.thumbs:
        thumbs(ps)
    for pid in a.fetch or []:
        fetch(pid)
    if a.flat:
        pid, lv, n = a.flat[0], int(a.flat[1]), int(a.flat[2])
        w = list(map(int, a.flat[3:7])) if len(a.flat) >= 7 else None
        fetch_flat(pid, lv, n, *( (range(w[0], w[1] + 1), range(w[2], w[3] + 1)) if w else ()))
