"""COLOSSUS AT DAWN - built-geometry cut. Chars, block objects and the ground plane only."""
import json, math, os, shutil, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mi_lib as M
import assets
import tex as T

FPS = 24
U = 16.0
MODE_ARG = (sys.argv[1] if len(sys.argv) > 1 else "check").lower()
_p = MODE_ARG.replace("-", "_").split("_")
MODE = _p[0]
RANGE = (int(_p[1]), int(_p[2])) if len(_p) == 3 else None
END = 899

HERO_Y = 40.0
HERO_X0 = 12.0
HERO_X1 = 21.0
WALK_END = 200
COLOSSUS = (34.0, 30.0, 0.0)
COL_SCALE = 12.0
EYE_A = (32.5, 34.4, 18.6)
EYE_B = (35.5, 34.4, 18.6)

GRADE = {"cam_vignette": True, "cam_vignette_radius": 0.88, "cam_vignette_softness": 0.5,
         "cam_vignette_strength": 0.32, "cam_grain": True, "cam_grain_strength": 0.03,
         "cam_grain_size": 1.0, "cam_contrast": 1.18, "cam_saturation": 1.04,
         "cam_brightness": 1.05, "cam_bloom": True, "cam_bloom_intensity": 0.08,
         "cam_bloom_threshold": 0.78, "cam_bloom_radius": 4.0, "cam_bloom_ratio": 0.5,
         "cam_bloom_blend": "#FFFFFF"}
DOF_ON = {"cam_dof": True, "cam_dof_range": 26.0, "cam_dof_blur_size": 3.0, "cam_dof_bias": 0.2}


def bk(v):
    return v * U


def vec(x, y, z):
    return {"pos_x": bk(x), "pos_y": bk(y), "pos_z": bk(z)}


def look(cpos, tgt, fov=50.0, yaw_ref=None):
    dx, dy, dz = tgt[0] - cpos[0], tgt[1] - cpos[1], tgt[2] - cpos[2]
    yaw = math.degrees(math.atan2(dx, dy))
    if yaw_ref is not None:
        while yaw - yaw_ref > 180:
            yaw -= 360
        while yaw - yaw_ref < -180:
            yaw += 360
    horiz = math.hypot(dx, dy)
    pitch = math.degrees(math.atan2(-dz, horiz))
    return dict(vec(*cpos), rot_x=round(pitch, 3), rot_z=round(yaw, 3), cam_fov=fov), yaw


def aim(keys):
    out, ref = [], None
    for (f, cp, tg, fov) in keys:
        d, yaw = look(cp, tg, fov, ref)
        ref = yaw
        out.append((f, d))
    return out


def body_part(parts, *names):
    for n in names:
        for k, v in parts.items():
            if k and n == k.lower():
                return v
    for n in names:
        for k, v in parts.items():
            if k and n in k.lower():
                return v
    return None



ROCKS = [(13.0, 36.0, "mossy_cobblestone", 2.4), (17.5, 43.0, "stone", 1.2),
         (24.0, 36.5, "stone", 1.8), (27.0, 41.5, "cobblestone", 1.3),
         (30.0, 28.0, "mossy_cobblestone", 2.0), (22.0, 26.0, "stone", 1.5),
         (10.0, 33.0, "cobblestone", 1.6), (26.0, 46.0, "stone", 1.1),
         (15.0, 40.0, "stone", 0.9), (33.0, 44.0, "mossy_cobblestone", 1.4),
         (20.0, 44.5, "cobblestone", 0.8), (37.0, 34.0, "stone", 2.2)]


def hero_x(frame):
    if frame >= WALK_END:
        return HERO_X1
    return HERO_X0 + (HERO_X1 - HERO_X0) * (frame / float(WALK_END))


def build_world(b):
    M.log("== project")
    shutil.rmtree(M.p("project"), ignore_errors=True)
    b.call("project_new", {"name": "ColossusAtDawn", "folder": M.p("project"), "discard": True})
    b.call("set_project_settings", {"settings": {
        "tempo": FPS,
        "video_width": 1920 if MODE in ("movie", "final") else 1280,
        "video_height": 1080 if MODE in ("movie", "final") else 720,
        "render_preset": "balanced", "render_shadows": True, "render_ssao": True,
        "render_glow": True, "render_aa": True, "render_indirect": True,
        "render_reflections": False,
        "render_samples": int(os.environ.get("MIPROD_SAMPLES", "4"))}})

    M.log("== background")
    bg = b.call("set_background", {
        "sky_time": -30.0, "sky_rotation": 200.0,
        "sunlight_strength": 1.45, "sunlight_angle": 0.30,
        "sunlight_color": "#FFE2BC", "ambient_color": "#5A6A8A", "night_color": "#2A3348",
        "sky_color": "#9CC0E0", "sky_clouds_show": True, "sky_clouds_color": "#F4EBDE",
        "sky_clouds_speed": 0.3, "sky_clouds_height": 2000.0, "sky_clouds_size": 1600.0,
        "fog_show": False, "fog_distance": 12000.0, "fog_size": 2000.0, "fog_height": 2000.0,
        "fog_color": "#C9BBAE", "fog_color_custom": True, "fog_sky": False,
        "ground_show": True, "grass_color": "#6B7A40", "foliage_color": "#556632",
        "water_color": "#2E4A5C", "wind": True, "wind_speed": 0.3, "wind_strength": 0.4,
        "wind_direction": 30.0})
    M.log("background:", json.dumps(bg)[:400])

    M.log("== colossus")
    skin = T.colossus_skin(M.p("assets", "stone2.png"))
    col = b.call("create_object", {"type": "char", "name": "Colossus", "model": "human", "skin": skin})
    cid = col.get("id")
    b.call("set_values", {"id": cid, "frame": 0, "values": dict(vec(*COLOSSUS),
                                                                 sca_x=COL_SCALE, sca_y=COL_SCALE, sca_z=COL_SCALE,
                                                                 rot_z=0.0)})
    M.log("colossus:", json.dumps(col)[:300])
    parts = {}
    for o in b.call("get_scene").get("objects", []):
        if o.get("part_of") == cid:
            parts[o.get("part") or o.get("name")] = o["id"]
    M.log("colossus parts:", json.dumps(parts))

    M.log("== eyes")
    eyes = []
    for name, pos in (("EyeL", EYE_A), ("EyeR", EYE_B)):
        e = b.call("create_object", {"type": "block", "name": name})
        eid = e.get("id")
        try:
            b.call("set_object_settings", {"id": eid, "settings": {"block": "sea_lantern", "glow": True, "shadows": False}})
        except Exception as ex:
            M.log("eye settings:", ex)
        b.call("set_values", {"id": eid, "frame": 0, "values": dict(vec(*pos), alpha=0.0,
                                                                  sca_x=1.5, sca_y=1.0, sca_z=0.9)})
        eyes.append(eid)
    M.log("eyes:", eyes)

    M.log("== hero")
    hero_skin = T.hero_skin(M.p("assets", "hero2.png"))
    hero = b.call("create_object", {"type": "char", "name": "Wanderer", "model": "human", "skin": hero_skin})
    heid = hero.get("id")
    hparts = {}
    for o in b.call("get_scene").get("objects", []):
        if o.get("part_of") == heid:
            hparts[o.get("part") or o.get("name")] = o["id"]
    M.log("hero parts:", json.dumps(hparts))

    M.log("== rocks")
    for i, (x, y, blk, sc) in enumerate(ROCKS):
        try:
            r = b.call("create_object", {"type": "block", "name": "Rock%d" % i})
            rid = r.get("id")
            b.call("set_object_settings", {"id": rid, "settings": {"block": blk}})
            b.call("set_values", {"id": rid, "frame": 0, "values": dict(vec(x, y, sc * 0.35),
                                                                        sca_x=sc, sca_y=sc, sca_z=sc,
                                                                        rot_z=(i * 37) % 360)})
        except Exception as ex:
            M.log("rock %d failed: %s" % (i, ex))

    M.log("== camera")
    cam = b.call("create_object", {"type": "camera", "name": "Cam"})
    camid = cam.get("id")
    return dict(colossus=cid, cparts=parts, eyes=eyes, hero=heid, hparts=hparts, camera=camid)


def animate(b, ids):
    K = M.Keys(b)
    hero, cam_id = ids["hero"], ids["camera"]
    hp, cp = ids["hparts"], ids["cparts"]
    legL = body_part(hp, "left_leg", "leg_left", "leftleg")
    legR = body_part(hp, "right_leg", "leg_right", "rightleg")
    armL = body_part(hp, "left_arm", "arm_left", "leftarm")
    armR = body_part(hp, "right_arm", "arm_right", "rightarm")
    headP = body_part(hp, "head")
    bodyP = body_part(hp, "body", "torso")

    STRIDE, AMP = 20, 26.0
    for f in range(0, WALK_END + 1, 4):
        p = 2 * math.pi * f / STRIDE
        bob = 1.6 * abs(math.sin(p))
        K.add(hero, f, {"pos_x": bk(hero_x(f)), "pos_y": bk(HERO_Y), "pos_z": bk(bob / U),
                        "rot_x": 3.0, "rot_z": 90.0})
        if legL:
            K.add(legL, f, {"rot_x": -AMP * math.sin(p)})
        if legR:
            K.add(legR, f, {"rot_x": -AMP * math.sin(p + math.pi)})
        if armL:
            K.add(armL, f, {"rot_x": 16 * math.sin(p)})
        if armR:
            K.add(armR, f, {"rot_x": 16 * math.sin(p + math.pi)})
        if bodyP:
            K.add(bodyP, f, {"rot_y": 4 * math.sin(p)})
    K.add(hero, WALK_END + 8, {"pos_x": bk(HERO_X1), "pos_y": bk(HERO_Y), "pos_z": bk(-0.02), "rot_x": 0.0})
    K.add(hero, WALK_END + 24, {"pos_z": bk(0.0), "rot_x": 1.5})
    for o in (legL, legR, armL, armR):
        if o:
            K.add(o, WALK_END + 10, {"rot_x": 0.0})
    if headP:
        K.add(headP, 240, {"rot_x": 0.0})
        K.add(headP, 300, {"rot_x": -18.0})
        K.add(headP, 560, {"rot_x": -22.0})
        K.add(headP, 620, {"rot_x": -26.0})
    if armR:
        K.add(armR, 540, {"rot_x": 0.0, "rot_z": 0.0})
        K.add(armR, 556, {"rot_x": 6.0})
        K.add(armR, 584, {"rot_x": -96.0, "rot_z": -8.0})
        K.add(armR, 600, {"rot_x": -88.0, "rot_z": -8.0})
        K.add(armR, 640, {"rot_x": -92.0, "rot_z": -8.0})

    # the colossus: a slow turn of the head, and it settles its weight
    ch = body_part(cp, "head")
    M.log("colossus head part:", ch)
    if ch:
        K.add(ch, 0, {"rot_x": -4.0, "rot_y": 0.0})
        K.add(ch, 300, {"rot_x": -2.0, "rot_y": -3.0})
        K.add(ch, 480, {"rot_x": 7.0, "rot_y": -6.0})
        K.add(ch, 560, {"rot_x": 12.0, "rot_y": -8.0})
        K.add(ch, END, {"rot_x": 13.0, "rot_y": -8.0})
    ca = body_part(cp, "left_arm")
    if ca:
        K.add(ca, 0, {"rot_x": 2.0})
        K.add(ca, 460, {"rot_x": -6.0})
        K.add(ca, END, {"rot_x": -4.0})

    for eid in ids["eyes"]:
        K.add(eid, 384, {"alpha": 0.0})
        K.add(eid, 396, {"alpha": 0.4})
        K.add(eid, 402, {"alpha": 0.15})
        K.add(eid, 416, {"alpha": 1.0})
        K.add(eid, END, {"alpha": 1.0})

    def hero_cam(f, fov=40.0):
        return (hero_x(f) + 2.2, 38.6, 2.4), (hero_x(f), HERO_Y, 1.2), fov

    # the colossus stands at (34, 30) and is ~21 blocks tall at scale 12;
    # cameras sit on the +Y side, which is the side its face and eyes are on
    shots = [
        (0, 119, [(0, (34.0, 58.0, 2.6), (34.0, 30.0, 11.0), 44.0),
                  (119, (34.0, 55.0, 2.6), (34.0, 30.0, 11.0), 43.0)], {}),
        (120, 239, [(120, hero_cam(120)[0], hero_cam(120)[1], 40.0),
                    (239, hero_cam(239)[0], hero_cam(239)[1], 38.0)], dict(cam_dof=False)),
        (240, 359, [(240, (34.0, 46.0, 2.2), (34.0, 30.0, 14.0), 48.0),
                    (359, (34.0, 43.0, 2.2), (34.0, 30.0, 14.5), 50.0)], {}),
        (360, 479, [(360, (34.0, 44.0, 2.2), (34.0, 30.0, 15.0), 50.0),
                    (479, (34.0, 42.5, 2.2), (34.0, 30.0, 15.2), 52.0)], {}),
        (480, 599, [(480, hero_cam(480)[0], hero_cam(480)[1], 38.0),
                    (599, hero_cam(599)[0], hero_cam(599)[1], 40.0)], dict(cam_dof=False)),
        (600, 719, [(600, (34.0, 50.0, 2.4), (34.0, 30.0, 12.5), 46.0),
                    (719, (34.0, 47.0, 2.4), (34.0, 30.0, 13.0), 48.0)], {}),
        (720, 809, [(720, hero_cam(720)[0], hero_cam(720)[1], 42.0),
                    (809, hero_cam(809)[0], hero_cam(809)[1], 40.0)], dict(cam_dof=False)),
        (810, END, [(810, (34.0, 62.0, 3.0), (34.0, 30.0, 11.0), 42.0),
                    (END, (34.0, 59.0, 3.0), (34.0, 30.0, 11.0), 44.0)], {}),
    ]
    for (start, end, keys, extra) in shots:
        frames = aim(keys)
        for i, (f, d) in enumerate(frames):
            vals = dict(d)
            vals.update(GRADE)
            vals.update(extra)
            if i == len(frames) - 1 and end < END:
                vals["transition"] = "instant"
            K.add(cam_id, f, vals)
    K.flush()
    M.log("keyframes written:", K.count)
    b.call("set_view_camera", {"camera": cam_id})
    b.call("set_loop", {"start": 0, "end": END, "repeat": "off"})


def add_audio_and_title(b, ids):
    try:
        wav = assets.make_score(M.p("assets", "score.wav"), seconds=(END + 1) / float(FPS),
                                reveal=16.0, climax=22.0)
        snd = b.call("import_sound", {"path": wav})
        snd_id = snd.get("id") or (snd.get("sound") or {}).get("id")
        au = b.call("create_object", {"type": "audio", "name": "Score"})
        aid = au.get("id")
        b.call("set_values", {"id": aid, "frame": 0, "values": {"sound_obj": snd_id, "sound_volume": 100.0}})
        M.log("audio:", aid, snd_id)
    except Exception as e:
        M.log("audio failed:", e)
    try:
        t = b.call("create_object", {"type": "text", "name": "Title"})
        tid = t.get("id")
        b.call("set_object_settings", {"id": tid, "settings": {"text": "COLOSSUS AT DAWN"}})
        b.call("set_values", {"id": tid, "frame": 0, "values": dict(vec(30.0, 33.0, 24.0), alpha=0.0,
                                                                    rot_z=90.0, sca_x=1.6, sca_y=1.6, sca_z=1.6)})
        b.call("set_values", {"id": tid, "frame": 780, "values": {"alpha": 0.0}})
        b.call("set_values", {"id": tid, "frame": 830, "values": {"alpha": 1.0}})
        M.log("title:", tid)
    except Exception as e:
        M.log("title failed:", e)


CHECK_FRAMES = [0, 120, 300, 400, 600, 880]


def render_stills(b, ids):
    os.makedirs(M.p("stills"), exist_ok=True)
    frames = CHECK_FRAMES if MODE in ("check", "final") else [20, 150, 260, 350, 400, 480, 600, 760, 880]
    for f in frames:
        try:
            b.call("set_frame", {"frame": f})
            t0 = time.time()
            b.call("export_image", {"path": M.p("stills", "f%04d.png" % f), "overwrite": True,
                                    "high_quality": True}, timeout=900)
            M.log("still %d: %.1fs" % (f, time.time() - t0))
        except Exception as e:
            M.log("still %d failed: %s" % (f, e))


def main():
    M.log("=== film2 start mode=%s %s" % (MODE, time.strftime("%H:%M:%S")))
    b, proc = M.launch()
    ids = build_world(b)
    animate(b, ids)
    add_audio_and_title(b, ids)
    M.log("=== scene built", time.strftime("%H:%M:%S"))
    try:
        b.call("project_save")
        M.log("saved")
    except Exception as e:
        M.log("save:", e)
    if MODE in ("check", "still", "final"):
        render_stills(b, ids)
    if MODE == "movie":
        a, z = RANGE if RANGE else (0, END)
        os.makedirs(M.p("video"), exist_ok=True)
        name = "seg_%04d_%04d.mp4" % (a, z) if RANGE else "FINAL_CINEMATIC.mp4"
        t0 = time.time()
        b.call("export_movie", {"path": M.p("video", name), "overwrite": True,
                                "start_frame": a, "end_frame": z, "frame_rate": FPS,
                                "high_quality": True, "include_audio": False}, timeout=7200)
        M.log("export_movie %.1fs for %d frames (%.2f s/frame)" % (time.time() - t0, z - a + 1, (time.time() - t0) / (z - a + 1)))
    try:
        b.call("screenshot", {"path": M.p("view.png"), "overwrite": True})
    except Exception:
        pass
    for root, dirs, files in os.walk(M.OUT):
        for f in sorted(files):
            fp = os.path.join(root, f)
            M.log("out:", os.path.relpath(fp, M.OUT), os.path.getsize(fp))
    M.log("=== film2 done", time.strftime("%H:%M:%S"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        M.log("FATAL:\n" + traceback.format_exc())
        sys.exit(1)
