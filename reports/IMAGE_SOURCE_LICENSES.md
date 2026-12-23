# Image Source Licences — CIU EH Exterior

**TL;DR**
- **Usable for public derivative work:** only the 2008 Panoramio aerial (CC BY-SA 3.0, Wikimedia Commons). Attribution is required, and derived works must be share-alike.
- **Reference only, not redistributed:** the 3 CIU campus-map photos (© CIU).
- **Excluded:** Google Street View, Maps and Earth (ToS forbid 3D derivatives).
- **Used under user-stated CIU authorisation (2026-12-21, document to be filed):** the CIU 3DVista virtual tour (4 aerial panoramas; not redistributed).
- **No coverage or no access:** OpenAerialMap (0 scenes), KartaView (0 photos within 200 m), Mapillary (API token required, none available), Flickr (no key; feeds blocked), Openverse (searched; anonymous rate limit hit after 2 queries, both returning nothing new).
- **Commons geosearch** (1 km) found 7 files; only the Panoramio aerial shows EH.

| Source / image | URL | Licence | Download | Process / measure | Derivative 3D | Public redistribution | Decision |
|---|---|---|---|---|---|---|---|
| Panoramio aerial by ismail soytekinoğlu (2007/08) | https://commons.wikimedia.org/wiki/File:K%C4%B1br%C4%B1s_yak%C4%B1n_do%C4%9Fu_%C3%BCn%C3%BCversitesi_by_ismail_soytekino%C4%9Flu_-_panoramio.jpg | CC BY-SA 3.0 | Yes | Yes | Yes (attribute; share-alike) | Yes with attribution + BY-SA | **USED** as facade evidence. The image is not committed (kept local); it is cited by URL |
| CIU campus-map photo 1–3 | https://www.ciu.edu.tr/map/ (`campus/20-Egitim ve Insani Bilimler Merkezi/…`) | © CIU, all rights reserved | Viewed / cached locally | Visual reference only | Facts (feature presence) only; no texture or image reuse | **No** | Reference only, gitignored |
| CIU 360° virtual tour (3DVista player, creator Aytaç Korkusuz) | https://www.ciu.edu.tr/virtualtour/ | © CIU; **used under CIU authorisation claimed by the project owner on 2026-12-21. Permission document to be filed.** | Yes (under authorisation): 4 panoramas, `scripts/ciu_tour_fetch.py`, sequential + delay | Yes (under authorisation) | Facade facts only, under authorisation | **No**: panoramas are gitignored in `data/raw/ciu_tour/` and never committed | **USED** for EH facade/roof evidence (`reports/ciu_tour_evidence.md`). Embedded Luma AI capture on cdn-luma.com is **not CIU-hosted**, so not downloaded |
| CIU_Campus.jpg (2019 drone) | https://commons.wikimedia.org/wiki/File:CIU_Campus.jpg | CC BY-SA 4.0 | Yes | Yes | Yes | Yes with attribution | Checked; EH not identifiable at usable scale → not used |
| Cyprus International University campus 1 / 2 (2006) | Commons, d u y g u | CC BY 2.0 | Yes | Yes | Yes | Yes | Predates EH (2008) → not used |
| CIU Campus Life, CIU Library (Commons) | Commons, uploader CIU | GFDL | Yes | Yes | Yes | Yes | Banner images, no EH → not used |
| Openverse (Flickr + Commons index) | https://api.openverse.org/v1/images/ | per image | — | — | — | — | Queries: "Cyprus International University" (103 hits, no EH; only 2006 photos and unrelated event photos), "Uluslararası Kıbrıs Üniversitesi" (4: logo, 2006 photos, a portrait). Further queries were throttled (anonymous daily limit) |
| Wikimedia Commons geosearch 1 km around 35.2218, 33.4180 | Commons API | per file | — | — | — | — | 7 files: Panoramio aerial (used), CIU_Campus.jpg, mosques/castle (irrelevant) |
| Mapillary | https://graph.mapillary.com | CC BY-SA 4.0 (imagery) | Needs OAuth token | — | — | — | **Not accessed**: no token available; none invented |
| KartaView | https://kartaview.org | CC BY-SA 4.0 | — | — | — | — | 0 photos within 200 m (data-hunter check); API endpoints now return 404/empty |
| OpenAerialMap | https://api.openaerialmap.org/meta | CC BY 4.0 | — | — | — | — | 0 scenes in bbox 33.41–33.425 E, 35.215–35.23 N |
| Flickr | flickr.com | per photo | Key needed for search API | — | — | — | Public feeds returned HTML (blocked). Not searchable without a key; Openverse covers CC Flickr |
| Sentinel-2 (ESA Copernicus) | earth-search STAC | Copernicus open licence | Yes | Yes | Yes | Yes | Used at 10 m for position only (cannot resolve facade detail) |
| **Google Street View / Maps / Earth (incl. the 2 panoramas in the brief)** | maps.google.com | Google Maps Platform ToS | **No** | **No** | **Prohibited** | **No** | **EXCLUDED.** Only panorama IDs and camera coordinates are kept as metadata |

## Required attribution (if the Panoramio image or derived facade facts are published)
"Facade evidence: photo by ismail soytekinoğlu (Panoramio), via Wikimedia Commons, CC BY-SA 3.0, https://creativecommons.org/licenses/by-sa/3.0/"
