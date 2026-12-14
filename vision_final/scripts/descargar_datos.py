"""Descarga reproducible de datasets y videos (ver .context/project/execution-plan.md, T4).

Uso:
    python scripts/descargar_datos.py --todo
    python scripts/descargar_datos.py --cinturon --mendeley --real-check --videos

Es idempotente: no vuelve a bajar lo que ya existe con el tamaño/hash esperado.
Solo usa la biblioteca estándar (y cv2 para convertir el video).
"""
import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UA = "monitor-conductor-academico/1.0"
REINTENTOS = 3

HF_REPO = "c3rl/seatbelt-detection-v2"
HF_REV = "5fa939d40b5f875c3b803e95fee9cafe204317da"
HF_DEST = RAIZ / "datasets" / "cinturon_hf_v2"
HF_ESPERADO = {"seatbelt": 1500, "noseatbelt": 1000}
GH_ESPERADO = {"test": 85, "valid": 179}

MENDELEY_URL = ("https://data.mendeley.com/public-files/datasets/562zj8n7xf/files/"
                "35739bb9-8b9c-4c99-b2c6-4a0f49fb717d/file_downloaded")
MENDELEY_SHA = "87c1713ee9b036db542ebeb7cd5cf7618cc5b41e4e9286ec2741efd7985539bf"
MENDELEY_BYTES = 138325288
MENDELEY_DIR = RAIZ / "datasets" / "mendeley_driver_risk"
MENDELEY_ZIP = MENDELEY_DIR / "driver_risk_behavior.zip"
MENDELEY_EXTRAIDO = MENDELEY_DIR / "extraido"

GH_REPO = "Junhwipark/yolov5-seat-belt"
GH_REV = "6b2b1c191d768377f236ca82bb507d7a8707efd4"  # HEAD de main el 2026-12-04 (último commit 2024-11-21)
GH_DEST = RAIZ / "datasets" / "cinturon_real_check"
GH_PREFIJOS = ("data/test/images", "data/valid/images")

VIDEO_URL = "https://upload.wikimedia.org/wikipedia/commons/b/b8/Archie_Shepp_interview_1978.webm"
VIDEO_DIR = RAIZ / "videos" / "demo"
VIDEO_WEBM = VIDEO_DIR / "archie_shepp_1978.webm"
VIDEO_MP4 = VIDEO_DIR / "archie_shepp_1978.mp4"

FUENTES = RAIZ / "datasets" / "fuentes.csv"
CAMPOS = ["recurso", "url", "revision_sha", "licencia", "n_archivos", "bytes"]


def abrir(url, accept=None):
    cab = {"User-Agent": UA}
    if accept:
        cab["Accept"] = accept
    return urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=120)


def con_reintentos(fn, *args):
    ultimo = None
    for i in range(REINTENTOS):
        try:
            return fn(*args)
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"falló tras {REINTENTOS} intentos: {ultimo}")


def _bajar(url, destino, esperado=None):
    destino = Path(destino)
    if destino.exists() and (esperado is None or destino.stat().st_size == esperado):
        return "existente"
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(destino.name + ".part")
    with abrir(url) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    if esperado is not None and tmp.stat().st_size != esperado:
        tmp.unlink()
        raise IOError(f"tamaño inesperado en {url}")
    os.replace(tmp, destino)
    return "descargado"


def bajar(url, destino, esperado=None):
    return con_reintentos(_bajar, url, destino, esperado)


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def cargar_fuentes():
    if not FUENTES.exists():
        return {}
    with open(FUENTES, newline="", encoding="utf-8") as f:
        return {fila["recurso"]: fila for fila in csv.DictReader(f)}


def guardar_fuente(**fila):
    datos = cargar_fuentes()
    datos[fila["recurso"]] = {k: fila.get(k, "") for k in CAMPOS}
    FUENTES.parent.mkdir(parents=True, exist_ok=True)
    with open(FUENTES, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        for fila in datos.values():
            w.writerow(fila)


def limpiar_part(carpeta):
    """Borra .part huérfanos de descargas interrumpidas."""
    carpeta = Path(carpeta)
    if carpeta.exists():
        for p in carpeta.rglob("*.part"):
            p.unlink()


def tam_dir(carpeta, patron="*"):
    arch = [p for p in Path(carpeta).rglob(patron) if p.is_file()]
    return len(arch), sum(p.stat().st_size for p in arch)


# ---------------------------------------------------------------- cinturón HF
def descargar_cinturon():
    limpiar_part(HF_DEST)
    api = f"https://huggingface.co/api/datasets/{HF_REPO}/revision/{HF_REV}"
    info = con_reintentos(lambda: json.load(abrir(api)))
    rutas = [s["rfilename"] for s in info["siblings"]
             if s["rfilename"].lower().endswith(".png")
             and s["rfilename"].split("/")[0] in ("seatbelt", "noseatbelt")]
    print(f"[cinturon] {len(rutas)} PNG en la revisión {HF_REV[:8]}")

    def tarea(ruta):
        url = (f"https://huggingface.co/datasets/{HF_REPO}/resolve/{HF_REV}/"
               + urllib.parse.quote(ruta))
        try:
            return ruta, bajar(url, HF_DEST / ruta)
        except Exception as e:  # noqa: BLE001
            return ruta, f"ERROR {e}"

    t0 = time.time()
    estados = {}
    with ThreadPoolExecutor(8) as ex:
        for i, (ruta, est) in enumerate(ex.map(tarea, rutas), 1):
            estados[ruta] = est
            if i % 250 == 0:
                print(f"[cinturon] {i}/{len(rutas)} ({time.time() - t0:.0f}s)")
    errores = [(r, e) for r, e in estados.items() if e.startswith("ERROR")]
    n, b = tam_dir(HF_DEST, "*.png")
    conteos_ok = True
    for clase, esperado in HF_ESPERADO.items():
        k = len(list((HF_DEST / clase).glob("*.png")))
        print(f"[cinturon] {clase}: {k} (esperado {esperado})")
        conteos_ok &= k == esperado
    if not conteos_ok:
        print("[cinturon] ERROR: conteos distintos de los esperados")
    print(f"[cinturon] total {n} PNG, {b} bytes, errores {len(errores)}, {time.time() - t0:.0f}s")
    for r, e in errores[:10]:
        print("   ", r, e)
    guardar_fuente(recurso="hf_c3rl_seatbelt-detection-v2",
                   url=f"https://huggingface.co/datasets/{HF_REPO}",
                   revision_sha=HF_REV, licencia="Apache-2.0", n_archivos=n, bytes=b)
    return not errores and conteos_ok


# ------------------------------------------------------------------- Mendeley
def extraer_seguro(zip_ruta, destino):
    destino = Path(destino).resolve()
    destino.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_ruta) as z:
        for m in z.infolist():
            objetivo = (destino / m.filename).resolve()
            if objetivo != destino and destino not in objetivo.parents:
                raise RuntimeError(f"miembro del zip fuera de la carpeta: {m.filename}")
        for m in z.infolist():
            objetivo = (destino / m.filename).resolve()
            if m.is_dir():
                objetivo.mkdir(parents=True, exist_ok=True)
            elif not (objetivo.exists() and objetivo.stat().st_size == m.file_size):
                objetivo.parent.mkdir(parents=True, exist_ok=True)
                with z.open(m) as o, open(objetivo, "wb") as f:
                    shutil.copyfileobj(o, f, 1 << 20)


def descargar_mendeley():
    t0 = time.time()
    limpiar_part(MENDELEY_DIR)
    if not (MENDELEY_ZIP.exists() and sha256(MENDELEY_ZIP) == MENDELEY_SHA):
        if MENDELEY_ZIP.exists():
            MENDELEY_ZIP.unlink()
        bajar(MENDELEY_URL, MENDELEY_ZIP, MENDELEY_BYTES)
    sha = sha256(MENDELEY_ZIP)
    ok = sha == MENDELEY_SHA
    print(f"[mendeley] sha256 {sha} -> {'OK' if ok else 'NO COINCIDE'} ({time.time() - t0:.0f}s)")
    if not ok:
        print("[mendeley] hash distinto: no se extrae.")
        return False
    extraer_seguro(MENDELEY_ZIP, MENDELEY_EXTRAIDO)
    n, b = tam_dir(MENDELEY_EXTRAIDO)
    print(f"[mendeley] extraído: {n} archivos, {b} bytes")
    guardar_fuente(recurso="mendeley_562zj8n7xf_driver_risk_behavior",
                   url="https://data.mendeley.com/datasets/562zj8n7xf",
                   revision_sha=sha, licencia="CC BY 4.0",
                   n_archivos=n, bytes=MENDELEY_ZIP.stat().st_size)
    return True


# ------------------------------------------------------------ real-check (GH)
def listar_github(prefijo):
    """Lista archivos de una carpeta del repo. API; si hay límite de tasa, la vista web JSON."""
    try:
        url = f"https://api.github.com/repos/{GH_REPO}/git/trees/{GH_REV}?recursive=1"
        arbol = con_reintentos(lambda: json.load(abrir(url)))
        return [t["path"] for t in arbol["tree"]
                if t["type"] == "blob" and t["path"].startswith(prefijo + "/")]
    except Exception as e:  # noqa: BLE001
        print(f"[real-check] API de GitHub no disponible ({e}); uso la vista web JSON")
    url = f"https://github.com/{GH_REPO}/tree/{GH_REV}/{prefijo}"
    d = con_reintentos(lambda: json.load(abrir(url, accept="application/json")))
    items = d["payload"]["codeViewTreeRoute"]["tree"]["items"]
    return [i["path"] for i in items if i["contentType"] == "file"]


def descargar_real_check():
    t0 = time.time()
    limpiar_part(GH_DEST)
    rutas = []
    for p in GH_PREFIJOS:
        r = listar_github(p)
        print(f"[real-check] {p}: {len(r)} archivos")
        rutas += r
    rutas.append("data/README.dataset.txt")

    def tarea(ruta):
        url = f"https://raw.githubusercontent.com/{GH_REPO}/{GH_REV}/" + urllib.parse.quote(ruta)
        try:
            return ruta, bajar(url, GH_DEST / Path(ruta).relative_to("data"))
        except Exception as e:  # noqa: BLE001
            return ruta, f"ERROR {e}"

    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(tarea, rutas))
    errores = [x for x in res if x[1].startswith("ERROR")]
    n, b = tam_dir(GH_DEST)
    conteos_ok = True
    for sub, esperado in GH_ESPERADO.items():
        k = len(list((GH_DEST / sub / "images").glob("*.jpg")))
        print(f"[real-check] {sub}/images: {k} jpg (esperado {esperado})")
        conteos_ok &= k == esperado
    if not conteos_ok:
        print("[real-check] ERROR: conteos distintos de los esperados")
    print(f"[real-check] total {n} archivos, {b} bytes, errores {len(errores)}, {time.time() - t0:.0f}s")
    for r, e in errores[:10]:
        print("   ", r, e)
    guardar_fuente(recurso="github_Junhwipark_yolov5-seat-belt_data",
                   url=f"https://github.com/{GH_REPO}",
                   revision_sha=GH_REV, licencia="CC BY 4.0 (dataset Roboflow aleema/seat-belt-detection); repo AGPL-3.0",
                   n_archivos=n, bytes=b)
    return not errores and conteos_ok


# --------------------------------------------------------------------- videos
def convertir_mp4():
    import cv2
    cap = cv2.VideoCapture(str(VIDEO_WEBM))
    if not cap.isOpened():
        raise RuntimeError("cv2 no pudo abrir el webm")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    tmp = VIDEO_MP4.with_name("tmp_" + VIDEO_MP4.name)
    tmp.unlink(missing_ok=True)
    out = cv2.VideoWriter(str(tmp), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    n = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        out.write(fr)
        n += 1
    cap.release()
    out.release()
    if n <= 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError("el webm no produjo fotogramas; no se escribe el mp4")
    os.replace(tmp, VIDEO_MP4)
    print(f"[videos] mp4 escrito: {n} fotogramas, {fps:.3f} fps, {w}x{h}")


def descargar_videos():
    t0 = time.time()
    limpiar_part(VIDEO_DIR)
    est = bajar(VIDEO_URL, VIDEO_WEBM)
    print(f"[videos] webm {est}: {VIDEO_WEBM.stat().st_size} bytes ({time.time() - t0:.0f}s)")
    if not VIDEO_MP4.exists():
        convertir_mp4()
    import cv2
    cap = cv2.VideoCapture(str(VIDEO_MP4))
    print(f"[videos] mp4 legible={cap.isOpened()} frames={int(cap.get(cv2.CAP_PROP_FRAME_COUNT))} "
          f"fps={cap.get(cv2.CAP_PROP_FPS):.3f}")
    cap.release()
    guardar_fuente(recurso="wikimedia_archie_shepp_interview_1978",
                   url=VIDEO_URL, revision_sha="etag bf72d36ac80089cb6f048a6d8118807d",
                   licencia="Dominio público", n_archivos=2,
                   bytes=VIDEO_WEBM.stat().st_size + VIDEO_MP4.stat().st_size)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--todo", action="store_true")
    ap.add_argument("--cinturon", action="store_true")
    ap.add_argument("--mendeley", action="store_true")
    ap.add_argument("--real-check", action="store_true")
    ap.add_argument("--videos", action="store_true")
    a = ap.parse_args()
    if not (a.todo or a.cinturon or a.mendeley or a.real_check or a.videos):
        ap.print_help()
        return 1
    pasos = [("videos", a.videos), ("real-check", a.real_check),
             ("mendeley", a.mendeley), ("cinturon", a.cinturon)]
    fn = {"cinturon": descargar_cinturon, "mendeley": descargar_mendeley,
          "real-check": descargar_real_check, "videos": descargar_videos}
    fallos = []
    for nombre, activo in pasos:
        if a.todo or activo:
            t0 = time.time()
            try:
                if not fn[nombre]():
                    fallos.append(nombre)
            except Exception as e:  # noqa: BLE001
                print(f"[{nombre}] ERROR: {e}")
                fallos.append(nombre)
            print(f"[{nombre}] tiempo {time.time() - t0:.1f}s")
    if fallos:
        print("Con fallos:", ", ".join(fallos))
        return 1
    print("Listo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
