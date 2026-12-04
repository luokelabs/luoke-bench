"""Crossmodal-3600 photos for vision/album、vision/compare、vision/describe（三处共用）.

The photos are the same ones photo/own uses (vision/fetch.py build_own): XM3600's Chinese split as mteb republished it,
CC BY 2.0, each photo's Flickr author and page recorded in search/ids/xm3600-zh.json. A photo is copied out as
<cache>/vision/img/xm_<id>.jpg, the published bytes (all are at most 768 px on the long side already; a bigger one would
be shrunk to 768).

Where the bytes come from, first that exists:
  --xm-dir DIR      a folder of <id>.jpg (what fetch.py's parquet holds, unpacked)
  --raw DIR         the raw download (fetch.py download --raw DIR): <DIR>/mteb__XM3600T2IRetrieval/zh-corpus/*.parquet
A photo already in the cache is left alone.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
IMG = os.path.join(CACHE, "vision", "img")
ATTR = os.path.join(REPO, "search", "ids", "xm3600-zh.json")
PARQUET = os.path.join("mteb__XM3600T2IRetrieval", "zh-corpus", "test-00000-of-00001.parquet")
LONG = 768


def attribution(ids):
    attr = json.load(open(ATTR, encoding="utf-8"))["attribution"]
    missing = [k for k in ids if k not in attr]
    if missing:
        raise SystemExit(f"没有许可记录的 XM3600 照片：{missing}")
    return {k: attr[k] for k in sorted(set(ids))}


def shrink(data):
    from PIL import Image          # only when a photo is bigger than 768 px
    im = Image.open(io.BytesIO(data))
    if max(im.size) <= LONG:
        return data
    im.thumbnail((LONG, LONG))
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=90)
    return buf.getvalue()


def source_bytes(ids, xm_dir=None, raw=None):
    got = {}
    if xm_dir:
        for k in ids:
            p = os.path.join(xm_dir, k + ".jpg")
            if os.path.exists(p):
                got[k] = open(p, "rb").read()
    rest = set(ids) - set(got)
    if rest and raw:
        import pyarrow.parquet as pq
        pf = pq.ParquetFile(os.path.join(raw, PARQUET))
        for g in range(pf.num_row_groups):
            for row in pf.read_row_group(g, columns=["id", "image"]).to_pylist():
                k = row["id"].removeprefix("corpus-")
                if k in rest:
                    v = row["image"]
                    got[k] = v["bytes"] if isinstance(v, dict) else v
    return got


def copy(ids, xm_dir=None, raw=None):
    """Put xm_<id>.jpg in the cache for every id; returns how many are still missing."""
    os.makedirs(IMG, exist_ok=True)
    need = [k for k in sorted(set(ids)) if not os.path.exists(os.path.join(IMG, f"xm_{k}.jpg"))]
    got = source_bytes(need, xm_dir, raw) if need else {}
    for k, data in got.items():
        with open(os.path.join(IMG, f"xm_{k}.jpg"), "wb") as fh:
            fh.write(shrink(data))
    return [k for k in need if k not in got]


def write_attribution(path, ids):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(attribution(ids), fh, ensure_ascii=False, indent=1)
        fh.write("\n")


def open_photo(k, xm_dir=None, raw=None):
    """A PIL image of photo k (from the cache, else the sources): compare/ edits photos with it."""
    from PIL import Image
    p = os.path.join(IMG, f"xm_{k}.jpg")
    if os.path.exists(p):
        return Image.open(p).convert("RGB")
    data = source_bytes([k], xm_dir, raw).get(k)
    if data is None:
        raise SystemExit(f"找不到照片 {k}：给 --xm-dir 或 --raw")
    return Image.open(io.BytesIO(data)).convert("RGB")
