"""Media inventory for the EH reconstruction (photos, panoramas, PDF extracts, WhatsApp exports).

    .venv/bin/python scripts/image_inventory.py

Scans every image source, extracts WhatsApp/chat archives (inputs/whatsapp/**, ~/Downloads/WhatsApp Chat*.zip),
hashes (sha256 = exact duplicate, 64-bit dHash = near duplicate), reads EXIF, classifies from the curated
register below (unknown images -> 'unreviewed'), and writes:
  data/imagery/image_inventory.csv      metadata only (publishable)
  data/imagery/scene_index.json         per-image scene/camera/evidence record (publishable)
  data/imagery/contact_sheets/*.jpg     thumbnails (NOT published: third-party / private pixels; gitignored)
  reports/IMAGE_SOURCE_REGISTER.md
Originals are never modified or moved.
"""
import csv, hashlib, json, pathlib, sys, zipfile
from collections import defaultdict
from PIL import Image, ImageDraw, ExifTags

P = pathlib.Path(__file__).resolve().parents[1]
OUT = P / "data" / "imagery"; SHEETS = OUT / "contact_sheets"; EXTRACT = OUT / "extracted"
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff"}
DOWNLOADS = pathlib.Path.home() / "Downloads"

SOURCES = [  # (group, glob root, pattern, licence / redistribution)
    ("whatsapp_chat_1", P / "inputs/whatsapp/chat_1", "**/*", "private (WhatsApp) - NOT redistributable"),
    ("whatsapp_chat_2", P / "inputs/whatsapp/chat_2", "**/*", "private (WhatsApp) - NOT redistributable"),
    ("paper_notes", P / "inputs/paper_notes", "**/*", "private handwritten notes - NOT redistributable"),
    ("user_exterior", P / "inputs/exterior", "**/*", "user photographs - redistribution needs owner consent"),
    ("user_interior", P / "inputs/interior", "**/*", "user photographs - redistribution needs owner consent"),
    ("whatsapp_extracted", EXTRACT, "**/*", "private (WhatsApp export) - NOT redistributable"),
    ("ciu_map_photos", P / "data/raw/web/ciu_photos", "*.jpg", "(c) CIU - cited by URL, not redistributed"),
    ("ciu_web_photos", P / "data/raw/web/ciu_photos_extra", "*.jpg", "(c) CIU - cited by URL, not redistributed"),
    ("ciu_sdg7_pdf", P / "data/raw/imagery/sdg7/crops", "*.jpg", "(c) CIU SDG 7 report 2021 - cited by URL, not redistributed"),
    ("ciu_tour", P / "data/raw/ciu_tour", "*.jpg", "(c) CIU 3DVista tour - used under CIU permission stated by the owner; not redistributed"),
    ("commons", P / "data/raw/web/commons", "*.jpg", "CC BY-SA (Wikimedia Commons) - see IMAGE_SOURCE_LICENSES.md"),
    ("commons_panoramio", P / "data/raw/web/openverse", "*.jpg", "CC BY-SA 3.0 (ismail soytekinoglu, Panoramio via Commons)"),
]

# curated register: substring of file name -> classification (reviewed by eye, 2026-12-21..23)
REG = [
    ("ciu-education-humanities-1", dict(building="EH", view="exterior", floor="L0-L2", room="", subject="SW end wall + SE facade + corner porch, ground level",
        evidence="architectural", features="cladding bands; window boxes; lettering; trays; inclined glass louvers; ribbon glazing; porch; paving",
        photogrammetry="no - single view, no overlap", metrology="yes - used for single-view metrology")),
    ("ciu-education-humanities-2", dict(building="EH", view="interior", floor="L0", room="corridor hall", subject="corridor hall under light well",
        evidence="architectural", features="light-well void + skylight; solid upstands; stone floor; beige dado; timber doors; ceiling height",
        photogrammetry="no - single view", metrology="yes - hall ~7-10 m wall to wall (QA perspective analysis)")),
    ("ciu-education-humanities-3", dict(building="EH", view="interior", floor="?", room="lab", subject="psychology/EEG lab with PCs",
        evidence="equipment", features="PC workstations; wall finish; pictures", photogrammetry="no", metrology="no")),
    ("ciu-arts-and-sciences-faculty", dict(building="EH (probable)", view="interior", floor="?", room="corridor", subject="people in a corridor (faculty web page)",
        evidence="architectural (corroborating)", features="polished grey floor; timber door; beige wall - matches photo 2", photogrammetry="no", metrology="no")),
    ("sdg7_p3_rgb_NW", dict(building="EH", view="exterior", floor="L0-L2", room="", subject="NW facade RGB pair of a thermogram (2021 audit; re-identified by V3 QA: flush, no trays/louvers)",
        evidence="architectural + energy-audit (RGB)", features="flush ribbon glazing with spandrel bands; top-hung sashes; long SOLID ground-floor wall stretch (oblique view); bare ground",
        photogrammetry="no - low res", metrology="no")),
    ("sdg7_p3_rgb_", dict(building="EH", view="exterior", floor="L0-L2", room="", subject="SE facade / SW end RGB pair of a thermogram (2021 audit)",
        evidence="energy-audit (RGB)", features="louvers partly open; trays; glazing; SW end bands", photogrammetry="no - low res, 4 unrelated views", metrology="no")),
    ("sdg7_p3_thermal_", dict(building="EH", view="exterior", floor="L0-L2", room="", subject="thermogram of the facade (2021 audit)",
        evidence="energy-audit (THERMAL)", features="surface temperatures; hot slab edges/louver zones", photogrammetry="no", metrology="no")),
    ("sdg7_p3_sketchup", dict(building="EH", view="model", floor="", room="", subject="audit team SketchUp massing + sun path",
        evidence="massing (third-party model)", features="footprint bend; 3-storey block", photogrammetry="no", metrology="no")),
    ("panorama_2D56B95F", dict(building="EH + campus", view="aerial 360", floor="", room="", subject="CIU Arena drone 360 (NE of EH)",
        evidence="architectural", features="NE end; NW facade; roof volumes", photogrammetry="no - only 2 panoramas show EH", metrology="proportion check")),
    ("persp_arena", dict(building="EH", view="aerial", floor="", room="", subject="perspective crop from the Arena panorama",
        evidence="architectural", features="NE end; NW facade; loggias", photogrammetry="no", metrology="proportion check")),
    ("arena_", dict(building="EH", view="aerial", floor="", room="", subject="crop of the Arena panorama", evidence="architectural",
        features="NE end; NW facade", photogrammetry="no", metrology="no")),
    ("panorama_65F64E1B", dict(building="EH + campus", view="aerial oblique", floor="", room="", subject="start12 high drone view from the S",
        evidence="architectural", features="SE facade; SW end; roof", photogrammetry="no", metrology="no")),
    ("start12", dict(building="EH", view="aerial", floor="", room="", subject="crop of start12", evidence="architectural",
        features="SE facade; roof; SE recessed bay", photogrammetry="no", metrology="no")),
    ("panorama_1052310F", dict(building="campus (not EH)", view="aerial 360", floor="", room="", subject="Student Services drone 360",
        evidence="context", features="EH hidden by trees", photogrammetry="no", metrology="no")),
    ("ss_", dict(building="campus (not EH)", view="aerial", floor="", room="", subject="crop of Student Services pano", evidence="context",
        features="", photogrammetry="no", metrology="no")),
    ("panorama_224D79C2", dict(building="campus (not EH)", view="aerial 360", floor="", room="", subject="ST building drone 360",
        evidence="context", features="EH ~330 m away, a speck", photogrammetry="no", metrology="no")),
    ("st_equirect", dict(building="campus (not EH)", view="aerial", floor="", room="", subject="ST pano preview", evidence="context",
        features="", photogrammetry="no", metrology="no")),
    ("thumbs_contact", dict(building="campus", view="contact sheet", floor="", room="", subject="tour thumbnails", evidence="index",
        features="", photogrammetry="no", metrology="no")),
    ("panoramio", dict(building="EH + campus", view="aerial oblique (2007/08)", floor="", room="", subject="Panoramio aerial, SE facade under construction/new",
        evidence="architectural", features="SE trays; SW end; porch; SE bay", photogrammetry="no", metrology="no")),
    ("CIU_Campus", dict(building="campus", view="aerial", floor="", room="", subject="Commons campus photo", evidence="context",
        features="EH not identifiable", photogrammetry="no", metrology="no")),
    ("Cyprus_International_University_campus", dict(building="campus", view="ground", floor="", room="", subject="Commons campus photo",
        evidence="context", features="EH not identifiable", photogrammetry="no", metrology="no")),
    ("commons_CIU_Library", dict(building="library (not EH)", view="ground", floor="", room="", subject="CIU library", evidence="context",
        features="", photogrammetry="no", metrology="no")),
]
URL = {"ciu_map_photos": "https://www.ciu.edu.tr/map/campus/20-Egitim%20ve%20Insani%20Bilimler%20Merkezi/{name}",
       "ciu_web_photos": "https://ciu.edu.tr/sites/default/files/2022-06/{name}",
       "ciu_sdg7_pdf": "https://ciu.edu.tr/sites/default/files/2022-06/SDG%207%20Clean%20and%20Affordable%20Energy%20Report.pdf (p.3, image crop)",
       "ciu_tour": "https://ciu.edu.tr/virtualtour/ (media/)"}


def classify(name):
    for key, d in REG:
        if key in name:
            return d
    return dict(building="?", view="?", floor="?", room="?", subject="UNREVIEWED", evidence="unreviewed", features="", photogrammetry="?", metrology="?")


def extract_archives():
    found = []
    cands = list((P / "inputs" / "whatsapp").rglob("*.zip")) + list(DOWNLOADS.glob("WhatsApp Chat*.zip"))
    for z in cands:
        dst = EXTRACT / z.stem.replace(" ", "_")
        dst.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(z) as zf:
            for m in zf.infolist():
                pth = pathlib.PurePosixPath(m.filename)
                if m.is_dir() or ".." in pth.parts or pth.is_absolute():
                    continue  # no path traversal
                if pth.suffix.lower() in IMG_EXT | {".txt", ".pdf", ".mp4", ".opus"}:
                    out = dst / pth.name
                    if not out.exists():
                        out.write_bytes(zf.read(m))
        found.append(str(z))
    return found


def dhash(im, n=8):
    g = im.convert("L").resize((n + 1, n))
    px = list(g.tobytes())
    bits = 0
    for r in range(n):
        for c in range(n):
            bits = (bits << 1) | (px[r * (n + 1) + c] > px[r * (n + 1) + c + 1])
    return bits


def exif(im):
    try:
        ex = im.getexif()
    except Exception:
        return {}
    tags = {ExifTags.TAGS.get(k, k): v for k, v in ex.items()}
    sub = ex.get_ifd(0x8769) if hasattr(ex, "get_ifd") else {}
    tags.update({ExifTags.TAGS.get(k, k): v for k, v in sub.items()})
    gps = ex.get_ifd(0x8825) if hasattr(ex, "get_ifd") else {}
    return {"datetime": str(tags.get("DateTimeOriginal", tags.get("DateTime", ""))), "make": str(tags.get("Make", "")).strip(),
            "model": str(tags.get("Model", "")).strip(), "focal_mm": str(tags.get("FocalLength", "")), "gps": "yes" if gps else ""}


def main():
    OUT.mkdir(parents=True, exist_ok=True); SHEETS.mkdir(exist_ok=True)
    archives = extract_archives()
    rows, groups = [], defaultdict(list)
    for group, root, pat, lic in SOURCES:
        if not root.exists():
            continue
        for f in sorted(root.glob(pat)):
            if not f.is_file() or f.suffix.lower() not in IMG_EXT:
                continue
            try:
                im = Image.open(f); im.load()
            except Exception as ex:
                rows.append(dict(group=group, file=str(f.relative_to(P)), error=repr(ex))); continue
            c = classify(f.name)
            row = dict(id=f"IMG{len(rows) + 1:04d}", group=group, file=str(f.relative_to(P)), sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                       bytes=f.stat().st_size, width=im.width, height=im.height, dhash=f"{dhash(im):016x}", **exif(im), licence=lic,
                       url=URL.get(group, "").format(name=f.name), **c, exact_dup_of="", near_dup_of="")
            rows.append(row); groups[group].append((row, im))
    # duplicates
    by_sha, seen = {}, []
    for r in rows:
        if "sha256" not in r:
            continue
        if r["sha256"] in by_sha:
            r["exact_dup_of"] = by_sha[r["sha256"]]
        else:
            by_sha[r["sha256"]] = r["id"]
        h = int(r["dhash"], 16)
        for oid, oh in seen:
            if bin(h ^ oh).count("1") <= 6:
                r["near_dup_of"] = oid; break
        seen.append((r["id"], h))
    keys = ["id", "group", "file", "building", "view", "floor", "room", "subject", "evidence", "features", "photogrammetry", "metrology",
            "width", "height", "bytes", "datetime", "make", "model", "focal_mm", "gps", "sha256", "dhash", "exact_dup_of", "near_dup_of", "licence", "url"]
    with open(OUT / "image_inventory.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    # contact sheets (local only)
    for group, items in groups.items():
        W, H, cols = 320, 240, 6
        rws = (len(items) + cols - 1) // cols
        sh = Image.new("RGB", (W * cols, (H + 30) * rws), "white"); d = ImageDraw.Draw(sh)
        for i, (r, im) in enumerate(items):
            t = im.convert("RGB"); t.thumbnail((W - 6, H - 6))
            x, y = (i % cols) * W, (i // cols) * (H + 30)
            sh.paste(t, (x + 3, y + 3)); d.text((x + 4, y + H), f"{r['id']} {r['evidence'][:22]}", fill="black")
            d.text((x + 4, y + H + 12), pathlib.Path(r["file"]).name[:44], fill="gray")
        sh.save(SHEETS / f"{group}.jpg", quality=82)
    # scene index
    tour = {p["id"]: p for p in json.load(open(P / "data/raw/ciu_tour/panoramas.json"))} if (P / "data/raw/ciu_tour/panoramas.json").exists() else {}
    scenes = []
    for r in rows:
        if "sha256" not in r or r["exact_dup_of"]:
            continue
        s = {k: r[k] for k in ("id", "file", "group", "building", "view", "floor", "room", "subject", "evidence", "features", "photogrammetry", "metrology", "licence")}
        pid = next((k for k in tour if k in r["file"]), None)
        if pid:
            s["tour_panorama"] = tour[pid]
        s["used_for"] = {"ciu-education-humanities-1": "SW end + SE facade geometry, storey levels (metrology)",
                         "ciu-education-humanities-2": "V3 interior: central hall ~9.5 m, light-well void/shaft/skylight, floor/wall/door finishes, camera height ~0.95 m",
                         "persp_arena": "NE end + NW facade + loggias", "start12": "roof volumes, SE recessed bay",
                         "panoramio": "SE trays + SW porch corroboration", "sdg7_p3_rgb_SE": "louver/tray corroboration (energy-audit RGB)", "sdg7_p3_rgb_SW": "SW end bands corroboration", "sdg7_p3_rgb_NW": "NW flush glazing corroboration; NEW: solid L0 wall stretch (not yet modelled)"}.get(
            next((k for k in ("ciu-education-humanities-1", "ciu-education-humanities-2", "persp_arena", "start12", "panoramio", "sdg7_p3_rgb_SE", "sdg7_p3_rgb_SW", "sdg7_p3_rgb_NW") if k in r["file"]), ""), "")
        scenes.append(s)
    json.dump({"generated_by": "scripts/image_inventory.py", "archives_extracted": archives, "n_images": len(rows), "scenes": scenes},
              open(OUT / "scene_index.json", "w"), indent=1)
    # report
    cnt = defaultdict(int)
    for r in rows:
        cnt[(r.get("group"), r.get("evidence"))] += 1
    empty = [str(root.relative_to(P)) for g, root, _, _ in SOURCES if root.is_relative_to(P / "inputs") and (not root.exists() or not any(root.rglob("*.*")))]
    L = ["# Image source register (generated by `scripts/image_inventory.py`)", "",
         f"**{len(rows)} images** inventoried; exact duplicates: {sum(1 for r in rows if r.get('exact_dup_of'))}; "
         f"near duplicates (dHash ≤ 6 bits): {sum(1 for r in rows if r.get('near_dup_of'))}.", "",
         "## Status of private inputs", "",
         f"- WhatsApp / chat archives found: **{len(archives)}** (searched `inputs/whatsapp/**/*.zip`, `~/Downloads/WhatsApp Chat*.zip`).",
         f"- Empty input folders: {', '.join('`' + e + '`' for e in empty) or 'none'}.",
         "- **No WhatsApp photos, handwritten notes or user site photos were available to this run.** The two user corner photos used for V3 "
         "facade corrections (2026-12-21) were shared in chat and are not stored in the repo. Drop exports into `inputs/` and re-run: "
         "everything below regenerates, new files are flagged `UNREVIEWED` until classified in the `REG` table.", "",
         "## Evidence classes", "",
         "| Group | Evidence class | Images |", "|---|---|---|"]
    L += [f"| {g} | {e} | {n} |" for (g, e), n in sorted(cnt.items())]
    L += ["", "Architectural evidence (shape, finishes) and energy-audit evidence (thermograms and their RGB pairs, equipment) are kept separate "
          "in the `evidence` column. Thermal images are never used for geometry.", "",
          "## Architecturally useful images", "", "| Id | File | Shows | Used for | Photogrammetry |", "|---|---|---|---|---|"]
    for s in scenes:
        if s["evidence"].startswith("architectural") and "EH" in s["building"]:
            L.append(f"| {s['id']} | `{pathlib.Path(s['file']).name}` | {s['subject']} | {s.get('used_for', '')} | {s['photogrammetry']} |")
    L += ["", "## Photogrammetry verdict", "",
          "No subset of the lawful images has the ≥ 4 overlapping, parallax-separated views of one surface that SfM needs: each EH facade "
          "appears in 1-2 images taken years apart, from different heights, with different lighting. COLMAP / OpenMVG / Nerfstudio / "
          "Gaussian splatting were therefore **not run on EH** (a splat or point cloud from these inputs would be fabricated detail). "
          "The tour's '3D Aerial' is a Luma AI capture hosted on cdn-luma.com by a third party (creator: AytacKorkusuz); it was not "
          "downloaded. With written permission from CIU + the creator it would be the strongest 3D source available.", "",
          "## Redistribution", "", "Pixels from CIU, the tour, the SDG 7 PDF and private inputs are not committed (see `.gitignore`); "
          "contact sheets stay local. This register, the CSV and the scene index hold metadata and URLs only."]
    (P / "reports" / "IMAGE_SOURCE_REGISTER.md").write_text("\n".join(L) + "\n")
    print(f"inventory: {len(rows)} images, {len(groups)} groups, archives {len(archives)}")


if __name__ == "__main__":
    sys.exit(main())
