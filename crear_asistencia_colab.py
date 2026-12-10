#@title Crear carpeta de evento + copia del Form de ASISTENCIA { display-mode: "form" }

#@markdown ### Datos del evento
#@markdown Marca para usar la fecha de HOY (desmarca para elegir otra fecha abajo):
usar_hoy = True  #@param {type:"boolean"}
fecha = ""  #@param {type:"date"}
tipo_actividad = "Talleres y Charlas"  #@param ["Talleres y Charlas", "Terrenos", "Talleres y Charlas Terceros"]
nombre_evento = ""  #@param {type:"string"}

# ---------------------------------------------------------------------------
# CONFIGURACIÓN FIJA (no se pregunta)
# ---------------------------------------------------------------------------
FORM_TIPO_ID = "PEGAR_ID_DEL_FORM_TIPO"         # Form tipo de asistencia (ID de /forms/d/<ID>/edit)
PROYECTO_GCP = "PEGAR_ID_DEL_PROYECTO_GCP"      # Proyecto de Google Cloud con Drive API y Forms API
# Logo para el centro del QR: ID (o link) de una imagen PNG/JPG guardada en Drive.
# Ej: https://drive.google.com/file/d/<ESTE_ID>/view   ("" = QR sin logo)
LOGO_ID = ""
# Documento Google TIPO con el QR (se copia y se cambian el título y el QR)
DOC_TIPO_ID = "PEGAR_ID_DEL_DOCUMENTO_TIPO"
# True = además guarda el QR suelto como imagen PNG en la carpeta del evento
GUARDAR_PNG = False

# ---------------------------------------------------------------------------
import re, io, subprocess, sys
from datetime import datetime
try:
    import qrcode
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "qrcode[pil]"], check=True)
    import qrcode
try:
    import docx
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "python-docx"], check=True)
    import docx
from docx.oxml.ns import qn
from PIL import Image
from IPython.display import display
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload
from google.colab import auth
import google.auth
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

try:
    creds
except NameError:
    auth.authenticate_user()
    creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/drive"])
# Drive y Forms usan TU proyecto (el de Colab es compartido y se satura)
drive = build("drive", "v3", credentials=creds.with_quota_project(PROYECTO_GCP))
# static_discovery=False: descarga la versión más nueva de la API (incluye publicar el Form)
forms = build("forms", "v1", credentials=creds.with_quota_project(PROYECTO_GCP),
              static_discovery=False)

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
         "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
FOLDER_MIME = "application/vnd.google-apps.folder"
LISTAR = dict(supportsAllDrives=True, includeItemsFromAllDrives=True,
              corpora="allDrives", fields="files(id, name, owners(emailAddress), driveId)")


class Detener(Exception):
    pass


def _q(t):
    return t.replace("\\", "\\\\").replace("'", "\\'")


def preguntar_si(msg):
    return input(f"{msg} (s/n): ").strip().lower() in ("s", "si", "sí", "y")


def elegir(nombre, opciones):
    """Si hay más de una carpeta con el mismo nombre, pide cuál usar."""
    if len(opciones) == 1:
        return opciones[0]["id"]
    print(f"\n⚠️ Hay {len(opciones)} carpetas llamadas '{nombre}':")
    for i, o in enumerate(opciones, 1):
        dueno = (o.get("owners") or [{}])[0].get("emailAddress", "unidad compartida")
        print(f"  {i}. https://drive.google.com/drive/folders/{o['id']}  (dueño: {dueno})")
    n = int(input("¿Cuál uso? número: ").strip())
    return opciones[n - 1]["id"]


def buscar_carpetas(nombre, padre_id=None):
    q = f"name = '{_q(nombre)}' and mimeType = '{FOLDER_MIME}' and trashed = false"
    if padre_id:
        q += f" and '{padre_id}' in parents"
    return drive.files().list(q=q, **LISTAR).execute(num_retries=5).get("files", [])


def crear_carpeta(nombre, padre_id):
    fid = drive.files().create(
        body={"name": nombre, "mimeType": FOLDER_MIME, "parents": [padre_id]},
        fields="id", supportsAllDrives=True).execute(num_retries=5)["id"]
    print(f"  + Creada:  {nombre}")
    return fid


def carpeta_estructura(nombre, padre_id):
    """Busca una carpeta de la estructura. Si no existe, PREGUNTA antes de crearla."""
    encontradas = buscar_carpetas(nombre, padre_id)
    if encontradas:
        print(f"  ✓ Existe:  {nombre}")
        return elegir(nombre, encontradas)
    print(f"  ✗ No se encontró: {nombre}")
    if preguntar_si(f"    ¿Crear la carpeta '{nombre}'?"):
        return crear_carpeta(nombre, padre_id)
    raise Detener(f"No se creó '{nombre}'. Revisa que el nombre en Drive sea exactamente ese.")


def reemplazar(texto, cambios):
    if not texto:
        return texto
    for viejo, nuevo in cambios:
        texto = texto.replace(viejo, nuevo)
    return texto


def cambios_desde_titulo(titulo_tipo, titulo_nuevo, fecha_nueva, evento_nuevo):
    cambios = [(titulo_tipo, titulo_nuevo)]
    m = re.match(r"^\s*(\d{1,2} \w+ \d{4})\s*-\s*(.+?)\s*$", titulo_tipo)
    if m:
        cambios += [(m.group(1), fecha_nueva), (m.group(2), evento_nuevo)]
    return [(v, n) for v, n in cambios if v and v != n]


def actualizar_contenido(form_id, cambios, titulo_nuevo):
    """Reemplaza el evento en título, descripción y preguntas del Form."""
    form = forms.forms().get(formId=form_id).execute(num_retries=5)
    reqs = []
    info = form.get("info", {})
    nueva_info = {"title": titulo_nuevo}
    mascara = ["title"]
    if "description" in info:
        d = reemplazar(info["description"], cambios)
        if d != info["description"]:
            nueva_info["description"] = d
            mascara.append("description")
    reqs.append({"updateFormInfo": {"info": nueva_info, "updateMask": ",".join(mascara)}})

    for i, item in enumerate(form.get("items", [])):
        nuevo_item, m = {"itemId": item["itemId"]}, []
        for campo in ("title", "description"):
            if campo in item:
                nuevo = reemplazar(item[campo], cambios)
                if nuevo != item[campo]:
                    nuevo_item[campo] = nuevo
                    m.append(campo)
        if m:
            reqs.append({"updateItem": {"item": nuevo_item, "location": {"index": i},
                                        "updateMask": ",".join(m)}})
    forms.forms().batchUpdate(formId=form_id, body={"requests": reqs}).execute(num_retries=5)
    return form.get("responderUri")


def publicar_form(form_id):
    """Publica el Form y lo deja aceptando respuestas."""
    forms.forms().setPublishSettings(formId=form_id, body={
        "publishSettings": {"publishState": {"isPublished": True, "isAcceptingResponses": True}},
        "updateMask": "*",
    }).execute(num_retries=5)


def descargar_logo(logo):
    m = re.search(r"/d/([A-Za-z0-9_-]+)", logo) or re.search(r"id=([A-Za-z0-9_-]+)", logo)
    logo_id = m.group(1) if m else logo.strip()
    buf = io.BytesIO()
    dl = MediaIoBaseDownload(buf, drive.files().get_media(fileId=logo_id, supportsAllDrives=True))
    hecho = False
    while not hecho:
        _, hecho = dl.next_chunk(num_retries=5)
    buf.seek(0)
    return Image.open(buf).convert("RGBA")


def generar_qr(url, logo=None, tam=1000):
    """QR con corrección de errores alta (H) para que siga leyéndose con el logo al centro."""
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=20, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")
    img = img.resize((tam, tam), Image.NEAREST)
    if logo is not None:
        lado = int(tam * 0.22)                       # logo ≈ 22% del QR (seguro con nivel H)
        logo = logo.copy()
        logo.thumbnail((lado, lado), Image.LANCZOS)
        pad = int(lado * 0.12)
        fondo = Image.new("RGBA", (logo.width + 2 * pad, logo.height + 2 * pad), "white")
        fondo.paste(logo, (pad, pad), logo)
        pos = ((tam - fondo.width) // 2, (tam - fondo.height) // 2)
        img.paste(fondo, pos, fondo)
    return img.convert("RGB")


def subir_png(img, nombre, carpeta_id):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    media = MediaIoBaseUpload(buf, mimetype="image/png", resumable=False)
    q = f"name = '{_q(nombre)}' and '{carpeta_id}' in parents and trashed = false"
    ya = drive.files().list(q=q, **LISTAR).execute(num_retries=5).get("files", [])
    if ya:
        return drive.files().update(fileId=ya[0]["id"], media_body=media, fields="id",
                                    supportsAllDrives=True).execute(num_retries=5)["id"]
    return drive.files().create(body={"name": nombre, "parents": [carpeta_id]}, media_body=media,
                                fields="id", supportsAllDrives=True).execute(num_retries=5)["id"]


PATRON_TITULO = re.compile(r"\d{1,2}\s+[A-Za-zÁÉÍÓÚáéíóúÑñ]+\s+\d{4}\s*-\s*.+")


def _reemplazar_en_parrafo(p, patron, nuevo):
    runs = p.runs
    completo = "".join(r.text for r in runs)
    m = patron.search(completo)
    if not m:
        return False
    ini, fin = m.span()
    pos, primero = 0, True
    for r in runs:
        t = r.text
        a, b = pos, pos + len(t)
        pos = b
        if b <= ini or a >= fin:
            continue
        s0, e0 = max(ini, a) - a, min(fin, b) - a
        if primero:
            r.text = t[:s0] + nuevo + t[e0:]
            primero = False
        else:
            r.text = t[:s0] + t[e0:]
    return True


def _parrafos(d):
    yield from d.paragraphs
    def tablas(ts):
        for t in ts:
            for fila in t.rows:
                for c in fila.cells:
                    yield from c.paragraphs
                    yield from tablas(c.tables)
    yield from tablas(d.tables)


def armar_docx(plantilla_bytes, titulo_nuevo, qr_img):
    """Reemplaza el título 'DD Mes AAAA - Evento' y las imágenes cuadradas (QR) del documento."""
    d = docx.Document(io.BytesIO(plantilla_bytes))
    n_txt = sum(_reemplazar_en_parrafo(p, PATRON_TITULO, titulo_nuevo) for p in _parrafos(d))
    buf = io.BytesIO(); qr_img.save(buf, format="PNG"); png = buf.getvalue()
    n_img, vistos = 0, set()
    for blip in d.element.body.iter(qn("a:blip")):
        rid = blip.get(qn("r:embed"))
        if not rid or rid in vistos:
            continue
        vistos.add(rid)
        parte = d.part.related_parts[rid]
        w, h = Image.open(io.BytesIO(parte.blob)).size
        if abs(w - h) <= 0.05 * max(w, h):          # solo imágenes cuadradas = el QR
            parte._blob = png
            n_img += 1
    out = io.BytesIO(); d.save(out)
    return out.getvalue(), n_txt, n_img


DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def descargar_doc_tipo(doc_id):
    """Descarga el Documento Google tipo convertido a Word (.docx)."""
    buf = io.BytesIO()
    dl = MediaIoBaseDownload(buf, drive.files().export_media(fileId=doc_id, mimeType=DOCX_MIME))
    hecho = False
    while not hecho:
        _, hecho = dl.next_chunk(num_retries=5)
    return buf.getvalue()


def crear_doc_qr(nombre, carpeta_id, titulo_nuevo, qr_img):
    """Crea (o deja el existente) el Documento Google con el QR en la carpeta del evento."""
    q = (f"name = '{_q(nombre)}' and '{carpeta_id}' in parents and trashed = false "
         f"and mimeType = 'application/vnd.google-apps.document'")
    ya = drive.files().list(q=q, **LISTAR).execute(num_retries=5).get("files", [])
    if ya:
        print(f"  ⚠️ El documento QR ya existía, no se duplica: {nombre}")
        return ya[0]["id"]
    datos, n_txt, n_img = armar_docx(descargar_doc_tipo(DOC_TIPO_ID), titulo_nuevo, qr_img)
    if n_img == 0:
        print("  ⚠️ No se encontró la imagen del QR en el documento tipo.")
    if n_txt == 0:
        print("  ⚠️ No se encontró el texto 'DD Mes AAAA - Evento' en el documento tipo.")
    media = MediaIoBaseUpload(io.BytesIO(datos), mimetype=DOCX_MIME, resumable=False)
    doc_id = drive.files().create(
        body={"name": nombre, "parents": [carpeta_id],
              "mimeType": "application/vnd.google-apps.document"},   # se convierte a Documento Google
        media_body=media, fields="id", supportsAllDrives=True).execute(num_retries=5)["id"]
    print(f"  + Documento QR creado: {nombre}  (título reemplazado {n_txt}x, QR reemplazado {n_img}x)")
    return doc_id


try:
    # --- Configuración --------------------------------------------------------
    for _n, _v in (("FORM_TIPO_ID", FORM_TIPO_ID), ("PROYECTO_GCP", PROYECTO_GCP),
                   ("DOC_TIPO_ID", DOC_TIPO_ID)):
        if not _v.strip() or _v.startswith("PEGAR_"):
            raise Detener(f"Completa {_n} en la sección CONFIGURACIÓN FIJA (ver README).")

    # --- Form tipo ------------------------------------------------------------
    try:
        titulo_tipo = forms.forms().get(formId=FORM_TIPO_ID).execute(num_retries=5).get("info", {}).get("title", "")
    except HttpError as e:
        raise Detener(f"No se pudo abrir el Form tipo ({FORM_TIPO_ID}): {e}")
    print("Form tipo:", titulo_tipo)

    # --- Nombres --------------------------------------------------------------
    from zoneinfo import ZoneInfo
    hoy = datetime.now(ZoneInfo("America/Santiago"))
    if usar_hoy:
        f = hoy
    elif str(fecha).strip():
        f = datetime.strptime(fecha, "%Y-%m-%d")
    else:
        raise Detener("Desmarcaste 'usar_hoy' pero no elegiste una fecha.")
    print("Fecha del evento:", f.strftime("%d-%m-%Y"))
    mes = MESES[f.month - 1]
    fecha_txt = f"{f.day:02d} {mes} {f.year}"
    nombre_evento = nombre_evento.strip()
    if not nombre_evento:
        raise Detener("Escribe el nombre del evento.")

    titulo_nuevo = f"{fecha_txt} - {nombre_evento}"
    n_anio = f"{f.year} Informes RM"
    n_mes = f"{f.month:02d} - {mes} {f.year}"
    n_act = f"{tipo_actividad} - {mes} {f.year}"
    n_evento = titulo_nuevo
    n_archivo = f"{fecha_txt} - Asistencia - {nombre_evento}"        # nombre del Form en Drive
    n_doc_qr = f"{fecha_txt} - Asistencia QR - {nombre_evento}"      # nombre del documento con QR

    # --- Estructura (busca en Mi unidad, Compartido conmigo y unidades compartidas)
    print("\nCarpetas:")
    anios = buscar_carpetas(n_anio)
    if not anios:
        raise Detener(f"No se encontró la carpeta '{n_anio}' en ningún Drive al que tenga acceso "
                      "esta cuenta. Verifica que esté compartida con esta cuenta (como Editor) "
                      "y que el nombre sea exactamente ese.")
    print(f"  ✓ Existe:  {n_anio}")
    id_anio = elegir(n_anio, anios)
    id_mes = carpeta_estructura(n_mes, id_anio)
    id_act = carpeta_estructura(n_act, id_mes)

    # --- Carpeta del evento (se crea si no existe) -----------------------------
    ev = buscar_carpetas(n_evento, id_act)
    if ev:
        print(f"  ✓ Existe:  {n_evento}")
        id_evento = elegir(n_evento, ev)
    else:
        id_evento = crear_carpeta(n_evento, id_act)

    # --- Copia del Form -------------------------------------------------------
    q = f"name = '{_q(n_archivo)}' and '{id_evento}' in parents and trashed = false"
    existentes = drive.files().list(q=q, **LISTAR).execute(num_retries=5).get("files", [])
    if existentes:
        form_id = existentes[0]["id"]
        print(f"\n⚠️ El Form ya existía, no se duplica: {n_archivo}")
    else:
        form_id = drive.files().copy(
            fileId=FORM_TIPO_ID, body={"name": n_archivo, "parents": [id_evento]},
            fields="id", supportsAllDrives=True).execute(num_retries=5)["id"]
        print(f"\n  + Archivo creado: {n_archivo}")

    # --- Reemplazar el evento dentro del Form ---------------------------------
    cambios = cambios_desde_titulo(titulo_tipo, titulo_nuevo, fecha_txt, nombre_evento)
    link = actualizar_contenido(form_id, cambios, titulo_nuevo)
    print("  ✓ Texto reemplazado dentro del Form:")
    for v, n in cambios:
        print(f"      '{v}'  →  '{n}'")

    # --- Publicar el Form ----------------------------------------------------
    try:
        publicar_form(form_id)
        print("  ✓ Form publicado y aceptando respuestas")
    except HttpError as e:
        print("  ⚠️ No se pudo publicar automáticamente; en el Form presiona 'Publicar'.",
              getattr(e, "reason", e))
    link = forms.forms().get(formId=form_id).execute(num_retries=5).get("responderUri", link)

    # --- QR con logo ----------------------------------------------------------
    logo = None
    if LOGO_ID.strip():
        try:
            logo = descargar_logo(LOGO_ID)
        except Exception as e:
            print("  ⚠️ No se pudo leer el logo, el QR se genera sin logo:", e)
    qr_img = generar_qr(link, logo)
    if GUARDAR_PNG:
        n_qr = f"{n_doc_qr}.png"
        subir_png(qr_img, n_qr, id_evento)
        print(f"  + QR guardado como imagen: {n_qr}")

    # --- Documento con el QR --------------------------------------------------
    doc_qr_id = crear_doc_qr(n_doc_qr, id_evento, titulo_nuevo, qr_img)

    print("\n✅ Listo")
    print("  Carpeta evento :", f"https://drive.google.com/drive/folders/{id_evento}")
    print("  Editar Form    :", f"https://docs.google.com/forms/d/{form_id}/edit")
    print("  Link asistentes:", link)
    print("  Documento QR   :", f"https://docs.google.com/document/d/{doc_qr_id}/edit")
    display(qr_img.resize((350, 350)))

except Detener as e:
    print(f"\n❌ {e}")
