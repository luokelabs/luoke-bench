"""Pictures from Wikimedia Commons for vision/photo (own_mc, own_culture, own_hallu).

    python3 -I vision/photo/gen/commons.py info "File:Xiao Long Bao by Junhao!.jpg"      # author, license, page
    python3 -I vision/photo/gen/commons.py search "xiaolongbao" [--limit 20]               # files whose license we can use
    python3 -I vision/photo/gen/commons.py get "File:…" cul_xiaolongbao.jpg                # into <cache>/vision/img/
    python3 -I vision/photo/gen/commons.py fetch                                           # every Commons picture in attribution.json

Only files we may redistribute are taken: public domain, CC0, or CC BY (any version, not SA / NC / ND). A file is saved
as Commons' own scaled copy (`iiurlwidth` 1024), shrunk to at most 1024 px on the long side and re-saved as JPEG
when it is taller or not a JPEG; the author,
license and file page go into vision/photo/attribution.json (keyed by our file name), with the exact URL fetched.
Standard library only; the network is needed only here, not when running the benchmark.
"""
import argparse
import html
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTO = os.path.dirname(HERE)
ATTR = os.path.join(PHOTO, "attribution.json")
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("LUOKE_BENCH_CACHE") or "~/.cache/luoke-bench"))
IMG = os.path.join(CACHE, "vision", "img")
API = "https://commons.wikimedia.org/w/api.php"
UA = "luoke-bench-dataset-builder/0.1 (benchmark build script)"
WIDTH = 1024
LONG = 1024                 # a tall picture is shrunk again to this long side
OK_LICENSE = re.compile(r"^(public domain|pd\b|cc0|cc by \d|cc-by-\d|cc by\s*\d)", re.I)
BAD_LICENSE = re.compile(r"\b(sa|nc|nd)\b|share.?alike|noncommercial|no.?deriv", re.I)


def get_json(params):
    url = API + "?" + urllib.parse.urlencode(dict(params, format="json", formatversion=2))
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def text(v):
    """extmetadata values are HTML: plain text, one line."""
    v = re.sub(r"<[^>]+>", " ", v or "")
    return re.sub(r"\s+", " ", html.unescape(v)).strip()


def usable(license_short):
    s = (license_short or "").strip()
    return bool(OK_LICENSE.match(s)) and not BAD_LICENSE.search(s)


def info(titles):
    """{title: {author, license, license_url, source, url, width, height, description, usable}}"""
    out = {}
    for i in range(0, len(titles), 40):
        d = get_json({"action": "query", "titles": "|".join(titles[i:i + 40]), "prop": "imageinfo",
                      "iiprop": "url|extmetadata|size|mime", "iiurlwidth": WIDTH})
        for p in d["query"]["pages"]:
            ii = (p.get("imageinfo") or [None])[0]
            if not ii:
                out[p["title"]] = None
                continue
            m = ii.get("extmetadata", {})
            lic = text(m.get("LicenseShortName", {}).get("value"))
            out[p["title"]] = {
                "author": text(m.get("Artist", {}).get("value")) or text(m.get("Credit", {}).get("value")),
                "license": lic, "license_url": text(m.get("LicenseUrl", {}).get("value")),
                "source": ii.get("descriptionurl"), "url": ii.get("thumburl") or ii.get("url"),
                "width": ii.get("width"), "height": ii.get("height"), "mime": ii.get("mime"),
                "description": text(m.get("ImageDescription", {}).get("value"))[:300], "usable": usable(lic)}
    return out


def search(query, limit=20):
    d = get_json({"action": "query", "generator": "search", "gsrsearch": f"filetype:bitmap {query}", "gsrnamespace": 6,
                  "gsrlimit": limit, "prop": "imageinfo", "iiprop": "extmetadata|size"})
    rows = []
    for p in (d.get("query") or {}).get("pages", []):
        ii = (p.get("imageinfo") or [{}])[0]
        lic = text(ii.get("extmetadata", {}).get("LicenseShortName", {}).get("value"))
        rows.append((p["title"], lic, usable(lic), ii.get("width"), ii.get("height"),
                     text(ii.get("extmetadata", {}).get("ImageDescription", {}).get("value"))[:120]))
    return rows


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    if data[:3] != b"\xff\xd8\xff" or max(im.size) > LONG:
        im.thumbnail((LONG, LONG))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, "white")
            bg.paste(im, mask=im.split()[-1])
            im = bg
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG", quality=90)
        data = buf.getvalue()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as fh:
        fh.write(data)


def load_attr():
    return json.load(open(ATTR, encoding="utf-8")) if os.path.exists(ATTR) else {}


def save_attr(attr):
    with open(ATTR, "w", encoding="utf-8") as fh:
        json.dump(dict(sorted(attr.items())), fh, ensure_ascii=False, indent=1)
        fh.write("\n")


def get(title, name, force=False):
    title = title if title.startswith("File:") else "File:" + title
    meta = info([title]).get(title)
    if not meta:
        sys.exit(f"{title}: not found on Commons")
    if not meta["usable"] and not force:
        sys.exit(f"{title}: license {meta['license']!r} is not public domain / CC0 / CC BY")
    download(meta["url"], os.path.join(IMG, name))
    attr = load_attr()
    author = meta["author"] or "unknown"
    if "Metropolitan Museum of Art" in author and author.startswith("This file was donated"):
        author = "The Metropolitan Museum of Art"      # Met Open Access files carry a sentence, not a name
    attr[name] = {"author": author, "license": meta["license"], "license_url": meta["license_url"],
                  "source": meta["source"], "file": meta["url"]}
    save_attr(attr)
    return meta


def fetch_all():
    """Every Commons picture attribution.json lists and the cache lacks, from the URL recorded there."""
    n = 0
    for name, a in load_attr().items():
        if a.get("crop_of"):
            continue                                   # cut from another picture by gen_own_culture.py
        if "commons.wikimedia.org" in (a.get("source") or "") and not os.path.exists(os.path.join(IMG, name)):
            download(a["file"], os.path.join(IMG, name))
            n += 1
    print(f"{n} pictures fetched into {IMG}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("info")
    s.add_argument("titles", nargs="+")
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=20)
    s = sub.add_parser("get")
    s.add_argument("title")
    s.add_argument("name")
    sub.add_parser("fetch")
    a = ap.parse_args()
    if a.cmd == "info":
        print(json.dumps(info([t if t.startswith("File:") else "File:" + t for t in a.titles]), ensure_ascii=False, indent=1))
    elif a.cmd == "search":
        for row in search(a.query, a.limit):
            print(("OK " if row[2] else "-- ") + f"{row[0]} | {row[1]} | {row[3]}x{row[4]} | {row[5]}")
    elif a.cmd == "get":
        m = get(a.title, a.name)
        print(f"{a.name}: {m['license']} — {m['author']} — {m['source']}")
    else:
        fetch_all()


if __name__ == "__main__":
    main()
