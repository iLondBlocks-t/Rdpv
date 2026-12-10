"""probe3 - find out which scenery file formats this build can actually import."""
import json, os, shutil, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mi_lib as M
import assets


def tiny_nbt(path):
    pal = [{"Name": "minecraft:stone"}]
    blocks = [(x, y, 0, 0) for x in range(3) for y in range(3)]
    return assets.write_structure(path, [3, 3, 3], pal, blocks)


def tiny_schem(path):
    return assets.write_schematic(path, 3, 3, 3, {1: 1})


def main():
    M.log("=== probe3 start", time.strftime("%H:%M:%S"))
    b, proc = M.launch(wait=1500)
    M.log("status:", json.dumps(b.call("get_status"))[:400])
    try:
        b.call("project_new", {"name": "Probe", "folder": M.p("project"), "discard": True})
        M.log("project_new ok")
    except Exception as e:
        M.log("project_new failed:", e)
        shutil.rmtree(M.p("project"), ignore_errors=True)
        b.call("project_new", {"name": "Probe", "folder": M.p("project"), "discard": True})
    try:
        M.log("names particles:", json.dumps(b.call("list_names", {"kind": "particles"}))[:800])
    except Exception as e:
        M.log("list_names failed:", e)

    tests = [
        ("tiny_nbt", lambda: tiny_nbt(M.p("assets", "tiny.nbt"))),
        ("tiny_schem", lambda: tiny_schem(M.p("assets", "tiny.schematic"))),
        ("ruins_nbt", lambda: assets.make_ruins(M.p("assets", "ruins.nbt"))),
        ("ridge_nbt", lambda: assets.make_film_terrain(M.p("assets", "ridge.nbt"))),
    ]
    for name, maker in tests:
        t0 = time.time()
        try:
            path = maker()
            r = b.call("import_scenery", {"path": path, "name": name}, timeout=900)
            M.log("IMPORT %-12s OK  %.1fs %s" % (name, time.time() - t0, json.dumps(r)[:300]))
        except Exception as e:
            M.log("IMPORT %-12s FAIL %.1fs %s" % (name, time.time() - t0, str(e)[:400]))
    try:
        b.call("screenshot", {"path": M.p("view.png"), "overwrite": True})
    except Exception as e:
        M.log("screenshot:", e)
    # app log
    for src in (r"C:\MI\bin\Data\log.txt",):
        try:
            if os.path.exists(src):
                shutil.copy(src, M.p("app-log.txt"))
                M.log("copied app log", os.path.getsize(src))
        except Exception as e:
            M.log("log copy:", e)
    for root, dirs, files in os.walk(M.OUT):
        for f in sorted(files):
            M.log("out:", os.path.relpath(os.path.join(root, f), M.OUT))
    M.log("=== probe3 done", time.strftime("%H:%M:%S"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        M.log("PROBE FAILED")
        M.log(traceback.format_exc())
        sys.exit(1)
