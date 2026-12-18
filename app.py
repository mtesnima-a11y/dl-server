import os, re, subprocess
from urllib.parse import quote
from flask import Flask, request, jsonify, Response, stream_with_context
from flask_cors import CORS
import requests, yt_dlp

app = Flask(__name__)
CORS(app, expose_headers=["Content-Disposition", "Content-Length"])

V = "best[height<=%s][format_id!=download][vcodec!=none][acodec!=none]/best[height<=%s][format_id!=download]/best[height<=%s]/best"
FORMATS = {
    "720": V % (720, 720, 720),
    "480": V % (480, 480, 480),
    "360": V % (360, 360, 360),
    "audio": "bestaudio[ext=m4a]/bestaudio",
}

def extract(url, q):
    opts = {"quiet": True, "noplaylist": True, "skip_download": True,
            "format": FORMATS.get(q, FORMATS["720"])}
    if os.path.exists("cookies.txt"):
        opts["cookiefile"] = "cookies.txt"
    with yt_dlp.YoutubeDL(opts) as ydl:
        return ydl.extract_info(url, download=False)

def err(e, code=400):
    msg = re.sub(r"\x1b\[[0-9;]*m", "", str(e)).replace("ERROR: ", "")
    return jsonify(error=msg[:300]), code

@app.get("/")
def home():
    return "ok"

@app.get("/api/info")
def info():
    url = request.args.get("url", "")
    if not url.startswith("http"):
        return err("رابط غير صالح")
    try:
        i = extract(url, "720")
        return jsonify(title=i.get("title"), thumbnail=i.get("thumbnail"),
                       duration=i.get("duration"), uploader=i.get("uploader"))
    except Exception as e:
        return err(e)

@app.get("/api/file")
def file():
    url, q = request.args.get("url", ""), request.args.get("q", "720")
    try:
        i = extract(url, q)
    except Exception as e:
        return err(e)
    ext = "m4a" if q == "audio" else "mp4"
    title = re.sub(r'[\\/:*?"<>|]+', "", i.get("title") or "video")[:80].strip() or "video"
    headers = {"Content-Disposition": "attachment; filename*=UTF-8''" + quote(f"{title}.{ext}")}
    mime = "audio/mp4" if q == "audio" else "video/mp4"
    src, h = i.get("url"), i.get("http_headers") or {}
    if not src:
        return err("تعذر استخراج رابط مباشر لهذه الجودة", 422)
    if "m3u8" in (i.get("protocol") or "") or ".m3u8" in src:
        hdr = "".join(f"{k}: {v}\r\n" for k, v in h.items())
        cmd = ["ffmpeg", "-loglevel", "error", "-headers", hdr, "-i", src, "-c", "copy",
               "-movflags", "frag_keyframe+empty_moov", "-f", "mp4", "pipe:1"]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        def gen():
            try:
                while True:
                    b = p.stdout.read(65536)
                    if not b: break
                    yield b
            finally:
                p.kill()
        return Response(stream_with_context(gen()), mimetype=mime, headers=headers)
    r = requests.get(src, headers=h, stream=True, timeout=30)
    if "Content-Length" in r.headers:
        headers["Content-Length"] = r.headers["Content-Length"]
    return Response(stream_with_context(r.iter_content(65536)), mimetype=mime, headers=headers)

import traceback
from werkzeug.exceptions import HTTPException

@app.errorhandler(Exception)
def _all(e):
    if isinstance(e, HTTPException):
        return e
    traceback.print_exc()
    return jsonify(error="خطأ داخلي: " + type(e).__name__ + ": " + str(e)[:250]), 500

@app.before_request
def _log():
    print("REQ", request.path, request.args.get("q", ""), flush=True)
