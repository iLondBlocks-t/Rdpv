"""COLOSSUS AT DAWN - builds, animates and renders the cinematic over the bridge."""
import json, math, os, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mi_lib as M
import assets

FPS = 24
U = 16.0
MODE = (sys.argv[1] if len(sys.argv) > 1 else "still").lower()
END = 899

# ---------------------------------------------------------------- layout (blocks)
PLATEAU_Z = 18.0
HERO_Y = 46.0
HERO_X0 = 4.0
HERO_X1 = 14.0
WALK_END = 200
HEAD_CORNER = (10.0, 18.0, 20.0)      # scenery corner: x, y, z(up)
HEAD_SIZE = (22, 20, 26)              # nbt w, d, h -> x, y, z
SHOULDER_CORNER = (2.0, 12.0, 4.0)
EYE_Y = 38.6
EYE_Z = 33.5
EYE_X = (17.6, 24.4)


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
    b.call("project_new", {"name": "ColossusAtDawn", "folder": M.p("project"), "discard": True})
    b.call("set_project_settings", {"settings": {
        "tempo": FPS, "video_width": 1920, "video_height": 1080,
        "render_preset": "balanced", "render_shadows": True, "render_ssao": True,
        "render_glow": True, "render_aa": True, "render_indirect": True,
        "render_reflections": False, "render_samples": 24}})
    M.log("settings:", json.dumps(b.call("get_project_settings"))[:2200])

    M.log("== background")
    bg = b.call("set_background", {
        "sky_time": 0.0, "sky_rotation": 40.0,
        "sunlight_strength": 0.9, "sunlight_angle": 145.0,
        "sunlight_color": "#FFD2A0", "ambient_color": "#5A6E8C", "night_color": "#20283C",
        "sky_color": "#9FB6D0", "sky_clouds_show": True, "sky_clouds_color": "#E8DCE0",
        "sky_clouds_speed": 0.4, "sky_clouds_height": 140.0,
        "fog_show": True, "fog_distance": 1400.0, "fog_size": 900.0, "fog_height": 34.0,
        "fog_color": "#B9C6D4", "fog_color_custom": True, "ground_show": False,
        "grass_color": "#6E7F4A", "foliage_color": "#5C6E3C", "water_color": "#2E4A5C",
        "wind": True, "wind_speed": 0.6, "wind_strength": 0.5, "wind_direction": 30.0})
    M.log("background:", json.dumps(bg)[:1000])

    M.log("== terrain")
    nbt = assets.make_film_terrain(M.p("assets", "ridge.nbt"))
    ter = b.call("import_scenery", {"path": nbt, "name": "Ridge"}, timeout=900)
    tid = ter.get("id")
    M.log("terrain:", json.dumps(ter)[:400])
    M.log("terrain obj:", json.dumps(b.call("get_object", {"id": tid}))[:900])

    M.log("== colossus")
    head = b.call("import_scenery", {"path": assets.voxel_statue_head(M.p("assets", "head.nbt")),
                                     "name": "ColossusHead"}, timeout=900)
    hid = head.get("id")
    M.log("head:", json.dumps(head)[:300])
    sh = b.call("import_scenery", {"path": assets.voxel_shoulders(M.p("assets", "shoulders.nbt")),
                                   "name": "ColossusBody"}, timeout=900)
    sid = sh.get("id")
    M.log("shoulders:", json.dumps(sh)[:300])
    b.call("set_values", {"id": hid, "frame": 0, "values": vec(*HEAD_CORNER)})
    b.call("set_values", {"id": sid, "frame": 0, "values": vec(*SHOULDER_CORNER)})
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
        b.call("set_values", {"id": eid, "frame": 0, "values": dict(vec(x, EYE_Y, EYE_Z), alpha=0.0)})
        eyes.append(eid)
    M.log("eyes:", eyes)

    M.log("== camera")
    c = b.call("create_object", {"type": "camera", "name": "Cam"})
    cid = c.get("id")
    M.log("cam:", cid)
    return dict(terrain=tid, head=hid, shoulders=sid, hero=heid, parts=parts,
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

    def shot(start, end, keys):
        shots.append((start, end, keys))

    shot(0, 107, [(0, (34.0, 60.0, 21.0), (10.0, 44.0, 19.0), 44.0),
                  (107, (30.0, 57.0, 20.4), (12.0, 44.0, 19.0), 42.0)])
    shot(108, 191, [(108, (hero_x(108) + 3.0, HERO_Y - 7.0, PLATEAU_Z + 1.6), (hero_x(108), HERO_Y, PLATEAU_Z + 1.2), 38.0),
                    (191, (hero_x(191) + 3.0, HERO_Y - 7.0, PLATEAU_Z + 1.6), (hero_x(191), HERO_Y, PLATEAU_Z + 1.2), 38.0)])
    shot(192, 287, [(192, (HERO_X1 + 1.0, HERO_Y - 8.0, PLATEAU_Z + 1.5), (HERO_X1, HERO_Y, PLATEAU_Z + 1.3), 40.0),
                    (287, (HERO_X1 - 6.0, HERO_Y - 6.0, PLATEAU_Z + 2.4), (HERO_X1, HERO_Y, PLATEAU_Z + 2.2), 42.0)])
    shot(288, 383, [(288, (HERO_X1 - 2.0, HERO_Y - 4.0, PLATEAU_Z + 2.0), (21.0, 28.0, 40.0), 40.0),
                    (383, (HERO_X1 + 4.0, HERO_Y + 6.0, PLATEAU_Z + 9.0), (21.0, 28.0, 36.0), 34.0)])
    shot(384, 431, [(384, (18.0, 33.0, 33.0), (21.0, 36.0, 33.0), 32.0),
                    (431, (19.0, 34.0, 33.4), (21.0, 36.0, 33.2), 28.0)])
    shot(432, 539, [(432, (16.0, 30.0, 22.0), (21.0, 36.0, 32.0), 46.0),
                    (539, (17.0, 31.0, 23.0), (21.0, 36.0, 31.0), 44.0)])
    shot(540, 659, [(540, (HERO_X1 + 1.6, HERO_Y - 1.2, PLATEAU_Z + 1.0), (HERO_X1 + 0.2, HERO_Y, PLATEAU_Z + 2.2), 40.0),
                    (659, (HERO_X1 + 1.2, HERO_Y - 2.6, PLATEAU_Z + 1.6), (HERO_X1, HERO_Y, PLATEAU_Z + 3.0), 38.0)])
    shot(660, 779, [(660, (22.0, 56.0, 26.0), (16.0, 40.0, 26.0), 50.0),
                    (779, (26.0, 62.0, 30.0), (16.0, 40.0, 28.0), 52.0)])
    shot(780, END, [(780, (26.0, 62.0, 30.0), (16.0, 40.0, 28.0), 52.0),
                    (END, (28.0, 64.0, 31.0), (16.0, 40.0, 28.0), 52.0)])

    for (start, end, keys) in shots:
        frames = aim(keys)
        for i, (f, d) in enumerate(frames):
            if i == 0 and start > 0:
                pass
            vals = dict(d)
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
                                                                   rot_z=90.0, sca_x=220, sca_y=220, sca_z=220)})
        b.call("set_values", {"id": tid, "frame": 700, "values": {"alpha": 0.0}})
        b.call("set_values", {"id": tid, "frame": 800, "values": {"alpha": 1.0}})
        M.log("title:", tid)
    except Exception as e:
        M.log("title failed:", e)


def render_stills(b, ids):
    frames = [20, 150, 260, 350, 400, 480, 600, 760, 880]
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
    if MODE in ("still", "animatic"):
        render_stills(b, ids)
    if MODE == "movie":
        t0 = time.time()
        b.call("export_movie", {"path": M.p("FINAL_CINEMATIC.mp4"), "overwrite": True,
                                "start_frame": 0, "end_frame": END, "frame_rate": FPS,
                                "high_quality": True, "include_audio": True}, timeout=3600)
        M.log("export_movie %.1fs for %d frames (%.2f s/frame)" % (time.time() - t0, END + 1, (time.time() - t0) / (END + 1)))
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
