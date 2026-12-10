"""Minimal Mine-imator bridge client + keyframe collector (stdlib only)."""
import json, os, socket, subprocess, time, traceback

EXE = os.environ.get("MI_EXE", r"C:\Dev\Mine-imator\install\Mine-imator\Mine-imator.exe")
PORT = int(os.environ.get("MI_PORT", "41234"))
OUT = os.environ.get("MI_OUT", r"C:\Dev\out")
os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, "run.log")


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def p(*parts):
    """Forward-slashed absolute path inside OUT."""
    return "/".join([OUT.replace("\\", "/").rstrip("/")] + [str(x).strip("/") for x in parts])


class Bridge:
    def __init__(self, port=PORT):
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
                    raise RuntimeError("%s failed: %s" % (cmd, json.dumps(msg.get("error"))[:900]))
                return msg.get("result")

    # convenience
    def status(self):
        return self.call("get_status", timeout=60)

    def obj(self, oid):
        return self.call("get_object", {"id": oid})

    def scene(self):
        return self.call("get_scene")


def launch(wait=240, extra_args=None):
    args = [EXE, "--bridge", "--background"] + list(extra_args or [])
    log("launch:", " ".join(args))
    proc = subprocess.Popen(args, cwd=os.path.dirname(EXE))
    t0 = time.time()
    last = None
    while time.time() - t0 < wait:
        try:
            b = Bridge()
            st = b.call("get_status", timeout=30)
            log("bridge up in %.1fs" % (time.time() - t0), json.dumps(st)[:300])
            return b, proc
        except Exception as e:
            last = e
            time.sleep(3)
    raise RuntimeError("bridge did not come up: %r" % (last,))


class Keys:
    """Collect keyframes, flush in batches."""

    def __init__(self, bridge, batch=150):
        self.b = bridge
        self.items = []
        self.batch = batch
        self.count = 0

    def add(self, oid, frame, values):
        self.items.append({"id": oid, "frame": int(frame), "values": values})
        if len(self.items) >= self.batch:
            self.flush()

    def flush(self):
        if not self.items:
            return
        chunk = self.items
        self.items = []
        # send in slices so one bad entry does not lose everything
        for i in range(0, len(chunk), 50):
            part = chunk[i:i + 50]
            try:
                self.b.call("set_keyframes", {"keyframes": part})
                self.count += len(part)
            except Exception as e:
                log("set_keyframes FAILED on %d entries: %s" % (len(part), e))
                for single in part:
                    try:
                        self.b.call("set_keyframes", {"keyframes": [single]})
                        self.count += 1
                    except Exception as e2:
                        log("  keyframe rejected:", json.dumps(single)[:200], e2)
