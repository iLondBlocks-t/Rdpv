"""COLOSSUS AT DAWN - builds, animates and renders the cinematic over the bridge."""
import json, math, os, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mi_lib as M
import assets

FPS = 24
U = 16.0
MODE_ARG = (sys.argv[1] if len(sys.argv) > 1 else "still").lower()
_parts = MODE_ARG.split(":")
MODE = _parts[0]
RANGE = (int(_parts[1]), int(_parts[2])) if len(_parts) == 3 else None
END = 899

# ---------------------------------------------------------------- layout (blocks)
PLATEAU_Z = 19.0
HERO_Y = 40.0
HERO_X0 = 12.0
HERO_X1 = 21.0
WALK_END = 200
HEAD_CORNER = (10.0, 6.0, 18.5)       # scenery corner: x, y, z(up)
HEAD_SIZE = (22, 20, 26)              # nbt w, d, h -> x, y, z
EYE_Y = 25.4
EYE_Z = 33.4
EYE_X = (16.4, 23.4)


GRADE = {"cam_vignette": True, "cam_vignette_radius": 0.85, "cam_vignette_softness": 0.55,
         "cam_vignette_strength": 0.34, "cam_grain": True, "cam_grain_strength": 0.05,
         "cam_grain_size": 1.0, "cam_contrast": 1.06, "cam_saturation": 1.06,
         "cam_brightness": 1.0, "cam_bloom": True, "cam_bloom_intensity": 0.12,
         "cam_bloom_threshold": 0.72, "cam_bloom_radius": 4.0, "cam_bloom_ratio": 0.5,
         "cam_bloom_blend": "#FFFFFF"}
DOF_ON = {"cam_dof": True, "cam_dof_range": 26.0, "cam_dof_blur_size": 3.0, "cam_dof_bias": 0.2}
DOF_OFF = {"cam_dof": False}


def bk(v):
    return v * U


def vec(x, y, z):
    return {"pos_x": bk(x), "pos_y": bk(y), "pos_z": bk(z)}


def look(cpos, tgt, fov=50.0, yaw_ref=None):
    dx = tgt[0] - cpos[0]
    dy = tgt[1] - cpos[1]
    dz = tgt[2] - cpos[2]
    yaw = math.degrees(math.atan2(dx, dy))
    if yaw_ref is not None:
        while yaw - yaw_ref > 180:
            yaw -= 360
        while yaw - yaw_ref < -180:
            yaw += 360
    horiz = math.hypot(dx, dy)
    pitch = math.degrees(math.atan2(-dz, horiz))
    d = dict(vec(*cpos), rot_x=round(pitch, 3), rot_z=round(yaw, 3), cam_fov=fov)
    return d, yaw


def aim(keys):
    """keys: [(frame, cam_pos, target, fov)] -> list of camera keyframes with continuous yaw."""
    out = []
    yaw_ref = None
    for (f, cp, tg, fov) in keys:
        d, yaw = look(cp, tg, fov, yaw_ref)
        yaw_ref = yaw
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


# ------------------------------------------------------------------ build
def build_world(b):
    M.log("== project")
    import shutil
    shutil.rmtree(M.p("project"), ignore_errors=True)
    b.call("project_new", {"name": "ColossusAtDawn", "folder": M.p("project"), "discard": True})
    b.call("set_project_settings", {"settings": {
        "tempo": FPS,
        "video_width": 1920 if MODE == "movie" else 1280,
        "video_height": 1080 if MODE == "movie" else 720,
        "render_preset": "balanced", "render_shadows": True, "render_ssao": True,
        "render_glow": True, "render_aa": True, "render_indirect": True,
        "render_reflections": False,
        "render_samples": int(os.environ.get("MIPROD_SAMPLES", "8"))}})
    M.log("settings:", json.dumps(b.call("get_project_settings"))[:2200])

    M.log("== background")
    bg = b.call("set_background", {
        "sky_time": 0.0, "sky_rotation": 40.0,
        "sunlight_strength": 0.9, "sunlight_angle": 145.0,
        "sunlight_color": "#FFD2A0", "ambient_color": "#5A6E8C", "night_color": "#20283C",
        "sky_color": "#9FB6D0", "sky_clouds_show": False, "sky_clouds_color": "#E8DCE0",
        "sky_clouds_speed": 0.4, "sky_clouds_height": 140.0,
        "fog_show": False, "fog_distance": 4000.0, "fog_size": 3000.0, "fog_height": 900.0,
        "fog_color": "#B9C6D4", "fog_color_custom": True, "ground_show": False,
        "grass_color": "#6E7F4A", "foliage_color": "#5C6E3C", "water_color": "#2E4A5C",
        "wind": True, "wind_speed": 0.6, "wind_strength": 0.5, "wind_direction": 30.0})
    M.log("background:", json.dumps(bg)[:1000])

    M.log("== terrain")
    ter_ids = []
    try:
        t0 = time.time()
        tpath = assets.make_film_terrain(M.p("assets", "terrain.nbt"))
        M.log("terrain file:", tpath, os.path.getsize(tpath), "bytes")
        tr = b.call("import_scenery", {"path": tpath, "name": "Plateau"}, timeout=1800)
        tid = tr.get("id")
        b.call("set_values", {"id": tid, "frame": 0, "values": vec(0, 0, 0)})
        ter_ids.append(tid)
        M.log("terrain ok in %.1fs:" % (time.time() - t0), json.dumps(tr)[:400])
    except Exception as e:
        M.log("TERRAIN IMPORT FAILED:", str(e)[:400])
    M.log("terrain ids:", ter_ids)
    try:
        rui = b.call("import_scenery", {"path": assets.make_ruins(M.p("assets", "ruins.nbt")),
                                        "name": "Ruins"}, timeout=900)
        M.log("ruins:", json.dumps(rui)[:300])
    except Exception as e:
        M.log("ruins failed:", e)
    M.log("== colossus")
    try:
        head = b.call("import_scenery", {"path": assets.voxel_statue_head(M.p("assets", "head.nbt")),
                                         "name": "ColossusHead"}, timeout=900)
    except Exception as e:
        M.log("HEAD IMPORT FAILED:", e)
        raise
    hid = head.get("id")
    M.log("head:", json.dumps(head)[:300])
    sid = None
    b.call("set_values", {"id": hid, "frame": 0, "values": vec(*HEAD_CORNER)})
    M.log("head obj:", json.dumps(b.call("get_object", {"id": hid}))[:800])

    M.log("== hero")
    skin = assets.make_skin(M.p("assets", "hero.png"))
    hero = b.call("create_object", {"type": "char", "name": "Wanderer", "model": "human", "skin": skin})
    heid = hero.get("id")
    M.log("hero:", json.dumps(hero)[:300])
    sc = b.call("get_scene")
    objs = sc.get("objects", [])
    parts = {}
    for o in objs:
        if o.get("part_of") == heid:
            parts[o.get("part") or o.get("name")] = o["id"]
    M.log("body parts:", json.dumps(parts))
    M.log("hero obj:", json.dumps(b.call("get_object", {"id": heid}))[:1800])

    M.log("== eyes")
    eyes = []
    for name, x in (("EyeL", EYE_X[0]), ("EyeR", EYE_X[1])):
        e = b.call("create_object", {"type": "block", "name": name})
        eid = e.get("id")
        try:
            b.call("set_object_settings", {"id": eid, "settings": {"block": "sea_lantern", "glow": True, "shadows": False}})
        except Exception as ex:
            M.log("eye settings:", ex)
        b.call("set_values", {"id": eid, "frame": 0, "values": dict(vec(x, EYE_Y, EYE_Z), alpha=0.0,
                                                                  sca_x=2.2, sca_y=1.1, sca_z=1.65)})
        eyes.append(eid)
    M.log("eyes:", eyes)

    M.log("== camera")
    c = b.call("create_object", {"type": "camera", "name": "Cam"})
    cid = c.get("id")
    M.log("cam:", cid)
    return dict(terrain=ter_ids, head=hid, shoulders=sid, hero=heid, parts=parts,
                eyes=eyes, camera=cid)


# ------------------------------------------------------------------ animation
def hero_x(frame):
    if frame >= WALK_END:
        return HERO_X1
    k = frame / float(WALK_END)
    return HERO_X0 + (HERO_X1 - HERO_X0) * k


def animate(b, ids):
    K = M.Keys(b)
    cam_id = ids["camera"]
    hero = ids["hero"]
    parts = ids["parts"]
    head = ids["head"]

    legL = body_part(parts, "left_leg", "leg_left", "leftleg")
    legR = body_part(parts, "right_leg", "leg_right", "rightleg")
    armL = body_part(parts, "left_arm", "arm_left", "leftarm")
    armR = body_part(parts, "right_arm", "arm_right", "rightarm")
    headP = body_part(parts, "head")
    bodyP = body_part(parts, "body", "torso")
    M.log("limbs:", dict(legL=legL, legR=legR, armL=armL, armR=armR, head=headP, body=bodyP))

    # ---- hero: walk, then stop, then raise the lantern arm
    STRIDE = 20          # frames per stride
    AMP = 26.0
    for f in range(0, WALK_END + 1, 4):
        p = 2 * math.pi * f / STRIDE
        x = hero_x(f)
        bob = 1.6 * abs(math.sin(p))
        lean = 3.0
        K.add(hero, f, {"pos_x": bk(x), "pos_y": bk(HERO_Y), "pos_z": bk(PLATEAU_Z + bob / U),
                        "rot_x": lean, "rot_z": 90.0, "rot_y": 0.0})
        if legL:
            K.add(legL, f, {"rot_x": -AMP * math.sin(p), "bend_angle_x": max(0.0, 26 * math.sin(p + math.pi / 2))})
        if legR:
            K.add(legR, f, {"rot_x": -AMP * math.sin(p + math.pi), "bend_angle_x": max(0.0, 26 * math.sin(p + 3 * math.pi / 2))})
        if armL:
            K.add(armL, f, {"rot_x": 16 * math.sin(p)})
        if armR:
            K.add(armR, f, {"rot_x": 16 * math.sin(p + math.pi)})
        if bodyP:
            K.add(bodyP, f, {"rot_y": 4 * math.sin(p)})

    # settle after the stop
    K.add(hero, WALK_END + 8, {"pos_x": bk(HERO_X1), "pos_y": bk(HERO_Y), "pos_z": bk(PLATEAU_Z - 0.06),
                               "rot_x": 0.0, "rot_z": 90.0})
    K.add(hero, WALK_END + 24, {"pos_z": bk(PLATEAU_Z), "rot_x": 1.5})
    if legL:
        K.add(legL, WALK_END + 10, {"rot_x": 0.0, "bend_angle_x": 0.0})
    if legR:
        K.add(legR, WALK_END + 10, {"rot_x": 0.0, "bend_angle_x": 0.0})
    if armL:
        K.add(armL, WALK_END + 10, {"rot_x": 0.0})
    if armR:
        K.add(armR, WALK_END + 10, {"rot_x": 0.0})

    # head turns up toward the colossus as the fog thins
    if headP:
        K.add(headP, 240, {"rot_x": 0.0})
        K.add(headP, 300, {"rot_x": -16.0})
        K.add(headP, 560, {"rot_x": -20.0})
    # the wanderer raises the lantern
    if armR:
        K.add(armR, 540, {"rot_x": 0.0, "rot_z": 0.0})
        K.add(armR, 556, {"rot_x": 6.0, "rot_z": 0.0})       # anticipation
        K.add(armR, 584, {"rot_x": -96.0, "rot_z": -8.0})
        K.add(armR, 600, {"rot_x": -88.0, "rot_z": -8.0})    # settle
        K.add(armR, 640, {"rot_x": -92.0, "rot_z": -8.0})
    if bodyP:
        K.add(bodyP, 540, {"rot_x": 0.0})
        K.add(bodyP, 584, {"rot_x": -4.0})
    if headP:
        K.add(headP, 600, {"rot_x": -24.0})

    # ---- colossus: eyes ignite, then the head tilts down
    for i, eid in enumerate(ids["eyes"]):
        K.add(eid, 384, {"alpha": 0.0})
        K.add(eid, 396, {"alpha": 0.35})
        K.add(eid, 402, {"alpha": 0.15})
        K.add(eid, 416, {"alpha": 1.0})
        K.add(eid, END, {"alpha": 1.0})
    # pivot the head at its neck (bottom centre) so the tilt reads
    try:
        b.call("set_object_settings", {"id": head, "settings": {
            "pivot": [HEAD_SIZE[0] * U / 2.0, HEAD_SIZE[1] * U / 2.0, 0.0]}})
        K.add(head, 0, {"pos_x": bk(HEAD_CORNER[0] + HEAD_SIZE[0] / 2.0),
                        "pos_y": bk(HEAD_CORNER[1] + HEAD_SIZE[1] / 2.0),
                        "pos_z": bk(HEAD_CORNER[2])})
    except Exception as e:
        M.log("head pivot failed:", e)
    K.add(head, 430, {"rot_x": 0.0})
    K.add(head, 470, {"rot_x": -3.0})
    K.add(head, 520, {"rot_x": 11.0})
    K.add(head, 560, {"rot_x": 9.0})
    K.add(head, END, {"rot_x": 9.0})

    # ---- camera: nine shots, hard cuts between them
    shots = []

    def shot(start, end, keys, extra=None):
        shots.append((start, end, keys, extra or {}))

    shot(0, 107, [(0, (34.0, 54.0, 21.5), (16.0, 34.0, 20.0), 44.0),
                  (107, (30.0, 51.0, 20.6), (18.0, 35.0, 19.5), 42.0)])
    shot(108, 191, [(108, (hero_x(108) + 2.6, 33.0, PLATEAU_Z + 1.7), (hero_x(108), HERO_Y, PLATEAU_Z + 1.2), 38.0),
                    (191, (hero_x(191) + 2.6, 33.0, PLATEAU_Z + 1.7), (hero_x(191), HERO_Y, PLATEAU_Z + 1.2), 38.0)],
         dict(DOF_ON, cam_dof_depth=7.4))
    shot(192, 287, [(192, (HERO_X1 - 1.0, 32.0, PLATEAU_Z + 1.6), (HERO_X1, HERO_Y, PLATEAU_Z + 1.3), 40.0),
                    (287, (HERO_X1 + 5.5, 34.0, PLATEAU_Z + 2.6), (HERO_X1, HERO_Y, PLATEAU_Z + 2.4), 42.0)])
    shot(288, 383, [(288, (HERO_X1 - 1.0, 35.0, PLATEAU_Z + 2.2), (21.0, 16.0, 30.0), 40.0),
                    (383, (HERO_X1 + 2.0, 33.0, PLATEAU_Z + 7.5), (21.0, 18.0, 33.0), 34.0)])
    shot(384, 431, [(384, (18.5, 31.0, 31.0), (21.0, 24.0, 33.4), 32.0),
                    (431, (19.5, 30.0, 32.0), (21.0, 24.0, 33.4), 28.0)],
         dict(DOF_ON, cam_dof_depth=8.0))
    shot(432, 539, [(432, (17.0, 34.0, 19.5), (21.0, 24.0, 32.0), 48.0),
                    (539, (18.0, 34.5, 20.0), (21.0, 24.0, 31.0), 46.0)])
    shot(540, 659, [(540, (HERO_X1 + 1.7, 38.6, PLATEAU_Z + 1.1), (HERO_X1 + 0.1, HERO_Y, PLATEAU_Z + 2.4), 40.0),
                    (659, (HERO_X1 + 1.3, 37.6, PLATEAU_Z + 1.7), (HERO_X1, HERO_Y, PLATEAU_Z + 3.2), 38.0)],
         dict(DOF_ON, cam_dof_depth=2.0))
    shot(660, 779, [(660, (22.0, 46.0, 25.0), (18.0, 26.0, 26.0), 50.0),
                    (779, (25.0, 52.0, 28.0), (18.0, 26.0, 28.0), 52.0)])
    shot(780, END, [(780, (25.0, 52.0, 28.0), (18.0, 26.0, 28.0), 52.0),
                    (END, (27.0, 54.0, 29.0), (18.0, 26.0, 28.0), 52.0)])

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
    return shots


def add_audio_and_title(b, ids):
    try:
        wav = assets.make_score(M.p("assets", "score.wav"), seconds=(END + 1) / float(FPS),
                                reveal=16.0, climax=22.0)
        snd = b.call("import_sound", {"path": wav})
        M.log("import_sound:", json.dumps(snd)[:300])
        snd_id = snd.get("id") or snd.get("sound", {}).get("id")
        au = b.call("create_object", {"type": "audio", "name": "Score"})
        aid = au.get("id")
        b.call("set_values", {"id": aid, "frame": 0, "values": {"sound_obj": snd_id, "sound_volume": 100.0}})
        M.log("audio object:", aid)
    except Exception as e:
        M.log("audio failed:", e)
    try:
        t = b.call("create_object", {"type": "text", "name": "Title"})
        tid = t.get("id")
        b.call("set_object_settings", {"id": tid, "settings": {"text": "COLOSSUS AT DAWN"}})
        b.call("set_values", {"id": tid, "frame": 0, "values": dict(vec(16.0, 20.0, 34.0), alpha=0.0,
                                                                   rot_z=90.0, sca_x=2.4, sca_y=2.4, sca_z=2.4)})
        b.call("set_values", {"id": tid, "frame": 700, "values": {"alpha": 0.0}})
        b.call("set_values", {"id": tid, "frame": 800, "values": {"alpha": 1.0}})
        M.log("title:", tid)
    except Exception as e:
        M.log("title failed:", e)


CHECK_FRAMES = [0, 120, 300, 400, 600, 880]


def render_stills(b, ids):
    os.makedirs(M.p("stills"), exist_ok=True)
    frames = CHECK_FRAMES if MODE == "check" else [20, 150, 260, 350, 400, 480, 600, 760, 880]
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
    M.log("=== film start mode=%s %s" % (MODE, time.strftime("%H:%M:%S")))
    b, proc = M.launch()
    ids = build_world(b)
    M.log("ids:", json.dumps(ids))
    animate(b, ids)
    add_audio_and_title(b, ids)
    M.log("=== scene built", time.strftime("%H:%M:%S"))
    try:
        b.call("project_save")
        M.log("saved")
    except Exception as e:
        M.log("save:", e)
    if MODE in ("still", "animatic", "check"):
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
    M.log("=== film done", time.strftime("%H:%M:%S"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        M.log("FILM FAILED")
        M.log(traceback.format_exc())
        sys.exit(1)
