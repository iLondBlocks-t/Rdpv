import json, os, socket, subprocess, sys, time, traceback

EXE = os.environ.get("MI_EXE", r"C:\Dev\Mine-imator\install\Mine-imator\Mine-imator.exe")
PORT = int(os.environ.get("MI_PORT", "41234"))
OUT = os.environ.get("MI_OUT", r"C:\Dev\out")
os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, "smoke.log")

def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass

class Bridge:
    def __init__(self, port):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=600)
        self.buf = b""
        self.n = 0
    def call(self, cmd, args=None, timeout=900):
        self.n += 1
        req = json.dumps({"id": self.n, "cmd": cmd, "args": args or {}}) + "\n"
        self.s.sendall(req.encode())
        self.s.settimeout(timeout)
        while True:
            while b"\n" not in self.buf:
                chunk = self.s.recv(1 << 16)
                if not chunk:
                    raise RuntimeError("bridge closed the socket")
                self.buf += chunk
            line, self.buf = self.buf.split(b"\n", 1)
            if not line.strip():
                continue
            msg = json.loads(line)
            if msg.get("id") == self.n:
                if not msg.get("ok"):
                    raise RuntimeError("%s failed: %s" % (cmd, json.dumps(msg.get("error"))[:800]))
                return msg.get("result")

def wait_bridge(deadline=240):
    t0 = time.time()
    last = None
    while time.time() - t0 < deadline:
        try:
            b = Bridge(PORT)
            st = b.call("get_status", timeout=30)
            return b, st
        except Exception as e:
            last = e
            time.sleep(3)
    raise RuntimeError("bridge did not come up: %r" % (last,))

def main():
    results = {}
    log("== smoke start", time.strftime("%H:%M:%S"))
    log("exe exists:", os.path.exists(EXE), EXE)
    proc = subprocess.Popen([EXE, "--bridge", "--background"], cwd=os.path.dirname(EXE))
    log("launched pid", proc.pid)
    t0 = time.time()
    b, st = wait_bridge()
    log("bridge up after %.1fs" % (time.time() - t0), json.dumps(st)[:400])
    results["status"] = st

    b.call("project_new", {"name": "smoke", "folder": os.path.join(OUT, "proj").replace("\\", "/"), "discard": True})
    log("project_new ok")
    settings = {"tempo": 24, "video_width": 960, "video_height": 540,
                "render_preset": "balanced", "render_shadows": True, "render_ssao": True,
                "render_glow": True, "render_aa": True, "render_indirect": True,
                "render_samples": 16}
    ps = b.call("set_project_settings", {"settings": settings})
    log("settings:", json.dumps(ps)[:600])

    names = b.call("list_names", {"kind": "character"})
    log("character models:", json.dumps(names)[:300])

    hero = b.call("create_object", {"type": "char", "name": "Hero", "model": "human"})
    log("hero:", json.dumps(hero)[:400])
    hid = hero.get("id")
    try:
        sk = b.call("set_skin", {"id": hid, "player": "Notch"}, timeout=120)
        log("skin:", json.dumps(sk)[:300])
    except Exception as e:
        log("set_skin failed (continuing):", e)

    cam = b.call("create_object", {"type": "camera", "name": "Cam"})
    cid = cam.get("id")
    log("cam:", cid)

    kfs = [
        {"id": cid, "frame": 0, "values": {"pos_x": 0, "pos_y": -420, "pos_z": 90, "rot_x": 8, "rot_z": 0, "cam_fov": 45}},
        {"id": cid, "frame": 48, "values": {"pos_x": 120, "pos_y": -300, "pos_z": 70, "rot_x": 4, "rot_z": 12, "cam_fov": 40}},
        {"id": hid, "frame": 0, "values": {"pos_x": 0, "pos_y": 0, "pos_z": 0, "rot_y": 0}},
        {"id": hid, "frame": 48, "values": {"pos_x": 0, "pos_y": 0, "pos_z": 0, "rot_y": 90}},
    ]
    kr = b.call("set_keyframes", {"keyframes": kfs})
    log("keyframes:", json.dumps(kr)[:300])

    sc = b.call("get_scene")
    log("scene:", json.dumps(sc)[:600])

    b.call("set_view_camera", {"camera": cid})
    t1 = time.time()
    png = os.path.join(OUT, "frame0.png").replace("\\", "/")
    im = b.call("export_image", {"path": png, "overwrite": True, "high_quality": True}, timeout=600)
    log("export_image %.1fs" % (time.time() - t1), json.dumps(im)[:300])

    b.call("project_save")
    t2 = time.time()
    mp4 = os.path.join(OUT, "smoke.mp4").replace("\\", "/")
    mv = b.call("export_movie", {"path": mp4, "overwrite": True, "start_frame": 0, "end_frame": 48,
                                 "frame_rate": 24, "high_quality": True, "include_audio": True}, timeout=1800)
    log("export_movie %.1fs" % (time.time() - t2), json.dumps(mv)[:400])
    results["movie"] = mv
    for f in os.listdir(OUT):
        p = os.path.join(OUT, f)
        if os.path.isfile(p):
            log("out file:", f, os.path.getsize(p))
    log("== smoke OK")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        log("SMOKE FAILED")
        log(traceback.format_exc())
        sys.exit(1)
