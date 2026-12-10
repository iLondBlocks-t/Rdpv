"""probe4 - find what makes Mine-imator reject a structure: block count, palette, or shape."""
import json, os, shutil, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mi_lib as M
import assets

PAL8 = [
    {"Name": "minecraft:stone"},
    {"Name": "minecraft:cobblestone"},
    {"Name": "minecraft:dirt"},
    {"Name": "minecraft:grass_block", "Properties": {"snowy": "false"}},
    {"Name": "minecraft:gravel"},
    {"Name": "minecraft:mossy_cobblestone"},
    {"Name": "minecraft:andesite"},
    {"Name": "minecraft:deepslate"},
]
PAL6 = PAL8[:6]


def flat(path, n, palette):
    """n blocks laid as a flat slab, 1 high, in a square that holds n of them."""
    side = 1
    while side * side < n:
        side += 1
    blocks = []
    for i in range(n):
        blocks.append((i % side, i // side, 0, i % len(palette)))
    return assets.write_structure(path, [side, side, 1], palette, blocks)


def main():
    M.log("=== probe4 start", time.strftime("%H:%M:%S"))
    b, proc = M.launch(wait=1500)
    shutil.rmtree(M.p("project"), ignore_errors=True)
    b.call("project_new", {"name": "Probe4", "folder": M.p("project"), "discard": True})
    M.log("project ok")

    cases = []
    for n in (400, 800, 1600, 2400):
        cases.append(("flat%d_p8" % n, flat(M.p("assets", "flat%d.nbt" % n), n, PAL8)))
    cases.append(("flat1600_p6", flat(M.p("assets", "flat1600p6.nbt"), 1600, PAL6)))
    # the real terrain tile that failed
    tiles = assets.make_film_terrain_tiles(M.p("assets"))
    cases.append(("tile_real", tiles[0][0]))
    # a terrain tile trimmed to a 1-block surface
    try:
        surf = assets.make_film_terrain_tiles(M.p("assets"), depth=0)
        cases.append(("tile_surface", surf[0][0]))
    except Exception as e:
        M.log("surface tile failed:", e)

    for name, path in cases:
        t0 = time.time()
        try:
            r = b.call("import_scenery", {"path": path, "name": name}, timeout=300)
            M.log("IMPORT %-14s OK   %.1fs size=%s" % (name, time.time() - t0, json.dumps(r.get("size"))))
        except Exception as e:
            M.log("IMPORT %-14s FAIL %.1fs %s" % (name, time.time() - t0, str(e)[:300]))

    try:
        b.call("screenshot", {"path": M.p("view.png"), "overwrite": True})
    except Exception as e:
        M.log("screenshot:", e)
    try:
        if os.path.exists(r"C:\MI\bin\Data\log.txt"):
            shutil.copy(r"C:\MI\bin\Data\log.txt", M.p("app-log.txt"))
            M.log("copied app log")
    except Exception as e:
        M.log("log copy:", e)
    M.log("=== probe4 done", time.strftime("%H:%M:%S"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        M.log("PROBE4 FAILED")
        M.log(traceback.format_exc())
        sys.exit(1)
