#!/usr/bin/env python3
"""Crea clips de previsualización (loop corto, sin audio) de los vídeos de una carpeta pública de Drive.

Cada _previews/<slug>.json tiene: {"slug": "...", "folder": "<ID carpeta>", "seconds": 8}
Para cada vídeo guarda en <out>/<slug>/_previews/: <id>.mp4 (720 px, sin audio) y <id>.jpg (fotograma),
más index.json con nombre, id, formato (16:9 / 9:16) y duración del original.
Uso: python3 scripts/drive_previews.py _previews/<slug>.json <out>
"""
import json, sys, pathlib, subprocess, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from drive_zip_lib import list_folder, download

VID = (".mp4", ".mov", ".m4v", ".avi", ".mxf")
job = json.loads(pathlib.Path(sys.argv[1]).read_text())
dest = pathlib.Path(sys.argv[2]) / job["slug"] / "_previews"; dest.mkdir(parents=True, exist_ok=True)
secs = int(job.get("seconds", 8))
index = []
with tempfile.TemporaryDirectory() as tmp:
    for f in list_folder(job["folder"]):
        if not f["name"].lower().endswith(VID):
            continue
        src = pathlib.Path(tmp) / ("v" + pathlib.Path(f["name"]).suffix.lower())
        print("get", f["path"] + f["name"], flush=True)
        if not download(f["id"], src):
            print("  FALLÓ", f["name"]); continue
        pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
              "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", str(src)],
              capture_output=True, text=True).stdout)
        st = pr["streams"][0]; w, h = st["width"], st["height"]
        rot = abs(int(next((d.get("rotation", 0) for d in st.get("side_data_list", [])), 0)))
        if rot in (90, 270): w, h = h, w
        dur = float(pr["format"]["duration"])
        start = max(0.0, min(dur * 0.25, dur - secs - 0.5))
        vf = "scale='if(gt(iw,ih),720,-2)':'if(gt(iw,ih),-2,720)'"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.2f}", "-i", str(src), "-t", str(secs), "-an",
                        "-vf", vf + ",fps=30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(dest / f"{f['id']}.mp4")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start + 1:.2f}", "-i", str(src), "-frames:v", "1",
                        "-vf", "scale='if(gt(iw,ih),1600,-2)':'if(gt(iw,ih),-2,1600)'", "-q:v", "4",
                        str(dest / f"{f['id']}.jpg")], check=True)
        m, s = divmod(round(dur), 60)
        index.append({"id": f["id"], "name": f["name"], "path": f["path"],
                      "format": "16:9" if w >= h else "9:16", "length": f"{m}:{s:02d}"})
        src.unlink()
(dest / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1))
print("ok", len(index), "vídeos")
