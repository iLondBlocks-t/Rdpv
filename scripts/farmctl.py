#!/usr/bin/env python3
"""Remote hands for the farm session: polls a private repo for commands, runs them on :99, posts results."""
import base64, json, os, subprocess, time, urllib.request, urllib.error, sys

REPO = "iLondBlocks-t/Rdpv"
BR = "farm-io"
TOK = os.environ.get("GITHUB_TOKEN", "").strip()
if not TOK:
    for _p in (os.path.expanduser("~/.ghtoken"), "/home/RDP/.ghtoken"):
        try:
            TOK = open(_p).read().strip()
            if TOK:
                break
        except OSError:
            pass
ENV = dict(os.environ, DISPLAY=":99")
LOG = "/tmp/farmctl.log"

def log(m):
    with open(LOG, "a") as f:
        f.write(time.strftime("%H:%M:%S ") + str(m) + "\n")

def api(path, method="GET", data=None):
    url = "https://api.github.com/repos/%s/contents/%s" % (REPO, path)
    if method == "GET":
        url += "?ref=" + BR
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, method=method,
        headers={"Authorization": "Bearer " + TOK, "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        log("api %s %s -> %s" % (method, path, e.code))
        return None

_CACHE = {}

def get_text(path):
    """Conditional GET: a 304 does not consume API quota."""
    url = "https://api.github.com/repos/%s/contents/%s?ref=%s" % (REPO, path, BR)
    hdrs = {"Authorization": "Bearer " + TOK, "Accept": "application/vnd.github+json"}
    etag, cached = _CACHE.get(path, (None, ""))
    if etag:
        hdrs["If-None-Match"] = etag
    req = urllib.request.Request(url, headers=hdrs)
    try:
        r = urllib.request.urlopen(req, timeout=25)
        raw = json.load(r)
        txt = base64.b64decode(raw["content"]).decode("utf-8", "replace")
        _CACHE[path] = (r.headers.get("ETag"), txt)
        return txt
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return cached
        if e.code in (403, 429):
            log("rate limited, backing off 90s")
            time.sleep(90)
            return cached
        log("get %s -> %s" % (path, e.code))
        return cached
    except Exception as e:
        log("get err %r" % (e,))
        return cached

def put(path, raw, msg="ctl"):
    d = api(path)
    body = {"message": msg, "content": base64.b64encode(raw).decode(), "branch": BR}
    if d and "sha" in d:
        body["sha"] = d["sha"]
    return api(path, "PUT", body) is not None

def sh(cmd, timeout=180):
    try:
        p = subprocess.run(["bash", "-lc", cmd], capture_output=True, text=True, timeout=timeout, env=ENV)
        return (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return "TIMEOUT after %ss" % timeout

def focus():
    sh("W=$(xdotool search --name 'Minecraft' 2>/dev/null | head -1); if [ -n \"$W\" ]; then xdotool windowfocus --sync $W 2>/dev/null; xdotool windowactivate --sync $W 2>/dev/null; fi; sleep 0.3; true")

def shot(name="last"):
    sh("ffmpeg -y -loglevel error -f x11grab -video_size 1024x576 -i :99 -frames:v 1 /tmp/shot.png", 60)
    try:
        raw = open("/tmp/shot.png", "rb").read()
    except OSError:
        return "no screenshot"
    put("ctl/shot-%s.png" % name, raw, "shot")
    return "shot %s %d bytes" % (name, len(raw))

def handle(line):
    line = line.rstrip("\n")
    if not line.strip() or line.startswith("#"):
        return ""
    cmd, _, arg = line.partition(" ")
    cmd = cmd.upper()
    if cmd == "TYPE":
        focus()
        sh("xdotool type --delay 45 --clearmodifiers %s" % json_quote(arg))
        return "typed"
    if cmd == "SEND":
        focus()
        sh("for i in 1 2 3; do xdotool key --clearmodifiers Escape; sleep 0.35; done; sleep 0.4; xdotool key --clearmodifiers t; sleep 0.6; xdotool type --delay 50 --clearmodifiers %s; sleep 0.5; xdotool key Return" % json_quote(arg))
        return "sent"
    if cmd == "RESET":
        focus()
        sh("for i in 1 2 3; do xdotool key --clearmodifiers Escape; sleep 0.35; done; echo reset")
        return "reset"
    if cmd == "KEY":
        focus()
        sh("xdotool key --clearmodifiers %s" % arg)
        return "key " + arg
    if cmd == "CLICK":
        focus()
        sh("xdotool mousemove %s click 1" % arg.replace(",", " "))
        return "click " + arg
    if cmd == "MOVE":
        sh("xdotool mousemove %s" % arg.replace(",", " "))
        return "move"
    if cmd == "SHOT":
        name = arg.strip() or "last"
        return shot(name)
    if cmd == "SH":
        return sh(arg)
    if cmd == "BOOTMC":
        sh("pkill -f KnotClient 2>/dev/null; sleep 1; nohup bash /usr/local/bin/mcboot-farm.sh > /tmp/mc.log 2>&1 & sleep 2; echo started")
        return "mc starting"
    if cmd == "SLEEP":
        time.sleep(float(arg or 5))
        return "slept " + arg
    return "unknown: " + cmd

def json_quote(s):
    import shlex
    return shlex.quote(s)

def main():
    log("farmctl start")
    last = ""
    idle = 0
    while True:
        try:
            tick(last, idle)
        except Exception as e:
            log("loop error: %r" % (e,))
            time.sleep(5)
        last = _last[0]
        idle = _idle[0]


_last = [""]
_idle = [0]

def tick(last, idle):
    if True:
        txt = get_text("ctl/cmd.txt")
        cid = ""
        for ln in txt.splitlines():
            if ln.startswith("#id "):
                cid = ln[4:].strip()
                break
        if cid and cid != last:
            _last[0] = cid
            out = []
            for ln in txt.splitlines():
                if ln.startswith("#id "):
                    continue
                r = handle(ln)
                if r:
                    out.append("%s -> %s" % (ln[:60], r[:400]))
            body = "#id %s\n%s\n" % (cid, "\n".join(out))
            put("ctl/result.txt", body[-9000:].encode(), "result")
            log("ran %s" % cid)
            _idle[0] = 0
        else:
            _idle[0] += 1
            if _idle[0] % 150 == 0:
                put("ctl/heartbeat.txt", (time.strftime("%Y-%m-%dT%H:%M:%SZ") + " alive\n").encode(), "hb")
        time.sleep(6)

if __name__ == "__main__":
    main()
