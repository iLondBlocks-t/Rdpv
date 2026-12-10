"""Deep API probe: object semantics, value names, import paths, render speed."""
import json, os, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mi_lib as M
import assets

def dump(tag, obj, n=1200):
    M.log("---", tag, json.dumps(obj)[:n])

def main():
    M.log("== probe2", time.strftime("%H:%M:%S"))
    b, proc = M.launch()
    b.call("project_new", {"name": "probe", "folder": M.p("proj"), "discard": True})
    dump("settings", b.call("get_project_settings"), 3000)
    dump("background", b.call("set_background", {}), 2500)

    for kind in ("character", "block", "item", "particles"):
        try:
            dump("names:" + kind, b.call("list_names", {"kind": kind}), 900)
        except Exception as e:
            M.log("list_names", kind, "failed", e)

    ids = {}
    for t in ("char", "camera", "pointlight", "spotlight", "cube", "block", "text", "particles", "folder", "audio"):
        try:
            args = {"type": t, "name": "T_" + t}
            if t == "block":
                args["name"] = "T_block"
            o = b.call("create_object", args)
            oid = o.get("id")
            ids[t] = oid
            M.log("create", t, "->", oid)
            if t == "block":
                try:
                    b.call("set_object_settings", {"id": oid, "settings": {"block": "stone"}})
                except Exception as e:
                    M.log("set block failed", e)
            dump("obj:" + t, b.call("get_object", {"id": oid}), 2000)
        except Exception as e:
            M.log("create", t, "failed:", e)

    try:
        sc = b.call("get_scene")
        dump("scene", sc, 3000)
    except Exception as e:
        M.log("scene failed", e)

    # character limbs
    try:
        char = ids.get("char")
        sc = b.call("get_scene")
        objs = sc.get("objects", [])
        parts = [o for o in objs if o.get("part_of") == char]
        M.log("body parts:", json.dumps(parts)[:1500])
        if parts:
            dump("part0", b.call("get_object", {"id": parts[0]["id"]}), 1200)
    except Exception as e:
        M.log("parts failed", e)

    # assets
    skin = assets.make_skin(M.p("assets", "hero.png"))
    try:
        dump("set_skin", b.call("set_skin", {"id": ids.get("char"), "path": skin}), 400)
    except Exception as e:
        M.log("set_skin failed", e)
    tex = assets.make_stone_texture(M.p("assets", "stone.png"))
    try:
        dump("import_image", b.call("import_image", {"path": tex}), 400)
    except Exception as e:
        M.log("import_image failed", e)
    t0 = time.time()
    nbt = assets.make_terrain(M.p("assets", "terrain.nbt"), 32, 24, 32, plateau=(10, 10, 22, 22, 18))
    try:
        dump("import_scenery", b.call("import_scenery", {"path": nbt, "name": "Ridge"}, timeout=600), 600)
        M.log("scenery import %.1fs" % (time.time() - t0))
    except Exception as e:
        M.log("import_scenery failed", e)
    wav = assets.make_score(M.p("assets", "score.wav"), seconds=8.0, reveal=4.0, climax=6.0)
    try:
        dump("import_sound", b.call("import_sound", {"path": wav}), 400)
    except Exception as e:
        M.log("import_sound failed", e)

    # render speed at 1080p
    try:
        b.call("set_project_settings", {"settings": {"tempo": 24, "video_width": 1920, "video_height": 1080,
                                                    "render_preset": "balanced"}})
        cam = ids.get("camera")
        b.call("set_values", {"id": cam, "frame": 0, "values": {"pos_x": 0, "pos_y": -200, "pos_z": 60,
                                                               "rot_x": 10, "rot_z": 0, "cam_fov": 50}})
        b.call("set_values", {"id": cam, "frame": 48, "values": {"pos_x": 0, "pos_y": -120, "pos_z": 60}})
        b.call("set_view_camera", {"camera": cam})
        t1 = time.time()
        b.call("export_image", {"path": M.p("probe_frame.png"), "overwrite": True, "high_quality": True}, timeout=900)
        M.log("export_image 1080p: %.1fs" % (time.time() - t1))
        t2 = time.time()
        b.call("export_movie", {"path": M.p("probe_movie.mp4"), "overwrite": True, "start_frame": 0,
                                "end_frame": 23, "frame_rate": 24, "high_quality": True, "include_audio": False}, timeout=1800)
        dt = time.time() - t2
        M.log("export_movie 24f 1080p: %.1fs (%.2f s/frame)" % (dt, dt / 24.0))
    except Exception as e:
        M.log("render probe failed:", e)
    try:
        b.call("screenshot", {"path": M.p("probe_view.png"), "overwrite": True})
    except Exception as e:
        M.log("screenshot failed", e)
    try:
        b.call("project_save")
    except Exception as e:
        M.log("save failed", e)
    for f in sorted(os.listdir(M.OUT)):
        pth = os.path.join(M.OUT, f)
        if os.path.isfile(pth):
            M.log("out:", f, os.path.getsize(pth))
    M.log("== probe2 done")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        M.log("PROBE FAILED")
        M.log(traceback.format_exc())
        sys.exit(1)
