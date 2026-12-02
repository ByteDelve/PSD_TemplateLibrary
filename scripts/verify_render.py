import json
import urllib.request, urllib.parse

BASE = "http://127.0.0.1:8901"


def post(path, payload):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode())


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=300) as r:
        return r.read()


TID = "人证-roposh/TX.psd"

meta = json.loads(get("/api/template?id=" + urllib.parse.quote(TID)))
print("canvas", meta["w"], meta["h"], "fields", len(meta["fields"]))

# 挑几个字段改值
targets = {}
for f in meta["fields"]:
    nm = (f["layer"] or "").lower()
    if "name" in nm and "name" not in targets:
        targets[f["i"]] = "JOHN A CITIZEN"
    elif ("dl" == nm or "dl " in nm or nm.strip() == "dl") and "dl" not in targets:
        targets[f["i"]] = "12345678"
    elif "dob" in nm:
        targets[f["i"]] = "01/15/1990"

print("改字段:", targets)

res = post("/api/render", {
    "id": TID,
    "values": {str(k): v for k, v in targets.items()},
    "hidden": [],
    "only_changed": True,
    "scale": 1,
    "format": "png",
})
print(res)

# 拉回图片
raw = get(res["url"])
open("verify_tx.png", "wb").write(raw)
print("saved verify_tx.png", len(raw), "bytes")