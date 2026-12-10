"""diag3 - do block objects show textures, and where is a scenery object's origin?"""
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
    M.log("=== diag3 start", time.strftime("%H:%M:%S"))
    b, proc = M.launch()
    shutil.rmtree(M.p("project"), ignore_errors=True)
    b.call("project_new", {"name": "Diag3", "folder": M.p("project"), "discard": True})
    b.call("set_project_settings", {"settings": {"tempo": 24, "video_width": 1280,
                                                 "video_height": 720, "render_samples": 4}})
    c = b.call("create_object", {"type": "camera", "name": "Cam"})
    cid = c["id"]
    b.call("set_view_camera", {"camera": cid})

    for name, blk, x in (("RedWool", "red_wool", 0.0), ("Grass", "grass_block", 8.0),
                         ("Stone", "stone", 16.0)):
        o = b.call("create_object", {"type": "block", "name": name})
        oid = o.get("id")
        try:
            b.call("set_object_settings", {"id": oid, "settings": {"block": blk}})
        except Exception as e:
            M.log("block setting %s failed: %s" % (blk, e))
        b.call("set_values", {"id": oid, "frame": 0, "values": dict(vec(x, 0.0, 1.0),
                                                                    sca_x=6.0, sca_y=6.0, sca_z=1.0)})
        M.log("block obj %s:" % blk, json.dumps(b.call("get_object", {"id": oid}))[:500])
    still(b, cid, "P_blocks", (8.0, -22.0, 8.0), (8.0, 0.0, 1.0), 55.0)

    hd = b.call("import_scenery", {"path": assets.voxel_statue_head(M.p("assets", "head.nbt")),
                                   "name": "Head"}, timeout=900)
    hid = hd.get("id")
    b.call("set_values", {"id": hid, "frame": 0, "values": vec(24.0, 0.0, 0.0)})
    M.log("head:", json.dumps(hd)[:300])
    still(b, cid, "Q_head", (24.0, -40.0, 16.0), (24.0, 0.0, 12.0), 50.0)

    tr = b.call("import_scenery", {"path": assets.make_film_terrain(M.p("assets", "terrain.nbt")),
                                   "name": "Plateau"}, timeout=1800)
    tid = tr.get("id")
    M.log("terrain:", json.dumps(tr)[:300])
    for tag, pos in (("R1_origin0", (0.0, 0.0, 0.0)), ("R2_center", (0.0, 0.0, -26.0))):
        b.call("set_values", {"id": tid, "frame": 0, "values": vec(*pos)})
        still(b, cid, tag, (28.0, 28.0, 40.0), (28.0, 28.0, 0.0), 55.0)
        still(b, cid, tag + "_side", (28.0, 84.0, 24.0), (28.0, 28.0, 18.0), 55.0)

    for root, dirs, files in os.walk(M.OUT):
        for f in sorted(files):
            fp = os.path.join(root, f)
            M.log("out:", os.path.relpath(fp, M.OUT), os.path.getsize(fp))
    M.log("=== diag3 done", time.strftime("%H:%M:%S"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
