import json
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8901"


def post(path, payload):
    req = urllib.request.Request(
        BASE + path, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read().decode())


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=600) as r:
        return r.read()


def test(tid, picks, out, scale=1):
    print(f"\n=== {tid}")
    meta = json.loads(get("/api/template?id=" + urllib.parse.quote(tid)))
    print(f"  canvas {meta['w']}x{meta['h']}  fields {len(meta['fields'])}")
    values = {}
    for f in meta["fields"]:
        nm = (f["layer"] or "").lower()
        for key, val in picks.items():
            if key in nm and f["i"] not in values:
                values[f["i"]] = val
                print(f"  → [{f['i']}] {f['layer'][:34]:36s} = {val}")
                break
    if not values:
        print("  未匹配到字段，跳过")
        return
    res = post("/api/render", {
        "id": tid, "values": {str(k): v for k, v in values.items()},
        "hidden": [], "only_changed": True, "scale": scale, "format": "png",
    })
    print("  ", res.get("file"), res.get("width"), "x", res.get("height"),
          f"{res.get('bytes',0)/1048576:.1f}MB")
    raw = get(res["url"])
    open(out, "wb").write(raw)
    print("  saved", out, len(raw))


test("人证-roposh/TX.psd", {"last name": "SMITH"}, "verify_tx2.png")

# 护照
idxs = json.loads(get("/api/templates"))["items"]
pp = [x for x in idxs if "australia_pass" in x["id"]]
if pp:
    test(pp[0]["id"], {"surname": "SMITH", "given": "JOHN", "name": "SMITH"},
         "verify_passport.png")