"""Funciones compartidas: listar carpeta pública de Drive y descargar originales."""
import re, html, time, urllib.request, subprocess

AGENT = "Mozilla/5.0 (entregas-bot)"

def list_folder(fid, path="", depth=0):
    u = f"https://drive.google.com/embeddedfolderview?id={fid}"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": AGENT}), timeout=60) as r:
        page = r.read().decode("utf-8", "replace")
    items = []
    for m in re.finditer(r'<div class="flip-entry" id="entry-([\w-]+)".*?<div class="flip-entry-title">(.*?)</div>', page, re.S):
        eid, name = m.group(1), html.unescape(m.group(2)).strip()
        block = page[m.start():m.end()]
        if "/drive/folders/" in block or "folders/" in block and "file/d/" not in block:
            if depth < 2:
                items += list_folder(eid, f"{path}{name}/", depth + 1)
            continue
        items.append({"id": eid, "name": name, "path": path})
    return items

def download(fid, dest):
    url = f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t"
    for attempt in range(4):
        r = subprocess.run(["curl", "-sSL", "--fail", "-A", AGENT, "-o", str(dest), "-w", "%{content_type}", url],
                           capture_output=True, text=True)
        ctype = r.stdout.strip()
        if r.returncode == 0 and dest.exists() and dest.stat().st_size > 10000 and "text/html" not in ctype:
            return True
        print("  retry", dest.name, r.returncode, ctype, r.stderr[:200])
        time.sleep(5 * (attempt + 1))
    return False

