#!/usr/bin/env python3
"""Decode RGB + depth keyframes from a Dot3D "light" .dpx recording.

usage: dpx_decode.py scan.dpx outdir      (needs gcc + zstd on PATH)

Container: 16-byte magic, u32 version, then [u32 tag][u32 len][payload] chunks.
Keyframe payload: colour = Laplacian pyramid (PNG base + zstd residuals, bias 127, residual channels are Y,Cr,Cb),
geometry = zstd(RVL) 16-bit images.  The 698/706-byte per-frame header is encrypted and is
NOT touched: poses are recovered from the images instead (scan_metrology.py).
"""
import ctypes, io, re, struct, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image

C = r"""
#include <stdint.h>
int rvl(const uint32_t*in,int nw,uint16_t*out,int n){
  int w=0,nib=0;uint32_t cur=0;int prev=0,left=n;uint16_t*o=out;
  #define VLE(v) {int bits=29;v=0;uint32_t x;do{ if(!nib){ if(w>=nw) return w; cur=in[w++];nib=8;} x=cur&0xf0000000u; v|=(x<<1)>>bits; cur<<=4;nib--;bits-=3;}while(x&0x80000000u);}
  while(left>0){uint32_t z,nz,p; VLE(z); if((int)z>left) return -1; left-=z; for(;z;z--)*o++=0;
    VLE(nz); if((int)nz>left) return -2; left-=nz; for(;nz;nz--){VLE(p); int d=(p>>1)^-(int)(p&1); prev+=d; *o++=prev;}}
  return w;}
"""
_d = tempfile.mkdtemp(); Path(_d, "r.c").write_text(C)
subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", f"{_d}/r.so", f"{_d}/r.c"], check=True)
_L = ctypes.CDLL(f"{_d}/r.so")

YCC = np.array([[.299, .587, .114], [.5, -.4187, -.0813], [-.1687, -.3313, .5]], np.float32)  # RGB -> Y,Cr,Cb (zero-centred chroma)

def unz(b):  # payloads are followed by the next block, zstd complains about that but output is complete
    return subprocess.run(["zstd", "-dqc"], input=b, capture_output=True).stdout

def rvl(b, w, h):
    a = np.frombuffer(b[: len(b) // 4 * 4], "<u4").copy(); out = np.zeros(w * h, "<u2")
    r = _L.rvl(a.ctypes.data_as(ctypes.c_void_p), len(a), out.ctypes.data_as(ctypes.c_void_p), w * h)
    if r < 0: raise ValueError(f"RVL overrun {r}")
    return out.reshape(h, w)

def chunks(d):
    if d[:14] != b"DP_LIGHT_DATA_": raise ValueError("not a DP_LIGHT_DATA file")
    o = 20
    while o + 8 <= len(d):
        tag, n = struct.unpack_from("<II", d, o); yield tag, d[o + 8:o + 8 + n]; o += 8 + n

def up(a, w, h):
    return np.asarray([np.asarray(Image.fromarray(a[..., c].astype(np.float32)).resize((w, h), Image.BILINEAR))
                       for c in range(a.shape[2])]).transpose(1, 2, 0)

def frame(b):
    p0 = b.find(b"\x89PNG"); base = np.asarray(Image.open(io.BytesIO(b[p0:])), np.float32)
    lap, geo, raw, last_grey = [], [], None, []
    for m in re.finditer(rb"\x28\xb5\x2f\xfd", b):
        i = m.start(); v = struct.unpack_from("<11i", b, i - 44)
        if v[1] == 40 and v[3] == 105 and v[8] in (1, 3): (lap if v[8] == 3 else last_grey).append((v[4], v[5], unz(b[i:])))
        elif v[1] == 40 and v[3] == 106: geo.append(rvl(unz(b[i:]), v[4], v[5]))
        elif v[4] == 28 and v[6] == 7: raw = rvl(unz(b[i:]), v[7], v[8])
    img = base @ YCC.T
    for w, h, r in lap: img = up(img, w, h) + np.frombuffer(r, np.uint8).reshape(h, w, 3).astype(np.float32) - 127
    return (img @ np.linalg.inv(YCC).T).clip(0, 255).astype(np.uint8), geo, raw

if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); k = 0
    for tag, b in chunks(src.read_bytes()):
        if len(b) < 20000 or b"SLML" not in b: continue
        rgb, geo, raw = frame(b)
        Image.fromarray(rgb).save(out / f"{k:04d}_rgb.png"); np.savez_compressed(out / f"{k:04d}.npz", raw=raw, **{f"g{i}": g for i, g in enumerate(geo)})
        if k % 40 == 0: print(k, rgb.shape, [(g.shape, int(g.min()), int(np.median(g)), int(g.max())) for g in geo + [raw] if g is not None])
        k += 1
    print("frames", k)
