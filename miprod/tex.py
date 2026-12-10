"""Texture proof pass: does a real skin bind to a char, and does a block object
carry a real atlas texture? Renders 3 stills at movie settings."""
import json, math, os, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mi_lib as M
import assets

U = 16.0
MODE = (sys.argv[1] if len(sys.argv) > 1 else "still").lower()


def bk(v):
    return v * U


def vec(x, y, z):
    return {"pos_x": bk(x), "pos_y": bk(y), "pos_z": bk(z)}


def look(cpos, tgt, fov):
    dx, dy, dz = tgt[0] - cpos[0], tgt[1] - cpos[1], tgt[2] - cpos[2]
    yaw = math.degrees(math.atan2(dx, dy))
    pitch = math.degrees(math.atan2(-dz, math.hypot(dx, dy)))
    return dict(vec(*cpos), rot_x=round(pitch, 3), rot_z=round(yaw, 3), cam_fov=fov)


# ---------------------------------------------------------------- skins

def hero_skin(path):
    """Detailed wanderer: hood, face, folded cloak, belt, boots. Own art."""
    W = H = 64
    px = bytearray(W * H * 4)

    def put(x, y, rgb, a=255):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 4
            px[i:i + 4] = bytes((rgb[0], rgb[1], rgb[2], a))

    def rect(x, y, w, h, rgb, a=255):
        for j in range(h):
            for i in range(w):
                put(x + i, y + j, rgb, a)

    # overlay regions of a 64x64 skin stay transparent
    for (x, y, w, h) in [(32, 0, 32, 16), (16, 32, 24, 16), (40, 32, 16, 16),
                         (48, 48, 16, 16), (0, 32, 16, 16), (0, 48, 16, 16)]:
        rect(x, y, w, h, (0, 0, 0), 0)

    def shade(rgb, f):
        return tuple(max(0, min(255, int(c * f))) for c in rgb)

    HOOD = (34, 40, 56)
    HOOD_L = (52, 60, 80)
    CLOAK = (30, 42, 58)
    CLOAK_L = (44, 60, 80)
    CLOAK_D = (20, 28, 40)
    GOLD = (201, 162, 39)
    LEATHER = (58, 44, 30)
    SKIN = (192, 138, 94)
    SKIN_D = (150, 104, 70)
    TROUSER = (42, 47, 58)
    BOOT = (74, 54, 38)

    # head: hood all round, face on the front
    for (x, y, w, h) in ((8, 0, 8, 8), (16, 0, 8, 8), (24, 8, 8, 8), (0, 8, 8, 8), (16, 8, 8, 8)):
        rect(x, y, w, h, HOOD)
    for i in range(8):                      # hood rim highlight
        put(8 + i, 8, HOOD_L)
        put(16 + i, 0, HOOD_L)
    # face
    rect(8, 8, 8, 8, SKIN)
    rect(8, 8, 8, 2, HOOD)                  # brow of the hood
    rect(8, 14, 8, 2, SKIN_D)               # jaw shadow
    put(9, 11, (26, 20, 16)); put(10, 11, (26, 20, 16))
    put(13, 11, (26, 20, 16)); put(14, 11, (26, 20, 16))
    put(11, 12, SKIN_D); put(12, 12, SKIN_D)
    rect(10, 13, 4, 1, (120, 76, 60))

    # body: folded cloak
    for y in range(20, 32):
        for x in range(20, 28):
            f = 1.0 if ((x - 20) % 3) else 0.72
            base = CLOAK_L if f == 1.0 else CLOAK_D
            put(x, y, base)
    rect(20, 16, 8, 4, HOOD_L)              # shoulders
    rect(23, 20, 2, 2, GOLD)                # clasp
    rect(20, 27, 8, 2, LEATHER)             # belt
    rect(23, 27, 2, 2, GOLD)                # buckle
    for y in range(29, 32):                 # cloak skirt flare
        for x in range(20, 28):
            put(x, y, CLOAK_D if (x % 2) else CLOAK)
    rect(16, 20, 4, 12, CLOAK)              # right side
    rect(28, 20, 4, 12, CLOAK_L)            # left side
    rect(32, 20, 8, 12, CLOAK_D)            # back
    for y in range(20, 32):                 # back folds
        put(33, y, CLOAK); put(36, y, CLOAK); put(38, y, CLOAK)

    def limb(x, y, sleeve, trouser=False):
        rect(x, y, 4, 12, sleeve)
        for j in range(12):
            if j % 4 == 3:
                rect(x, y + j, 4, 1, shade(sleeve, 0.78))
        if trouser:
            rect(x, y + 9, 4, 3, BOOT)
        else:
            rect(x, y + 9, 4, 2, LEATHER)   # cuff
            rect(x, y + 11, 4, 1, SKIN)     # hand

    limb(44, 20, CLOAK_L)                   # right arm
    limb(36, 52, CLOAK_L)                   # left arm
    limb(4, 20, TROUSER, True)              # right leg
    limb(20, 52, TROUSER, True)             # left leg
    assets.write_png(path, W, H, px)
    return path


def colossus_skin(path):
    """Weathered stone giant: cracks, moss, glowing eyes. Own art."""
    import random
    rnd = random.Random(11)
    W = H = 64
    px = bytearray(W * H * 4)

    def rect(x, y, w, h, rgb, a=255):
        for j in range(h):
            for i in range(w):
                if 0 <= x + i < W and 0 <= y + j < H:
                    k = ((y + j) * W + (x + i)) * 4
                    px[k:k + 4] = bytes((rgb[0], rgb[1], rgb[2], a))

    for (x, y, w, h) in [(32, 0, 32, 16), (16, 32, 24, 16), (40, 32, 16, 16),
                         (48, 48, 16, 16), (0, 32, 16, 16), (0, 48, 16, 16)]:
        rect(x, y, w, h, (0, 0, 0), 0)

    def grain(x, y, w, h, base, spread=18):
        for j in range(h):
            for i in range(w):
                d = rnd.randint(-spread, spread)
                rect(x + i, y + j, 1, 1, (max(0, min(255, base[0] + d)),
                                          max(0, min(255, base[1] + d)),
                                          max(0, min(255, base[2] + d))))

    STONE = (118, 120, 126)
    for box in ((8, 8, 8, 8), (8, 0, 8, 8), (16, 0, 8, 8), (24, 8, 8, 8),
                (0, 8, 8, 8), (16, 8, 8, 8), (20, 20, 8, 12), (20, 16, 8, 4),
                (16, 20, 4, 12), (28, 20, 4, 12), (32, 20, 8, 12),
                (44, 20, 4, 12), (36, 52, 4, 12), (4, 20, 4, 12), (20, 52, 4, 12)):
        grain(box[0], box[1], box[2], box[3], STONE, 22)

    # cracks
    for _ in range(26):
        x, y = rnd.randint(0, 63), rnd.randint(0, 63)
        for k in range(rnd.randint(2, 5)):
            rect(x + k, y + (k % 2), 1, 1, (62, 62, 68))
    # moss in the lower half
    for _ in range(40):
        x, y = rnd.randint(8, 40), rnd.randint(24, 63)
        rect(x, y, rnd.randint(1, 3), rnd.randint(1, 2), (74, 100, 58))
    # face: brow ridge, glowing eyes, mouth
    rect(8, 9, 8, 1, (70, 70, 76))
    rect(9, 11, 2, 2, (150, 235, 255))
    rect(13, 11, 2, 2, (150, 235, 255))
    rect(10, 14, 4, 1, (54, 54, 60))
    rect(9, 13, 6, 1, (96, 98, 104))
    assets.write_png(path, W, H, px)
    return path


# ---------------------------------------------------------------- scene

def main():
    M.log("=== tex start %s" % time.strftime("%H:%M:%S"))
    b, proc = M.launch()
    try:
        try:
            b.call("project_new", {"name": "TextureTest", "folder": M.p("project"), "discard": True})
        except Exception as e:
            M.log("project_new:", e)
        b.call("set_project_settings", {"settings": {
            "tempo": 24, "video_width": 1920, "video_height": 1080,
            "render_preset": "balanced", "render_shadows": True, "render_ssao": True,
            "render_glow": True, "render_aa": True, "render_indirect": True,
            "render_reflections": False, "render_samples": 8}})
        b.call("set_background", {
            "sky_time": -30.0, "sky_rotation": 200.0,
            "sunlight_strength": 1.45, "sunlight_angle": 0.30,
            "sunlight_color": "#FFE2BC", "ambient_color": "#5A6A8A", "night_color": "#2A3348",
            "sky_color": "#9CC0E0", "sky_clouds_show": True, "sky_clouds_color": "#F4EBDE",
            "sky_clouds_speed": 0.3, "sky_clouds_height": 2000.0, "sky_clouds_size": 1600.0,
            "fog_show": False, "fog_distance": 12000.0, "fog_size": 2000.0, "fog_height": 2000.0,
            "ground_show": True, "grass_color": "#7A8C4A", "foliage_color": "#5E7638",
            "wind": True, "wind_speed": 0.3, "wind_strength": 0.4, "wind_direction": 30.0})
        M.log("background set")
        try:
            M.log("blocks:", json.dumps(b.call("list_names", {"kind": "blocks"}))[:500])
        except Exception as e:
            M.log("list_names:", e)

        hs = hero_skin(M.p("assets", "hero2.png"))
        cs = colossus_skin(M.p("assets", "stone2.png"))

        hero = b.call("create_object", {"type": "char", "name": "Wanderer", "model": "human", "skin": hs})
        hid = hero.get("id")
        M.log("hero:", json.dumps(hero)[:400])
        b.call("set_values", {"id": hid, "frame": 0, "values": dict(vec(12.0, 40.0, 0.0))})
        try:
            M.log("hero object:", json.dumps(b.call("get_object", {"id": hid}))[:600])
        except Exception as e:
            M.log("get_object hero:", e)

        col = b.call("create_object", {"type": "char", "name": "Colossus", "model": "human", "skin": cs})
        cid = col.get("id")
        b.call("set_values", {"id": cid, "frame": 0, "values": dict(vec(34.0, 30.0, 0.0),
                                                                     sca_x=12.0, sca_y=12.0, sca_z=12.0)})
        M.log("colossus:", cid)

        wall = []
        for i, blk in enumerate(("stone", "stone_bricks", "cobblestone",
                                 "oak_planks", "iron_block")):
            e = b.call("create_object", {"type": "block", "name": "W%d" % i})
            eid = e.get("id")
            try:
                b.call("set_object_settings", {"id": eid, "settings": {"block": blk}})
            except Exception as ex:
                M.log("block %s setting failed: %s" % (blk, ex))
            b.call("set_values", {"id": eid, "frame": 0, "values": dict(vec(19.0 + i * 1.2, 40.0, 0.5))})
            wall.append(eid)
        try:
            M.log("block object:", json.dumps(b.call("get_object", {"id": wall[0]}))[:600])
        except Exception as e:
            M.log("get_object block:", e)

        cam = b.call("create_object", {"type": "camera", "name": "Cam"})
        camid = cam.get("id")
        GRADE = {"cam_vignette": True, "cam_vignette_radius": 0.88, "cam_vignette_softness": 0.5,
                 "cam_vignette_strength": 0.26, "cam_grain": True, "cam_grain_strength": 0.03,
                 "cam_grain_size": 1.0, "cam_contrast": 1.14, "cam_saturation": 1.08,
                 "cam_brightness": 1.08, "cam_bloom": False}

        os.makedirs(M.p("stills"), exist_ok=True)
        shots = [
            ("hero_closeup", (13.7, 41.7, 1.35), (12.0, 41.55, 1.5), 40.0),
            ("hero_front2", (13.7, 38.3, 1.35), (12.0, 40.45, 1.5), 40.0),
            ("block_wall", (21.4, 38.6, 2.6), (21.4, 40.0, 1.0), 45.0),
            ("colossus_mid", (20.0, 43.0, 2.4), (34.0, 30.0, 10.5), 46.0),
        ]
        for (name, cp, tg, fov) in shots:
            vals = dict(look(cp, tg, fov)); vals.update(GRADE)
            b.call("set_values", {"id": camid, "frame": 0, "values": vals})
            b.call("set_view_camera", {"camera": camid})
            b.call("set_frame", {"frame": 0})
            t0 = time.time()
            b.call("export_image", {"path": M.p("stills", name + ".png"), "overwrite": True,
                                    "high_quality": True}, timeout=900)
            M.log("still %s: %.1fs" % (name, time.time() - t0))
        try:
            b.call("screenshot", {"path": M.p("view.png"), "overwrite": True})
        except Exception:
            pass
        for root, dirs, files in os.walk(M.OUT):
            for f in sorted(files):
                M.log("out:", os.path.relpath(os.path.join(root, f), M.OUT))
        M.log("=== tex done %s" % time.strftime("%H:%M:%S"))
        return 0
    finally:
        try:
            proc.terminate()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        M.log("FATAL:\n" + traceback.format_exc())
        sys.exit(1)
