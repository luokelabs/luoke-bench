"""Read single members out of a zip on a web server that honours Range requests (Hugging Face does), also a zip
that was cut into parts (Parts)."""
import bz2, struct, urllib.request, zlib, sys

class Parts:
    """A zip cut byte by byte into parts (videos.zip.001, .002, ...): read as one file."""
    def __init__(self, urls):
        self.urls, self.sizes = list(urls), [size1(u)[0] for u in urls]

    def __len__(self):
        return sum(self.sizes)

    def read(self, start, end):
        out, base = b"", 0
        for u, n in zip(self.urls, self.sizes):
            lo, hi = max(start, base), min(end, base + n - 1)
            if lo <= hi:
                out += _get(u, lo - base, hi - base)
            base += n
        return out


def _get(url, start, end):
    req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except OSError:
            if attempt == 3:
                raise


def get(url, start, end):
    if isinstance(url, Parts):
        return url.read(start, end)
    return _get(url, start, end)


def size1(url):
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:
        return int(r.headers["Content-Length"]), r.geturl()


def size(url):
    if isinstance(url, Parts):
        return len(url), url
    return size1(url)

def listing(url):
    n, url = size(url)
    tail = get(url, max(0, n - 70000), n - 1)
    i = tail.rfind(b"PK\x05\x06")
    cd_size, cd_off = struct.unpack("<II", tail[i + 12:i + 20])
    j = tail.rfind(b"PK\x06\x06")   # zip64
    if cd_off == 0xFFFFFFFF or j >= 0:
        k = tail.rfind(b"PK\x06\x07")
        off64 = struct.unpack("<Q", tail[k + 8:k + 16])[0]
        z = get(url, off64, off64 + 55)
        cd_size, cd_off = struct.unpack("<QQ", z[40:56])
    cd = get(url, cd_off, cd_off + cd_size - 1)
    out, p = {}, 0
    while p < len(cd) and cd[p:p + 4] == b"PK\x01\x02":
        method, = struct.unpack("<H", cd[p + 10:p + 12])
        csize, usize = struct.unpack("<II", cd[p + 20:p + 28])
        nl, el, cl = struct.unpack("<HHH", cd[p + 28:p + 34])
        off, = struct.unpack("<I", cd[p + 42:p + 46])
        name = cd[p + 46:p + 46 + nl].decode("utf-8", "replace")
        extra = cd[p + 46 + nl:p + 46 + nl + el]
        q = 0
        while q < len(extra):
            hid, hl = struct.unpack("<HH", extra[q:q + 4])
            if hid == 1:
                vals = list(struct.unpack("<" + "Q" * (hl // 8), extra[q + 4:q + 4 + hl - hl % 8]))
                if usize == 0xFFFFFFFF: usize = vals.pop(0)
                if csize == 0xFFFFFFFF: csize = vals.pop(0)
                if off == 0xFFFFFFFF: off = vals.pop(0)
            q += 4 + hl
        out[name] = (off, csize, usize, method)
        p += 46 + nl + el + cl
    return url, out

def extract(url, entry):
    off, csize, usize, method = entry
    h = get(url, off, off + 29)
    nl, el = struct.unpack("<HH", h[26:30])
    data = get(url, off + 30 + nl + el, off + 30 + nl + el + csize - 1)
    if method == 8:
        data = zlib.decompress(data, -15)
    elif method == 12:   # bzip2 (Perception Test's zips)
        data = bz2.decompress(data)
    assert len(data) == usize
    return data

if __name__ == "__main__":
    url, ents = listing(sys.argv[1])
    print(len(ents), "entries")
    for k in list(ents)[:int(sys.argv[2]) if len(sys.argv) > 2 else 10]:
        print(k, ents[k])
