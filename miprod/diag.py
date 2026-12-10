"""diag - why is everything white, and do block textures show at all?"""
import json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mi_lib as M
import assets
from film import look, vec, bk


def still(b, cid, name, cpos, tgt, fov=50.0):
    d, _ = look(cpos, tgt, fov)
    b.call("set_values", {"id": cid, "frame": 0, "values": d})
    b.call("set_frame", {"frame": 0})
    os.makedirs(M.p("stills"), exist_ok=True)
    t0 = time.time()
    b.call("export_image", {"path": M.p("stills", name + ".png"), "overwrite": True,
                            "high_quality": True}, timeout=600)
    M.log("still %s: %.1fs" % (name, time.time() - t0))


def main():
    M.log("=== diag start", time.strftime("%H:%M:%S"))
    b, proc = M.launch()
    shutil.rmtree(M.p("project"), ignore_errors=True)
    b.call("project_new", {"name": "Diag", "folder": M.p("project"), "discard": True})
    M.log("DEFAULT SETTINGS:", json.dumps(b.call("get_project_settings"))[:2500])

    b.call("set_project_settings", {"settings": {"tempo": 24, "video_width": 1280,
                                                 "video_height": 720, "render_samples": 4}})
    c = b.call("create_object", {"type": "camera", "name": "Cam"})
    cid = c["id"]
    b.call("set_view_camera", {"camera": cid})

    sw = b.call("import_scenery", {"path": assets.make_swatch(M.p("assets", "swatch.nbt")),
                                   "name": "Swatch"}, timeout=600)
    M.log("swatch:", json.dumps(sw)[:300])
    b.call("set_values", {"id": sw.get("id"), "frame": 0, "values": vec(0, 0, 0)})
    still(b, cid, "A_swatch_default", (2.5, 18.0, 7.0), (2.5, 0.0, 1.5), 55.0)

    bg = b.call("set_background", {
        "sky_time": 0.0, "sky_rotation": 40.0,
        "sunlight_strength": 0.9, "sunlight_angle": 145.0,
        "sunlight_color": "#FFD2A0", "ambient_color": "#5A6E8C", "night_color": "#20283C",
        "sky_color": "#9FB6D0", "sky_clouds_show": True, "sky_clouds_color": "#E8DCE0",
        "sky_clouds_speed": 0.4, "sky_clouds_height": 140.0,
        "fog_show": False, "fog_distance": 4000.0, "fog_size": 3000.0, "fog_height": 900.0,
        "fog_color": "#B9C6D4", "fog_color_custom": True, "ground_show": False,
        "wind": True, "wind_speed": 0.6, "wind_strength": 0.5, "wind_direction": 30.0})
    M.log("background:", json.dumps(bg)[:1200])
    still(b, cid, "B_swatch_filmbg", (2.5, 18.0, 7.0), (2.5, 0.0, 1.5), 55.0)

    tr = b.call("import_scenery", {"path": assets.make_film_terrain(M.p("assets", "terrain.nbt")),
                                   "name": "Plateau"}, timeout=1800)
    M.log("terrain:", json.dumps(tr)[:300])
    tid = tr.get("id")
    b.call("set_values", {"id": tid, "frame": 0, "values": vec(0, 0, 0)})
    M.log("terrain obj:", json.dumps(b.call("get_object", {"id": tid}))[:900])
    still(b, cid, "C_terrain_top", (28.0, 28.0, 95.0), (28.0, 28.0, 18.0), 55.0)
    still(b, cid, "D_terrain_low", (40.0, 70.0, 24.0), (20.0, 20.0, 22.0), 45.0)

    hd = b.call("import_scenery", {"path": assets.voxel_statue_head(M.p("assets", "head.nbt")),
                                   "name": "ColossusHead"}, timeout=900)
    M.log("head:", json.dumps(hd)[:300])
    b.call("set_values", {"id": hd.get("id"), "frame": 0, "values": vec(10.0, 6.0, 18.5)})
    still(b, cid, "E_head", (21.0, 62.0, 34.0), (21.0, 16.0, 31.0), 45.0)
    still(b, cid, "F_head_close", (21.0, 40.0, 32.0), (21.0, 16.0, 31.0), 45.0)

    M.log("FINAL SETTINGS:", json.dumps(b.call("get_project_settings"))[:2500])
    try:
        b.call("project_save")
    except Exception as e:
        M.log("save:", e)
    for root, dirs, files in os.walk(M.OUT):
        for f in sorted(files):
            fp = os.path.join(root, f)
            M.log("out:", os.path.relpath(fp, M.OUT), os.path.getsize(fp))
    M.log("=== diag done", time.strftime("%H:%M:%S"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
