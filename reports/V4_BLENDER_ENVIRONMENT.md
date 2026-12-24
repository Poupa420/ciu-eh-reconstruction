# V4 Blender environment

Blender 5.2.3 LTS (`/usr/bin/blender`, distribution package), Python 3.14, EEVEE on a GTX 1650 Ti (OpenGL). Checked 2026-12-23.

## Diagnosis

| Reported | Finding |
|---|---|
| Missing `cattrs` | Reproduced only with `--factory-startup`: `bl_pkg` fails to register because `_bpy_internal/http/downloader.py` imports `cattrs`. The distribution package does not ship it. |
| Missing `numpy` | Same cause. With `--factory-startup` and miniforge first on `PATH`, Blender's Python uses the miniforge prefix, which has no numpy for 3.14. With a system `PATH` it finds the distribution's numpy 2.4.6. |
| MPFB registration errors | Not reproduced. MPFB 2.0.18 registers without errors in a normal start. It needs numpy, so the missing numpy may have caused the earlier errors; that was not confirmed. |

The modules are already in Blender's own user folder, `~/.config/blender/5.2/scripts/modules` (numpy 2.5.5, cattrs 26.2.1, attrs, requests; installed 2026-12-21). `--factory-startup` skips that folder.

**Fix: run without `--factory-startup`.** `blender_v4.py` starts normally and then calls `read_factory_settings(use_empty=True)` in the script. That gives a clean scene, keeps the module path, and leaves MPFB unloaded for the session. Nothing was installed, disabled, or deleted, and no preference was saved. `scripts/blender_v3.py` still recommends `--factory-startup` in its header; that causes the messages above.

## Proof

| Check | Command | Result |
|---|---|---|
| Headless start | `blender -b --python probe.py`, with miniforge first and with a system `PATH` | no errors, all 9 enabled add-ons registered |
| Window start | `xvfb-run -a blender --python-expr ...` (virtual display, not the desktop session) | window opened and closed, no errors |
| V3 file | `open_mainfile("models/EH_DigitalTwin_V3.blend")` | 965 objects, 34 materials |
| Generate, material, render | cube, sun, camera, EEVEE 480x270 | 6.7 s including shader compilation, image checked |
| GLB export | `export_scene.gltf` | written |
| V4 pipeline | `blender -b --python-exit-code 1 --python scripts/v4/blender_v4.py` | 2 GLB, 2 .blend, 13 renders at 3840x2160 in about 2 min, no errors; script check: 91 shading objects opaque, 438 glazing objects see-through |

## Limits that remain

- The glTF exporter prints two `ERROR` lines at each export: the Draco and MeshOptimizer libraries are not in this package. Only compressed export is affected; V4 exports uncompressed.
- OpenImageIO, OpenColorIO, OpenVDB, USD and MaterialX Python modules are not in this package. V4 does not use them.
- Cycles has no denoiser in this build, so V4 renders with EEVEE.

EEVEE ran out of shadow memory in the two 4K interior views at first ("Shadow buffer full"). The script now uses a 1024 MB shadow pool and a lower shadow resolution for those two views; the final run printed no such message.
