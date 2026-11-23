"""multi-CLUT skin: a 4bpp texture whose UV islands are split between up to K 16-colour palettes (each triangle picks one CLUT).
quantize(img128, tris_uv, K) -> (index image 128x128 uint8 0..15, palettes [K][16][3], tri_group list)"""
import numpy as np
from PIL import Image, ImageDraw

def islands(tri_st):
    """tri_st: list of (s0,s1,s2) st-index triples. Triangles sharing an st index are one island."""
    par = {}
    def f(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a, b, c in tri_st:
        ra, rb, rc = f(a), f(b), f(c); par[rb] = ra; par[f(rc)] = ra
    return [f(t[0]) for t in tri_st]

def quantize(img, tris_uv, tri_st, K=4, size=128):
    """img: PIL RGB size x size; tris_uv: per tri 3 (u,v) in texel coords 0..size-1"""
    A = np.asarray(img, np.float32)
    isl = islands(tri_st); ids = sorted(set(isl)); I = {k: i for i, k in enumerate(ids)}
    # island mask: rasterise each triangle (grown by a texel) into its island
    owner = np.full((size, size), -1, np.int32)
    for k, uv in zip(isl, tris_uv):
        m = Image.new('L', (size, size), 0); d = ImageDraw.Draw(m)
        d.polygon([tuple(p) for p in uv], fill=1, outline=1)
        owner[np.asarray(m, bool)] = I[k]
    # texels nobody owns: nearest owned texel's island (simple dilation)
    for _ in range(size):
        if (owner >= 0).all(): break
        o = owner.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(np.roll(owner, dy, 0), dx, 1); fill = (o < 0) & (sh >= 0); o[fill] = sh[fill]
        owner = o
    owner[owner < 0] = 0
    n = len(ids)
    # island colour signatures: mean + spread, weighted by area; k-means into K groups
    feats = np.array([A[owner == i].mean(0) if (owner == i).any() else np.zeros(3) for i in range(n)])
    wts = np.array([(owner == i).sum() for i in range(n)], float) + 1
    K = min(K, n)
    rng = np.random.default_rng(1); best = None
    for trial in range(8):
        C = feats[rng.choice(n, K, replace=False, p=wts / wts.sum())]
        for _ in range(30):
            g = np.argmin(((feats[:, None] - C[None]) ** 2).sum(2), 1)
            C = np.array([np.average(feats[g == k], 0, wts[g == k]) if (g == k).any() else C[k] for k in range(K)])
        err = 0; pals = []; idx = np.zeros((size, size), np.uint8)
        for k in range(K):
            m = np.isin(owner, np.where(g == k)[0])
            if not m.any(): pals.append(np.zeros((16, 3), np.uint8)); continue
            px = A[m].astype(np.uint8).reshape(-1, 1, 3)
            q = Image.fromarray(px).quantize(16, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            pal = np.array((q.getpalette() or [])[:48] + [0] * 48, np.uint8)[:48].reshape(16, 3)
            ii = np.asarray(q).reshape(-1); idx[m] = ii; pals.append(pal)
            err += ((pal[ii].astype(float) - A[m]) ** 2).sum()
        if best is None or err < best[0]: best = (err, idx, pals, g.copy())
    err, idx, pals, g = best
    tg = [int(g[I[k]]) for k in isl]
    return idx, pals, tg, owner

def preview(idx, pals, owner_group):
    out = np.zeros(idx.shape + (3,), np.uint8)
    for k, pal in enumerate(pals):
        m = owner_group == k; out[m] = pal[idx[m]]
    return out
