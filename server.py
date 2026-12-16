from flask import Flask, request, jsonify, redirect
from flask_cors import CORS
import yt_dlp
import os

app = Flask(__name__)
CORS(app)

COOKIE_FILE = "/tmp/cookies.txt"

def get_cookie_file():
    raw_cookies = os.environ.get("YT_COOKIES", "").strip()
    if not raw_cookies:
        return None

    lines = ["# Netscape HTTP Cookie File", ""]
    for raw_line in raw_cookies.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 7:
            continue
        domain = parts[0].strip().lstrip(".").lower()
        if "youtube.com" in domain:
            lines.append("\t".join(parts[:7]))

    if len(lines) <= 2:
        return None

    with open(COOKIE_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return COOKIE_FILE

def format_dur(sec):
    if not sec:
        return "Full"
    sec = int(sec)
    m, s = divmod(sec, 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"

@app.route("/ping")
def ping():
    return jsonify({"status": "ok"})

@app.route("/search")
def search():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify([])

    base_url = request.host_url.rstrip("/")

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "skip_download": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch12:{query}", download=False)
            entries = info.get("entries", []) if info else []
            results = []
            for item in entries:
                vid = item.get("id")
                if not vid:
                    continue
                dur = item.get("duration") or 0
                if dur and (dur < 45 or dur > 3600):
                    continue
                thumbs = item.get("thumbnails") or []
                cover = thumbs[-1].get("url") if thumbs else f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
                channel = item.get("uploader") or item.get("channel") or "HS Online"
                dur_text = format_dur(dur)
                results.append({
                    "id": f"yt-{vid}",
                    "title": item.get("title", "Unknown Song"),
                    "artist": f"{channel} • {dur_text}",
                    "baseArtist": f"{channel} • {dur_text}",
                    "icon": "🎵",
                    "cover": cover,
                    "url": f"{base_url}/stream?id={vid}",
                    "isOffline": False
                })
            return jsonify(results)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/stream")
def stream():
    vid = request.args.get("id", "").strip()
    if not vid:
        return "Missing ID", 400

    cookie_path = get_cookie_file()

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "noplaylist": True,
    }
    if cookie_path:
        ydl_opts["cookiefile"] = cookie_path

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
            audio_url = info.get("url")
            if not audio_url:
                return "Audio stream nahi mila", 404
            return redirect(audio_url, code=302)
    except Exception as e:
        return str(e), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"HS Music Server chal raha hai: http://0.0.0.0:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)
