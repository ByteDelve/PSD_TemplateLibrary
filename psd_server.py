#!/usr/bin/env python3
"""
psd_server.py —— 全量 PSD 本地编辑工作台后端

功能：
  - 枚举 PSD/ 下全部模板
  - 原图 / 去文字底图预览
  - 按真实图层边界框修改文字、隐藏字段、替换照片位
  - 导出 PNG / JPG，保存到 exports/
  - 全部处理在本机完成，不上传任何文件

依赖：pip install psd-tools pillow scipy
启动：python psd_server.py --port 8901
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import mimetypes
import os
import re
import threading
import time
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import curl_cffi  # noqa: F401  # 已装则复用环境；本服务不访问外网
from PIL import Image, ImageColor, ImageDraw, ImageFont
from psd_tools import PSDImage

ROOT = Path(__file__).resolve().parent
PSD_ROOT = ROOT / "PSD"
CACHE = ROOT / ".cache_psd"
EXPORTS = ROOT / "exports"
INDEX_FILE = ROOT / "psd_index_full.json"
UI_FILE = ROOT / "psd_studio.html"
CACHE.mkdir(exist_ok=True)
EXPORTS.mkdir(exist_ok=True)

INDEX_LOCK = threading.Lock()
RENDER_LOCK = threading.Lock()
INDEX = []
BY_ID = {}


def load_index():
    global INDEX, BY_ID
    if not INDEX_FILE.exists():
        INDEX, BY_ID = [], {}
        return
    data = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    out = []
    for i, item in enumerate(data):
        if not item.get("ok", True):
            continue
        file = item.get("file", "")
        folder = item.get("folder", "")
        rel = f"{folder}/{file}" if folder else file
        p = (PSD_ROOT / rel).resolve()
        if not p.exists() or not str(p).startswith(str(PSD_ROOT.resolve())):
            # 兼容旧索引：按文件名回退查找
            hits = list(PSD_ROOT.rglob(file))
            if not hits:
                continue
            p = hits[0].resolve()
            rel = str(p.relative_to(PSD_ROOT)).replace("\\", "/")
        item = dict(item)
        item["id"] = rel
        item["name"] = file
        item["path"] = str(p)
        out.append(item)
    INDEX = out
    BY_ID = {x["id"]: x for x in INDEX}


load_index()


def safe_id(value: str) -> Path:
    value = unquote(value or "").replace("\\", "/").lstrip("/")
    if not value or ".." in value.split("/"):
        raise ValueError("非法模板路径")
    item = BY_ID.get(value)
    if item:
        return Path(item["path"])
    p = (PSD_ROOT / value).resolve()
    if not str(p).startswith(str(PSD_ROOT.resolve())) or not p.is_file():
        raise FileNotFoundError(value)
    return p


def public_item(item):
    return {
        "id": item["id"],
        "name": item["name"],
        "cat": item.get("cat", "其他"),
        "mb": item.get("mb", 0),
        "w": item.get("w", 0),
        "h": item.get("h", 0),
        "text_count": item.get("text_count", 0),
        "megapixel": item.get("megapixel", 0),
    }


def font_candidates(name: str):
    n = (name or "").lower()
    files = []
    # 站点已下载的字体优先
    for p in [ROOT / "fonts", ROOT / "mv_docs" / "字体", ROOT / "fonts_pool"]:
        if p.exists():
            for f in p.rglob("*"):
                if f.suffix.lower() in (".ttf", ".otf", ".ttc"):
                    files.append(f)
    win = Path("C:/Windows/Fonts")
    if win.exists():
        files += list(win.glob("*.ttf")) + list(win.glob("*.otf"))
    # 按常见 PostScript 名称映射
    if "ocr" in n:
        preferred = ["OCR-b-clean.ttf", "ocrb10.ttf", "ocrb.ttf"]
    elif "cour" in n or "courier" in n:
        preferred = ["cour_clean.ttf", "cour.ttf", "courbd.ttf"]
    elif "times" in n:
        preferred = ["times.ttf", "timesbd.ttf"]
    elif "simsun" in n or "宋体" in n:
        preferred = ["simsun_clean.ttf", "simsun.ttc"]
    elif "bold" in n or "bd" in n:
        preferred = ["arialbd.ttf", "Arial_Regular.ttf", "arial.ttf"]
    else:
        preferred = ["arial.ttf", "Arial_Regular.ttf", "calibri.ttf"]
    for pref in preferred:
        for f in files:
            if f.name.lower() == pref.lower():
                return f
    # 字体名包含匹配
    base = re.sub(r"(bold|italic|mt|ps|regular|[-_ ]+)", "", n)
    for f in files:
        if base and base in f.stem.lower().replace("-", "").replace("_", ""):
            return f
    for f in files:
        if f.name.lower() in ("arial.ttf", "calibri.ttf", "arial_0.ttf"):
            return f
    return files[0] if files else None


FONT_CACHE = {}


def get_font(name, size):
    size = max(5, int(round(size)))
    key = (name or "", size)
    if key in FONT_CACHE:
        return FONT_CACHE[key]
    path = font_candidates(name)
    if path:
        try:
            font = ImageFont.truetype(str(path), size=size)
            FONT_CACHE[key] = font
            return font
        except Exception:
            pass
    font = ImageFont.load_default()
    FONT_CACHE[key] = font
    return font


def number(v, default=0.0):
    try:
        return float(v)
    except Exception:
        return default


def rgba(values):
    try:
        vals = list(values)[1:4]
        return tuple(max(0, min(255, int(round(float(v) * 255)))) for v in vals) + (255,)
    except Exception:
        return (0, 0, 0, 255)


def extract_fields(psd: PSDImage):
    """直接读取 PSD，返回真实坐标、字号、颜色与图层序号。"""
    fields = []
    image_layers = []
    fontset = []
    try:
        lm = psd._record.layer_and_mask_information
        fs = getattr(lm.layer_info, "font_set", None)
        if isinstance(fs, dict):
            for k, v in fs.items():
                if isinstance(v, dict):
                    fontset.append(v.get("Name", ""))
    except Exception:
        pass

    layers = list(psd.descendants())
    for idx, layer in enumerate(layers):
        try:
            bb = layer.bbox
            x0, y0, x1, y1 = [number(v) for v in bb]
            bw, bh = max(1, x1 - x0), max(1, y1 - y0)
        except Exception:
            x0 = y0 = bw = bh = 0

        if layer.kind == "type":
            try:
                text = layer.text or ""
            except Exception:
                text = ""
            try:
                tf = layer.transform
                sy = abs(number(tf[3], 1.0)) or 1.0
                angle = math.degrees(math.atan2(number(tf[2]), number(tf[0], 1.0)))
            except Exception:
                sy, angle = 1.0, 0.0
            size, font, color, leading = 20 * sy, "", (20, 20, 20, 255), 0
            align = "left"
            try:
                ed = layer.engine_dict or {}
                runs = (ed.get("StyleRun") or {}).get("RunArray") or []
                if runs:
                    sd = (runs[0].get("StyleSheet") or {}).get("StyleSheetData") or {}
                    size = number(sd.get("FontSize"), 20) * sy
                    fi = int(number(sd.get("Font"), -1))
                    if 0 <= fi < len(fontset):
                        font = fontset[fi]
                    fc = sd.get("FillColor") or {}
                    if fc.get("Values"):
                        color = rgba(fc["Values"])
                    lead = number(sd.get("Leading"), 0)
                    leading = lead * sy if lead else size * 1.15
                pruns = (ed.get("ParagraphRun") or {}).get("RunArray") or []
                if pruns:
                    props = (pruns[0].get("ParagraphSheet") or {}).get("Properties") or {}
                    just = int(number(props.get("Justification"), 0))
                    align = {0: "left", 1: "right", 2: "center"}.get(just, "left")
            except Exception:
                pass
            fields.append({
                "i": idx, "layer": layer.name or f"字段 {idx}",
                "text": text, "x": x0, "y": y0, "w": bw, "h": bh,
                "size": max(4, size), "font": font, "color": list(color),
                "leading": leading or size * 1.15, "align": align,
                "angle": angle, "visible": bool(layer.visible),
            })
        elif layer.kind in ("smartobject", "pixel"):
            name = (layer.name or "").lower()
            if bw >= 35 and bh >= 35 and re.search(
                r"photo|picture|portrait|avatar|headshot|image|your picture|照片|人像|头像",
                name, re.I):
                image_layers.append({
                    "i": idx, "layer": layer.name, "x": x0, "y": y0,
                    "w": bw, "h": bh, "visible": bool(layer.visible),
                })
    return fields, image_layers


@lru_cache(maxsize=32)
def template_meta(rel):
    psd = PSDImage.open(safe_id(rel))
    fields, image_layers = extract_fields(psd)
    return {
        "id": rel, "name": BY_ID.get(rel, {}).get("name", Path(rel).name),
        "cat": BY_ID.get(rel, {}).get("cat", "其他"),
        "w": psd.width, "h": psd.height,
        "fields": fields, "image_layers": image_layers,
        "layer_count": len(list(psd.descendants())),
    }


def capped_image(img, max_side=2200):
    img = img.convert("RGBA")
    w, h = img.size
    if max(w, h) > max_side:
        s = max_side / max(w, h)
        img = img.resize((max(1, int(w * s)), max(1, int(h * s))), Image.Resampling.LANCZOS)
    return img


def save_png(img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(path, "PNG", optimize=True)


def cached_composite(rel, blank=False, hide=(), max_side=2200):
    key = hashlib.sha1((rel + ("|blank" if blank else "") + "|" + ",".join(map(str, sorted(hide))) + f"|{max_side}").encode()).hexdigest()
    dest = CACHE / f"{key}.png"
    if dest.exists() and dest.stat().st_size > 100:
        return Image.open(dest).convert("RGBA")
    # psd_tools 的图层对象修改只在本线程的 PSD 实例上发生
    with RENDER_LOCK:
        psd = PSDImage.open(safe_id(rel))
        layers = list(psd.descendants())
        if blank:
            for layer in layers:
                if layer.kind == "type":
                    layer.visible = False
        for i in hide:
            if 0 <= i < len(layers):
                layers[i].visible = False
        img = psd.composite()
        if img is None:
            img = Image.new("RGBA", (psd.width, psd.height), "white")
        img = capped_image(img, max_side)
        save_png(img, dest)
    return Image.open(dest).convert("RGBA")


def wrap_text(draw, text, font, max_width):
    if not text:
        return []
    out = []
    for raw in text.replace("\r", "\n").split("\n"):
        if not raw:
            out.append("")
            continue
        words = raw.split(" ")
        cur = ""
        for word in words:
            test = word if not cur else cur + " " + word
            if draw.textlength(test, font=font) <= max_width or not cur:
                cur = test
            else:
                out.append(cur)
                cur = word
        if cur:
            out.append(cur)
    return out


def draw_field(base, field, text, scale=1.0):
    if not text:
        return
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    x, y = number(field["x"]) * scale, number(field["y"]) * scale
    w = max(10, number(field["w"], 200) * scale)
    h = max(10, number(field["h"], 40) * scale)
    size = max(4, number(field["size"], 20) * scale)
    font = get_font(field.get("font"), size)
    color = tuple(field.get("color") or [20, 20, 20, 255])
    lines = wrap_text(draw, text, font, w)
    leading = max(size * 1.1, number(field.get("leading"), size * 1.15) * scale)
    if len(lines) * leading > h and lines:
        factor = max(0.45, h / (len(lines) * leading))
        size = max(4, size * factor)
        font = get_font(field.get("font"), size)
        leading = max(size * 1.05, leading * factor)
        lines = wrap_text(draw, text, font, w)
    for j, line in enumerate(lines):
        if not line:
            continue
        if field.get("align") == "center":
            tx = x + max(0, (w - draw.textlength(line, font=font)) / 2)
        elif field.get("align") == "right":
            tx = x + max(0, w - draw.textlength(line, font=font))
        else:
            tx = x
        draw.text((tx, y + j * leading), line, font=font, fill=color)
    angle = number(field.get("angle"), 0)
    if abs(angle) > 0.5:
        layer = layer.rotate(angle, resample=Image.Resampling.BICUBIC, center=(x, y))
    base.alpha_composite(layer)


def render_edit(rel, payload):
    meta = template_meta(rel)
    values = payload.get("values") or {}
    hidden = set(int(x) for x in (payload.get("hidden") or []))
    overrides = payload.get("overrides") or {}
    only_changed = bool(payload.get("only_changed", True))
    scale = max(0.5, min(3.0, number(payload.get("scale"), 1)))
    fmt = (payload.get("format") or "png").lower()
    fields = [dict(f) for f in meta["fields"]]
    for f in fields:
        ov = overrides.get(str(f["i"])) or {}
        for key in ("x", "y", "size", "angle"):
            if key in ov:
                f[key] = number(ov[key], f.get(key, 0))

    changed = []
    for f in fields:
        i = f["i"]
        if i in hidden:
            changed.append(i)
        elif str(i) in values and values[str(i)] != f["text"]:
            changed.append(i)
        elif not only_changed:
            changed.append(i)
    bg = cached_composite(rel, blank=False, hide=changed, max_side=12000)
    if scale != 1:
        bg = bg.resize((int(bg.width * scale), int(bg.height * scale)), Image.Resampling.LANCZOS)

    for f in fields:
        i = f["i"]
        if i in hidden:
            continue
        if str(i) not in values:
            continue
        text = str(values[str(i)])
        if not only_changed and text == f["text"]:
            pass
        elif text == f["text"]:
            continue
        draw_field(bg, f, text, scale=scale)

    # 可选：替换图片图层（上传的 base64 图片，按图层框裁切）
    replacements = payload.get("images") or {}
    for key, data_url in replacements.items():
        try:
            i = int(key)
            raw = base64.b64decode(data_url.split(",", 1)[-1])
            im = Image.open(io.BytesIO(raw)).convert("RGBA")
            target = next((x for x in meta["image_layers"] if x["i"] == i), None)
            if not target:
                continue
            # 该图层的原图已由 cached_composite 保留；覆盖即可
            tw = max(1, int(target["w"] * scale))
            th = max(1, int(target["h"] * scale))
            ratio = max(tw / im.width, th / im.height)
            im = im.resize((int(im.width * ratio), int(im.height * ratio)), Image.Resampling.LANCZOS)
            left = (im.width - tw) // 2
            top = (im.height - th) // 2
            im = im.crop((left, top, left + tw, top + th))
            bg.alpha_composite(im, (int(target["x"] * scale), int(target["y"] * scale)))
        except Exception:
            continue

    stamp = time.strftime("%Y%m%d-%H%M%S")
    base_name = re.sub(r"[^\w.\-]+", "_", Path(rel).stem)[:80]
    filename = f"{base_name}_{stamp}.{ 'jpg' if fmt in ('jpg', 'jpeg') else 'png' }"
    dest = EXPORTS / filename
    if fmt in ("jpg", "jpeg"):
        bg.convert("RGB").save(dest, "JPEG", quality=95, subsampling=0)
    else:
        bg.convert("RGB").save(dest, "PNG", optimize=True)
    return {
        "ok": True, "file": filename,
        "url": f"/exports/{filename}",
        "width": bg.width, "height": bg.height,
        "bytes": dest.stat().st_size,
        "changed": changed,
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "PSDStudio/1.0"

    def log_message(self, fmt, *args):
        # 保留请求日志，但不输出 PSD 内容或长参数
        print(f"[{self.log_date_time_string()}] {self.command} {self.path.split('?')[0]}")

    def send_json(self, obj, status=200):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def send_bytes(self, raw, content_type="application/octet-stream"):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        q = parse_qs(parsed.query)
        try:
            if path in ("/", "/psd_studio.html"):
                self.send_bytes(UI_FILE.read_bytes(), "text/html; charset=utf-8")
                return
            if path == "/api/templates":
                load_index()
                self.send_json({"count": len(INDEX),
                                "items": [public_item(x) for x in INDEX]})
                return
            if path == "/api/template":
                rel = q.get("id", [""])[0]
                self.send_json(template_meta(rel))
                return
            if path == "/api/image":
                rel = q.get("id", [""])[0]
                mode = q.get("mode", ["original"])[0]
                img = cached_composite(rel, blank=(mode == "blank"), max_side=2400)
                buf = io.BytesIO()
                img.convert("RGB").save(buf, "JPEG", quality=90)
                self.send_bytes(buf.getvalue(), "image/jpeg")
                return
            if path.startswith("/exports/"):
                name = Path(unquote(path[len("/exports/"):])).name
                p = (EXPORTS / name).resolve()
                if not str(p).startswith(str(EXPORTS.resolve())) or not p.is_file():
                    self.send_json({"error": "not found"}, 404)
                    return
                self.send_bytes(p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")
                return
            if path == "/api/health":
                self.send_json({"ok": True, "templates": len(INDEX)})
                return
            self.send_json({"error": "not found"}, 404)
        except Exception as e:
            self.send_json({"ok": False, "error": f"{type(e).__name__}: {str(e)}"}, 500)

    def do_POST(self):
        parsed = urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n > 80 * 1024 * 1024:
                self.send_json({"error": "请求过大"}, 413)
                return
            body = self.rfile.read(n)
            payload = json.loads(body.decode("utf-8")) if body else {}
            if parsed.path == "/api/render":
                rel = payload.get("id", "")
                result = render_edit(rel, payload)
                self.send_json(result)
                return
            self.send_json({"error": "not found"}, 404)
        except Exception as e:
            self.send_json({"ok": False, "error": f"{type(e).__name__}: {str(e)}"}, 500)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8901)
    args = ap.parse_args()
    print(f"PSD Studio: http://{args.host}:{args.port}/")
    print(f"模板：{len(INDEX)} 个；导出目录：{EXPORTS}")
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()