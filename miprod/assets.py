"""Original assets generated from scratch: skin PNG, soundtrack WAV, NBT structure."""
import math, os, struct, zlib, gzip, random

# ---------------- PNG ----------------

def write_png(path, w, h, rgba):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw.extend(rgba[y * w * 4:(y + 1) * w * 4])

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def make_skin(path, base=(44, 48, 62), trim=(196, 168, 96), hood=(30, 32, 40), skin=(214, 170, 132)):
    W = H = 64
    px = bytearray(W * H * 4)

    def put(x, y, rgb, a=255):
        i = (y * W + x) * 4
        px[i:i + 4] = bytes((rgb[0], rgb[1], rgb[2], a))

    def rect(x, y, w, h, rgb, a=255):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if 0 <= xx < W and 0 <= yy < H:
                    put(xx, yy, rgb, a)

    def shade(rgb, f):
        return tuple(max(0, min(255, int(c * f))) for c in rgb)

    # transparent overlay regions of a 64x64 skin
    for (x, y, w, h) in [(32, 0, 32, 16), (16, 32, 24, 16), (40, 32, 16, 16),
                         (48, 48, 16, 16), (0, 32, 16, 16), (0, 48, 16, 16)]:
        rect(x, y, w, h, (0, 0, 0), 0)

    # head: hood colour, face on the front face
    rect(0, 0, 32, 16, hood)
    rect(8, 8, 8, 8, skin)          # front face
    rect(8, 8, 8, 2, hood)          # brow shadow
    rect(9, 11, 2, 1, (24, 24, 30))  # eyes
    rect(13, 11, 2, 1, (24, 24, 30))
    rect(8, 13, 8, 1, shade(skin, 0.85))
    rect(10, 15, 4, 1, shade(skin, 0.9))  # mouth line
    rect(0, 8, 8, 8, hood)          # right side
    rect(16, 8, 8, 8, hood)         # left side
    rect(24, 8, 8, 8, hood)         # back
    rect(8, 0, 8, 8, shade(hood, 1.15))   # top
    rect(16, 0, 8, 8, shade(hood, 0.7))   # bottom

    # body: cloak with a trim stripe
    rect(16, 16, 24, 16, base)
    rect(20, 20, 8, 12, base)       # front
    rect(20, 20, 8, 1, shade(base, 1.3))
    rect(23, 20, 2, 12, trim)       # front trim
    rect(16, 20, 4, 12, shade(base, 0.8))   # right
    rect(28, 20, 4, 12, shade(base, 0.8))   # left
    rect(32, 20, 8, 12, shade(base, 0.65))  # back
    rect(20, 16, 8, 4, shade(base, 1.15))   # top
    rect(28, 16, 8, 4, shade(base, 0.6))    # bottom

    # arms
    for (ox, oy) in [(40, 16), (32, 48)]:
        rect(ox, oy, 16, 16, base)
        rect(ox + 4, oy + 4, 4, 12, base)          # front
        rect(ox, oy + 4, 4, 12, shade(base, 0.8))
        rect(ox + 8, oy + 4, 4, 12, shade(base, 0.8))
        rect(ox + 12, oy + 4, 4, 12, shade(base, 0.65))
        rect(ox + 4, oy + 12, 4, 4, skin)          # hand
        rect(ox + 4, oy, 4, 4, shade(base, 1.1))

    # legs
    for (ox, oy) in [(0, 16), (16, 48)]:
        rect(ox, oy, 16, 16, shade(base, 0.55))
        rect(ox + 4, oy + 4, 4, 12, shade(base, 0.55))
        rect(ox, oy + 4, 4, 12, shade(base, 0.45))
        rect(ox + 8, oy + 4, 4, 12, shade(base, 0.45))
        rect(ox + 12, oy + 4, 4, 12, shade(base, 0.4))
        rect(ox + 4, oy + 12, 4, 4, (28, 26, 26))  # boot
        rect(ox + 4, oy, 4, 4, shade(base, 0.5))

    write_png(path, W, H, px)
    return path


def make_stone_texture(path, size=64, base=(122, 122, 126), seed=7):
    rnd = random.Random(seed)
    px = bytearray(size * size * 4)
    for y in range(size):
        for x in range(size):
            n = rnd.randint(-14, 14)
            f = 1.0 + n / 100.0
            i = (y * size + x) * 4
            px[i:i + 4] = bytes((max(0, min(255, int(base[0] * f))),
                                 max(0, min(255, int(base[1] * f))),
                                 max(0, min(255, int(base[2] * f))), 255))
    write_png(path, size, size, px)
    return path

# ---------------- WAV ----------------

def write_wav(path, samples, rate=44100):
    """samples: list of (l, r) floats in -1..1"""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    data = bytearray()
    for l, r in samples:
        data += struct.pack("<hh", int(max(-1, min(1, l)) * 32000), int(max(-1, min(1, r)) * 32000))
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt ")
        f.write(struct.pack("<IHHIIHH", 16, 1, 2, rate, rate * 4, 4, 16))
        f.write(b"data" + struct.pack("<I", len(data)))
        f.write(bytes(data))
    return path


def make_score(path, seconds=40.0, rate=22050, reveal=15.0, climax=24.0,
               walk_end=8.33, groan=(17.9, 23.5)):
    n = int(seconds * rate)
    out = []
    rnd = random.Random(11)
    lp = 0.0
    lp2 = 0.0
    step_times = []
    st0 = 0.15
    while st0 < walk_end:
        step_times.append(st0)
        st0 += 0.417
    for i in range(n):
        t = i / rate
        # drone: two detuned low sines with slow swell
        swell = 0.55 + 0.45 * math.sin(2 * math.pi * t / 18.0 - 1.2)
        drone = 0.16 * math.sin(2 * math.pi * 55.0 * t) + 0.10 * math.sin(2 * math.pi * 82.41 * t + 0.7)
        drone += 0.05 * math.sin(2 * math.pi * 110.0 * t + 2.1)
        # wind: filtered noise
        w = rnd.uniform(-1, 1)
        lp += 0.06 * (w - lp)
        lp2 += 0.02 * (lp - lp2)
        wind = lp2 * 2.2 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 9.0))
        # riser into the reveal
        riser = 0.0
        if reveal - 3.5 < t < reveal:
            k = (t - (reveal - 3.5)) / 3.5
            riser = 0.20 * k * k * math.sin(2 * math.pi * (180 + 620 * k * k) * t)
        # boom at the reveal and at the climax
        boom = 0.0
        for bt, amp in ((reveal, 0.85), (climax, 0.6)):
            dt = t - bt
            if 0 <= dt < 3.0:
                boom += amp * math.exp(-dt * 1.6) * math.sin(2 * math.pi * (52 - 14 * dt) * dt)
        # shimmer after the reveal
        shim = 0.0
        if t > reveal:
            k = min(1.0, (t - reveal) / 2.0)
            shim = 0.035 * k * (math.sin(2 * math.pi * 660 * t) + 0.6 * math.sin(2 * math.pi * 990 * t + 1.1))
            shim *= 0.6 + 0.4 * math.sin(2 * math.pi * t / 3.5)
        # footsteps on stone: short low thud with a scuff of noise
        step = 0.0
        for st_t in step_times:
            dt = t - st_t
            if 0.0 <= dt < 0.20:
                e = math.exp(-dt * 26.0)
                step += e * (0.24 * math.sin(2 * math.pi * (86 - 30 * dt) * dt)
                             + 0.10 * rnd.uniform(-1, 1))
        # the colossus grinds as its head turns
        groan_s = 0.0
        g0, g1 = groan
        if g0 < t < g1:
            k = (t - g0) / (g1 - g0)
            genv = math.sin(math.pi * k) ** 0.7
            groan_s = genv * (0.10 * math.sin(2 * math.pi * (37 + 6 * k) * t)
                              + 0.05 * math.sin(2 * math.pi * (55.5 + 9 * k) * t + 1.3)
                              + 0.04 * lp * 3.0)
        # gentle fade in/out
        env = min(1.0, t / 1.5) * min(1.0, (seconds - t) / 2.0)
        l = env * (drone * swell + wind * 0.35 + riser + boom + shim + step + groan_s)
        r = env * (drone * swell * 0.96 + wind * 0.33 + riser * 0.92 + boom + shim * 1.05
                   + step * 0.94 + groan_s * 0.97)
        out.append((l, r))
    peak = max(0.001, max(max(abs(a), abs(b)) for a, b in out))
    g = 0.82 / peak
    return write_wav(path, [(a * g, b * g) for a, b in out], rate)

# ---------------- NBT structure ----------------

TAG_END, TAG_BYTE, TAG_SHORT, TAG_INT, TAG_LONG = 0, 1, 2, 3, 4
TAG_FLOAT, TAG_DOUBLE, TAG_BYTE_ARRAY, TAG_STRING = 5, 6, 7, 8
TAG_LIST, TAG_COMPOUND, TAG_INT_ARRAY = 9, 10, 11


def _s(v):
    b = v.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def tag(t, name, payload):
    if t == TAG_END:
        return b"\x00"          # TAG_End carries no name and no payload
    return struct.pack(">B", t) + _s(name) + payload


def int_payload(v):
    return struct.pack(">i", v)


def list_payload(elem_type, items):
    return struct.pack(">Bi", elem_type, len(items)) + b"".join(items)


def write_structure(path, size, palette, blocks, data_version=3953):
    """palette: list of dicts {Name, Properties?}; blocks: list of (x,y,z,state_index)"""
    body = b""
    body += tag(TAG_LIST, "size", list_payload(TAG_INT, [int_payload(v) for v in size]))
    pal = []
    for entry in palette:
        comp = tag(TAG_STRING, "Name", _s(entry["Name"]))
        props = entry.get("Properties") or {}
        if props:
            inner = b"".join(tag(TAG_STRING, k, _s(v)) for k, v in sorted(props.items()))
            comp += tag(TAG_COMPOUND, "Properties", inner) + tag(TAG_END, "", b"")
        comp += tag(TAG_END, "", b"")
        pal.append(comp)
    body += tag(TAG_LIST, "palette", list_payload(TAG_COMPOUND, pal))
    bl = []
    for (x, y, z, st) in blocks:
        comp = tag(TAG_LIST, "pos", list_payload(TAG_INT, [int_payload(x), int_payload(y), int_payload(z)]))
        comp += tag(TAG_INT, "state", int_payload(st)) + tag(TAG_END, "", b"")
        bl.append(comp)
    body += tag(TAG_LIST, "blocks", list_payload(TAG_COMPOUND, bl))
    body += tag(TAG_LIST, "entities", list_payload(TAG_END, []))
    body += tag(TAG_INT, "DataVersion", int_payload(data_version))
    if str(path).lower().endswith(".blocks"):
        return make_blocks(path, size[0], size[1], size[2], structure_to_blocks(palette, blocks))
    root = struct.pack(">B", TAG_COMPOUND) + _s("") + body + tag(TAG_END, "", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(gzip.compress(root, 6))
    return path


def write_structure_zup(path, sx, sy, sz, palette, blocks):
    """Write a structure whose blocks use (x, y, z-up); NBT wants (x, y-up, z)."""
    return write_structure(path, [sx, sz, sy], palette,
                           [(x, z, y, st) for (x, y, z, st) in blocks])


LEGACY = {
    "stone": (1, 0), "grass_block": (2, 0), "dirt": (3, 0), "cobblestone": (4, 0),
    "planks": (5, 0), "gravel": (13, 0), "mossy_cobblestone": (48, 0),
    "stone_bricks": (98, 0), "cracked_stone_bricks": (98, 2),
    "mossy_stone_bricks": (98, 1), "chiseled_stone_bricks": (98, 3),
    "andesite": (1, 5), "deepslate": (1, 0), "sea_lantern": (169, 0),
    "lantern": (169, 0), "iron_block": (42, 0), "obsidian": (49, 0),
}


def structure_to_blocks(palette, blocks):
    out = {}
    for (x, y, z, st) in blocks:
        name = palette[st]["Name"].split(":")[-1]
        out[(x, y, z)] = LEGACY.get(name, (1, 0))
    return out


def make_blocks(path, sx, sy, sz, blocks):
    """Mine-imator .blocks file (uncompressed): name, size_y, size_x, size_z, then
    one (id, data) byte pair per cell, x fastest, then depth (y), then height (z).

    blocks: {(x, y, z): (legacy_id, data)} with z up.
    """
    out = bytearray()
    name = b"miprod"
    out += struct.pack(">H", len(name)) + name
    out += struct.pack(">hhh", sy, sx, sz)
    for z in range(sz):
        for y in range(sy):
            for x in range(sx):
                bid, dat = blocks.get((x, y, z), (0, 0))
                out += struct.pack(">BB", bid & 0xFF, dat & 0xFF)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(bytes(out))
    return path


def short_payload(v):
    return struct.pack(">h", int(v))


def byte_array_payload(data):
    return struct.pack(">i", len(data)) + bytes(data)


def write_schematic(path, width, height, length, blocks, data=None):
    """MCEdit .schematic (legacy ids). blocks: {(x,y,z): id}, y is vertical."""
    n = width * height * length
    arr = bytearray(n)
    for (x, y, z), bid in blocks.items():
        if 0 <= x < width and 0 <= y < height and 0 <= z < length:
            arr[(y * length + z) * width + x] = bid & 0xFF
    dat = bytearray(n)
    if data:
        for (x, y, z), v in data.items():
            dat[(y * length + z) * width + x] = v & 0xFF
    sch = b""
    sch += tag(TAG_SHORT, "Width", short_payload(width))
    sch += tag(TAG_SHORT, "Height", short_payload(height))
    sch += tag(TAG_SHORT, "Length", short_payload(length))
    sch += tag(TAG_STRING, "Materials", _s("Alpha"))
    sch += tag(TAG_BYTE_ARRAY, "Blocks", byte_array_payload(arr))
    sch += tag(TAG_BYTE_ARRAY, "Data", byte_array_payload(dat))
    sch += tag(TAG_LIST, "Entities", list_payload(TAG_COMPOUND, []))
    sch += tag(TAG_LIST, "TileEntities", list_payload(TAG_COMPOUND, []))
    sch += tag(TAG_END, "", b"")
    root = tag(TAG_COMPOUND, "", tag(TAG_COMPOUND, "Schematic", sch) + tag(TAG_END, "", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(gzip.compress(root, 6))
    return path


def make_terrain(path, sx=48, sy=32, sz=48, seed=5, plateau=None):
    """A ridge with a plateau. Heightmap is a couple of smooth octaves."""
    rnd = random.Random(seed)
    waves = []
    for k in range(4):
        f = 0.06 * (1.9 ** k)
        ph = rnd.uniform(0, 6.28)
        amp = 9.0 / (1.7 ** k)
        waves.append((f, ph, amp))
    heights = {}
    for x in range(sx):
        for z in range(sz):
            h = 8.0
            for (f, ph, amp) in waves:
                h += amp * math.sin(f * x + ph) * math.cos(f * z * 0.8 + ph * 1.7)
            h = max(2.0, min(sy - 3, h))
            if plateau:
                px0, pz0, px1, pz1, ph2 = plateau
                if px0 <= x <= px1 and pz0 <= z <= pz1:
                    h = max(h, ph2)
            heights[(x, z)] = int(round(h))
    palette = [
        {"Name": "minecraft:stone"},
        {"Name": "minecraft:cobblestone"},
        {"Name": "minecraft:dirt"},
        {"Name": "minecraft:grass_block", "Properties": {"snowy": "false"}},
        {"Name": "minecraft:gravel"},
        {"Name": "minecraft:mossy_cobblestone"},
        {"Name": "minecraft:andesite"},
    ]
    blocks = []
    for (x, z), h in heights.items():
        for y in range(0, h + 1):
            depth = h - y
            if depth == 0:
                st = 3 if h > 4 else 4
            elif depth < 3:
                st = 2
            else:
                st = 0 if ((x * 7 + z * 13 + y) % 11) else 1
                if ((x + z + y) % 23) == 0:
                    st = 5
                if ((x * 3 + y * 5) % 29) == 0:
                    st = 6
            blocks.append((x, y, z, st))
    return write_structure_zup(path, sx, sy, sz, palette, blocks)

# ---------------- voxel statues ----------------

STONE_PALETTE = [
    {"Name": "minecraft:stone"},
    {"Name": "minecraft:andesite"},
    {"Name": "minecraft:deepslate"},
    {"Name": "minecraft:cobblestone"},
    {"Name": "minecraft:mossy_cobblestone"},
    {"Name": "minecraft:cracked_stone_bricks"},
    {"Name": "minecraft:stone_bricks"},
    {"Name": "minecraft:gravel"},
]


def _noise3(x, y, z, seed=0):
    v = math.sin(x * 12.9898 + y * 78.233 + z * 37.719 + seed * 3.1) * 43758.5453
    return v - math.floor(v)


def voxel_statue_head(path, w=22, h=26, d=20, seed=3):
    """A colossal carved head with a brow ridge, sockets, nose and jaw. +Z faces forward."""
    blocks = []
    cx, cz = w / 2.0, d / 2.0
    for x in range(w):
        for y in range(h):
            for z in range(d):
                nx = (x - cx) / cx
                ny = (y - h * 0.5) / (h * 0.5)
                nz = (z - cz) / cz
                taper = 1.0 - 0.28 * max(0.0, -ny) ** 1.4
                r = (abs(nx / taper) ** 3.2 + abs(ny) ** 3.4 + abs(nz / taper) ** 3.0)
                if r > 1.0:
                    continue
                if r < 0.62 and y < h - 3:
                    continue
                front = nz > 0.45
                if front and 0.10 < ny < 0.30 and abs(nx) < 0.85 and r < 0.93:
                    continue
                for sx in (-0.42, 0.42):
                    if front and ((nx - sx) / 0.26) ** 2 + ((ny - 0.02) / 0.17) ** 2 < 1.0:
                        if nz > 0.20:
                            continue
                if front and abs(nx) < 0.10 and -0.30 < ny < 0.10 and r < 0.86:
                    continue
                if front and abs(nx) < 0.45 and -0.52 < ny < -0.45 and r < 0.88:
                    continue
                if ny < -0.62 and abs(nx) > 0.55:
                    continue
                n = _noise3(x, y, z, seed)
                if n > 0.93:
                    st = 4
                elif n > 0.86:
                    st = 3
                elif n > 0.7:
                    st = 1
                elif n > 0.62:
                    st = 5
                else:
                    st = 2 if n < 0.2 else 0
                blocks.append((x, y, z, st))
    return write_structure(path, [w, h, d], STONE_PALETTE, blocks)


def voxel_shoulders(path, w=54, h=18, d=18, seed=9):
    """Two shoulders and a chest slab breaking out of the ground."""
    blocks = []
    for x in range(w):
        for y in range(h):
            for z in range(d):
                nx = (x - w / 2.0) / (w / 2.0)
                ny = y / float(h)
                nz = (z - d / 2.0) / (d / 2.0)
                chest = abs(nx) < 0.30 and nz ** 2 + (ny - 0.9) ** 2 < 0.85
                shoulder = 0.30 <= abs(nx) < 0.95 and (nx ** 2 * 1.05 + (ny - 0.62) ** 2 * 1.6 + nz ** 2 * 1.1) < 1.0
                if not (chest or shoulder):
                    continue
                if (nx ** 2 + (ny - 0.5) ** 2 + nz ** 2) < 0.30:
                    continue
                n = _noise3(x, y, z, seed)
                st = 4 if n > 0.9 else 3 if n > 0.82 else 1 if n > 0.66 else 0
                blocks.append((x, y, z, st))
    return write_structure(path, [w, h, d], STONE_PALETTE, blocks)


def make_film_terrain(path, sx=56, sy=56, sz=52, seed=5, depth=5, plateau=18,
                      hill_start=6, slope=3.2):
    """A flat plateau the characters stand on, with a cliff rising behind it (-Y).

    The plateau carries only a whisper of noise so nothing floats or sinks; a flat
    corridor is carved where the wanderer walks and where the colossus stands.
    """
    rnd = random.Random(seed)
    waves = [(0.09, rnd.uniform(0, 6.3), 0.35), (0.21, rnd.uniform(0, 6.3), 0.25)]
    palette = [
        {"Name": "minecraft:stone"},
        {"Name": "minecraft:cobblestone"},
        {"Name": "minecraft:dirt"},
        {"Name": "minecraft:grass_block", "Properties": {"snowy": "false"}},
        {"Name": "minecraft:gravel"},
        {"Name": "minecraft:mossy_cobblestone"},
        {"Name": "minecraft:andesite"},
        {"Name": "minecraft:deepslate"},
    ]
    blocks = []
    for x in range(sx):
        for y in range(sy):
            if y < hill_start:
                h = plateau + (hill_start - y) * slope
            else:
                h = plateau
                for (f, ph, amp) in waves:
                    h += amp * math.sin(f * x + ph) * math.cos(f * y * 0.85 + ph)
            h = int(max(3, min(sz - 2, round(h))))
            for z in range(max(0, h - depth), h + 1):
                d = h - z
                if d == 0:
                    st = 3 if (y >= hill_start and h < 26) else 0
                elif d == 1:
                    st = 2
                else:
                    n = _noise3(x, y, z, seed)
                    st = 0 if n > 0.35 else 1 if n > 0.2 else 6 if n > 0.1 else 7
                blocks.append((x, y, z, st))
    return write_structure_zup(path, sx, sy, sz, palette, blocks)


def make_film_terrain_tiles(folder, nx=4, ny=3, sx=56, sy=56, sz=52, seed=5, depth=5,
                             plateau=18, hill_start=6, slope=3.2):
    """Same terrain as make_film_terrain, cut into small NBT files that line up edge to edge."""
    import random as _random
    rnd = _random.Random(seed)
    waves = [(0.09, rnd.uniform(0, 6.3), 0.35), (0.21, rnd.uniform(0, 6.3), 0.25)]
    palette = [
        {"Name": "minecraft:stone"},
        {"Name": "minecraft:cobblestone"},
        {"Name": "minecraft:dirt"},
        {"Name": "minecraft:grass_block", "Properties": {"snowy": "false"}},
        {"Name": "minecraft:gravel"},
        {"Name": "minecraft:mossy_cobblestone"},
        {"Name": "minecraft:andesite"},
        {"Name": "minecraft:deepslate"},
    ]
    allblocks = []
    for x in range(sx):
        for y in range(sy):
            if y < hill_start:
                h = plateau + (hill_start - y) * slope
            else:
                h = plateau
                for (f, ph, amp) in waves:
                    h += amp * math.sin(f * x + ph) * math.cos(f * y * 0.85 + ph)
            h = int(max(3, min(sz - 2, round(h))))
            for z in range(max(0, h - depth), h + 1):
                d = h - z
                if d == 0:
                    st = 3 if (y >= hill_start and h < 26) else 0
                elif d == 1:
                    st = 2
                else:
                    n = _noise3(x, y, z, seed)
                    st = 0 if n > 0.35 else 1 if n > 0.2 else 6 if n > 0.1 else 7
                allblocks.append((x, y, z, st))
    tw = (sx + nx - 1) // nx
    th = (sy + ny - 1) // ny
    out = []
    for ty in range(ny):
        for tx in range(nx):
            x0, y0 = tx * tw, ty * th
            x1, y1 = min(sx, x0 + tw), min(sy, y0 + th)
            sub = [(x - x0, y - y0, z, st) for (x, y, z, st) in allblocks
                   if x0 <= x < x1 and y0 <= y < y1]
            if not sub:
                continue
            path = os.path.join(folder, "ridge_%d_%d.nbt" % (tx, ty))
            write_structure_zup(path, x1 - x0, y1 - y0, sz, palette, sub)
            out.append((path, (x0, y0)))
    return out


def make_ruins(path, seed=11):
    """Broken pillars and rubble that frame the foreground of the plateau."""
    rnd = random.Random(seed)
    palette = [
        {"Name": "minecraft:stone_bricks"},
        {"Name": "minecraft:cracked_stone_bricks"},
        {"Name": "minecraft:mossy_stone_bricks"},
        {"Name": "minecraft:chiseled_stone_bricks"},
        {"Name": "minecraft:cobblestone"},
        {"Name": "minecraft:mossy_cobblestone"},
    ]
    base = 19
    blocks = []

    def put(x, y, z, st):
        if 0 <= x < 56 and 0 <= y < 56 and 0 <= z < 52:
            blocks.append((x, y, z, st))

    pillars = [(7, 45, 7, 0), (30, 43, 4, 1), (15, 51, 9, 2), (34, 37, 3, 1), (4, 36, 5, 2)]
    for (px, py, height, style) in pillars:
        for z in range(base, base + height):
            for dx in (0, 1):
                for dy in (0, 1):
                    st = 3 if z == base + height - 1 else (style if rnd.random() > 0.25 else 1)
                    put(px + dx, py + dy, z, st)
        # a broken cap: one corner block knocked off
        put(px + (0 if rnd.random() > 0.5 else 1), py, base + height, 1)
    # rubble fields
    for _ in range(260):
        px = rnd.randint(2, 52)
        py = rnd.randint(33, 53)
        if 9 <= px <= 27 and 36 <= py <= 44:
            continue
        put(px, py, base, rnd.choice([4, 5, 0, 1]))
    for _ in range(70):
        px = rnd.randint(2, 52)
        py = rnd.randint(33, 53)
        if 9 <= px <= 27 and 36 <= py <= 44:
            continue
        put(px, py, base + 1, rnd.choice([4, 0, 1]))
    return write_structure_zup(path, 56, 56, 52, palette, blocks)


def make_swatch(path):
    """A small wall of known blocks, for checking textures and lighting."""
    palette = [
        {"Name": "minecraft:grass_block", "Properties": {"snowy": "false"}},
        {"Name": "minecraft:stone"},
        {"Name": "minecraft:cobblestone"},
        {"Name": "minecraft:stone_bricks"},
        {"Name": "minecraft:deepslate"},
        {"Name": "minecraft:sea_lantern"},
    ]
    blocks = []
    for i in range(len(palette)):
        for z in range(3):
            blocks.append((i, 0, z, i))
    return write_structure_zup(path, len(palette), 1, 3, palette, blocks)


def make_stone_skin(path, glow=(120, 226, 255)):
    """A 64x64 skin painted as carved stone, with two bright eyes on the face."""
    W = H = 64
    px = bytearray(W * H * 4)
    import random as _r
    rnd = _r.Random(7)

    def put(x, y, rgb, a=255):
        i = (y * W + x) * 4
        px[i:i + 4] = bytes((rgb[0], rgb[1], rgb[2], a))

    def rect(x, y, w, h, rgb, a=255):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if 0 <= xx < W and 0 <= yy < H:
                    put(xx, yy, rgb, a)

    def stone(base, jitter=14):
        return tuple(max(0, min(255, c + rnd.randint(-jitter, jitter))) for c in base)

    for (x, y, w, h) in [(32, 0, 32, 16), (16, 32, 24, 16), (40, 32, 16, 16),
                         (48, 48, 16, 16), (0, 32, 16, 16), (0, 48, 16, 16)]:
        rect(x, y, w, h, (0, 0, 0), 0)

    # whole skin: weathered stone with darker courses
    for y in range(64):
        for x in range(64):
            base = (128, 130, 126)
            if (y // 4) % 2 == 0:
                base = (118, 120, 117)
            put(x, y, stone(base, 12), 255)
    for y in range(0, 64, 8):
        rect(0, y, 64, 1, (92, 94, 92))
    for x in range(0, 64, 16):
        rect(x, 0, 1, 64, (96, 98, 96))

    # face: sunken sockets with glowing eyes, a heavy brow, a cracked jaw
    rect(8, 8, 8, 8, (140, 142, 136))
    rect(8, 8, 8, 2, (104, 106, 102))
    rect(9, 11, 3, 2, (34, 36, 40))
    rect(13, 11, 3, 2, (34, 36, 40))
    rect(9, 12, 3, 1, glow)
    rect(13, 12, 3, 1, glow)
    rect(11, 14, 2, 1, (86, 88, 84))
    rect(8, 15, 8, 1, (98, 100, 96))
    rect(12, 13, 1, 2, (70, 72, 70))
    # cracks
    for _ in range(26):
        cx, cy = rnd.randint(0, 63), rnd.randint(0, 63)
        rect(cx, cy, rnd.choice((1, 1, 2)), 1, (84, 86, 84))
    # legs darker, arms lighter
    rect(0, 16, 16, 16, (112, 114, 110))
    rect(40, 16, 16, 16, (140, 142, 137))

    import struct, zlib
    raw = b"".join(b"\x00" + bytes(px[y * W * 4:(y + 1) * W * 4]) for y in range(H))

    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return path
