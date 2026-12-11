# Entregas · Manu Galdámez — cómo hacer una entrega

Manu pega en el chat un link de carpeta de Google Drive y los datos del proyecto (o la cotización). Tú haces TODO lo demás sin pedirle archivos.
Sitio publicado por Netlify desde la rama `main`: https://entregas.manugaldamez.com/<slug>  (también responde en https://manuentregas.netlify.app/<slug>)

## 0. Repo
- `add_repo` owner `manuelgaldamezfoto`, repo `ENTREGAS`, access `push`. Clonar en /home/claude/entregas.
- Commits con: `git -c user.name="Manu Galdámez" -c user.email="manuelgaldamezfoto@gmail.com" commit ...`

## 1. Comprobar la carpeta (conector Google Drive)
- ID de carpeta = lo que va tras `/folders/` en el link.
- `get_file_metadata` (título) y `get_file_permissions`: debe haber `type: anyone, role: reader`. Si no, para y pide a Manu que la comparta como "Cualquier persona con el enlace" (sin eso, ni el proceso ni el cliente pueden verla).
- No uses `download_file_content` para fotos: falla con archivos de más de ~6 MB.

## 2. Descargar miniaturas (automático, GitHub Actions)
- Crea `_jobs/<slug>.json` → `{"slug": "<slug>", "folder": "<ID carpeta>", "size": 1600}`, commit y push a `main`.
- La Action "Descargar miniaturas de Drive" lista la carpeta (y subcarpetas, 2 niveles) y sube las imágenes a 1600 px a la rama `drive-cache` en `<slug>/`, con `_report.json` (ok/fail) y `_manifest.json` (imágenes, vídeos y otros con sus IDs). Tarda 2–4 min.
- Espera en segundo plano con `git ls-remote origin drive-cache` + `git fetch --depth 1 origin drive-cache` hasta que exista `<slug>/_report.json`. Ábrela con `git worktree add /home/claude/cache FETCH_HEAD`.
- Si hay que repetir (Manu cambió la carpeta), borra `<slug>/` en `drive-cache` y vuelve a hacer push del job.

## 2b. Descarga directa (ZIP) — por defecto en todas las entregas
- Crea `_zips/<slug>.json` → `{"slug": "<slug>", "folder": "<ID carpeta>", "name": "<NOMBRE>"}` y haz push (puede ir en el mismo push que el job).
- La Action "Crear ZIP de descarga directa" baja los originales de Drive, los empaqueta sin comprimir y los sube como `<NOMBRE>.zip` a la release `entrega-<slug>`. Tarda ~5–10 min. Límite: 2 GB por ZIP.
- Comprueba con `curl -s https://api.github.com/repos/manuelgaldamezfoto/entregas/releases` que el archivo existe y su tamaño.
- En `config.json`: `downloads.zip` = `https://github.com/manuelgaldamezfoto/entregas/releases/download/entrega-<slug>/<NOMBRE>.zip`, `downloads.zipSize` = p. ej. `"ZIP 1.4 GB"`, y `downloads.all` = link de la carpeta (sale como botón secundario "Ver la carpeta en Drive").
- Los botones "Descargar" de cada video bajan el archivo directo (drive.usercontent) sin pasar por Drive.
- Si Manu cambia la carpeta, vuelve a hacer push de `_zips/<slug>.json` (con cualquier cambio) y se reemplaza el ZIP.
- Si todo pasa de 1.9 GB, la Action lo parte sola: un ZIP por subcarpeta (`<NOMBRE>_FOTOS`, `<NOMBRE>_VIDEOS`…) y, si una sigue siendo grande, en partes (`_1`, `_2`). Entonces usa `downloads.zips: [{url, label {es,en}, size}]` y `downloads.fileTotal` en lugar de `zip`/`zipSize`; cada botón descarga directo.
- Si no quieres que el cliente vea Drive, deja `downloads.all: null` (no sale el botón de la carpeta).

## 2c. Previsualización de vídeos (si hay vídeos)
- Crea `_previews/<slug>.json` → `{"slug": "<slug>", "folder": "<ID carpeta>", "seconds": 8}` y haz push.
- La Action "Crear previsualizaciones de vídeo" baja cada vídeo y deja en `drive-cache/<slug>/_previews/` un loop `<id>.mp4` (720 px, sin audio), un fotograma `<id>.jpg` e `index.json` (formato y duración reales). Tarda 1–2 min.
- Copia a `<slug>/v-*.mp4` y `v-*.jpg` y pon en cada video `preview` (el loop) y `poster` (el fotograma): la tarjeta se reproduce sola en silencio; "Ver" abre el vídeo completo.

## 3. Elegir
- Haz hojas de contactos con `montage` (40 por hoja, 8 columnas) y míralas TODAS. Mapea posición → nombre con la lista ordenada.
- Portada: horizontal, la más reconocible del lugar (aérea o plano general). Si hay un vídeo-loop corto en la carpeta, puede ir de portada.
- Selección: 8–12 fotos variadas (o las que pida Manu) (espacios, detalle, gente, comida/bebida, surf si hay). Evita casi-duplicados y repetir la misma escena. Mezcla horizontales y verticales.
- Copia a `<slug>/portada.jpg` y `<slug>/01.jpg…` (máx. 1600 px, `convert -strip -quality 78 -interlace Plane`).

## 4. Configurar y construir
- Crea `<slug>/config.json` siguiendo `pomelo/config.json` (mismos campos). Reglas:
  - Sin precios. Sin datos inventados: si no sabes una fecha o un dato, pregúntalo o déjalo fuera.
  - `photoTotal` = número de imágenes del manifest. `downloads.all` = link de la carpeta. `downloads.web` = link de una subcarpeta "web" si existe, si no `null`.
  - Vídeos del manifest → `videos: [{title, format: "16:9"|"9:16", length (opcional), drive: "https://drive.google.com/file/d/<ID>/view"}]`. El formato se deduce del nombre o se pregunta. Se reproducen dentro de la página.
  - Opcional: `deliverables` {es,en: [["121", "Fotografías", "detalle"], …]} para la sección "Qué incluye" (usa las cifras reales del manifest).
  - Opcional: `poster` en cada video (una foto de la sesión como portada de la tarjeta), `asks` {es,en} para cambiar los dos bloques de "Si te gustó" cuando el cliente no es un hotel, y `location: null` si no sabes el lugar.
  - `website`: Instagram (la web de Manu está caída).
  - Español de México para clientes mexicanos (tú / ustedes, nunca vosotros). Inglés si el cliente es angloparlante (`lang: "en"`).
  - Nota al cliente: 2–3 frases, concreta, sin clichés ni emojis.
- `python3 scripts/build.py <slug>` genera `<slug>/index.html`.
- Revisa una vez con Playwright (390 px y 1280 px, sin errores ni scroll horizontal).

## 5. Publicar y responder
- Commit + push a `main`. Netlify publica en ~1 min.
- Responde a Manu con: link, mensaje corto para el cliente (WhatsApp/email, en su idioma), checklist (permisos de Drive, datos, pagos pendientes) y lo que no cuadre con la cotización.

## Archivos
- `_plantilla.html` — plantilla base (objeto CONFIG). Cambios de diseño aquí y luego reconstruir las páginas.
- `scripts/build.py` — CONFIG desde config.json → index.html.
- `scripts/drive_fetch.py` + `.github/workflows/drive-fetch.yml` — descarga de miniaturas.
- `robots.txt` y `noindex` — las entregas no aparecen en Google.
- Legal: `privacidad/index.html` (aviso de privacidad ES/EN, LFPDPPP). La plantilla enlaza el aviso bajo el formulario y en el pie, pone © y una nota de derechos de autor/licencia en "Uso del material". Si la cotización trae condiciones de uso concretas, añádelas como un item más de `usage`.
- Feedback: cada página tiene un formulario opcional (Netlify Forms, nombre `feedback`, campos `cliente` y `mensaje`). Las respuestas llegan al panel de Netlify (Forms) y al email de Manu si tiene la notificación activada.
