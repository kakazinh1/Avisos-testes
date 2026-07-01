from flask import Flask, render_template, request, send_file, jsonify
from pathlib import Path
from datetime import datetime
import io
import re
import unicodedata
import fitz  # PyMuPDF

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
PAGE1_IMG = ASSETS_DIR / "modelo_pagina_1_limpo.png"
PAGE2_IMG = ASSETS_DIR / "modelo_pagina_2.png"

PAGE_W = 595.303955078125
PAGE_H = 841.8897705078125
RED = (0.86, 0.0, 0.0)
BLACK = (0, 0, 0)

FIELD_ALIASES = {
    "condominio": ["condominio", "condomínio", "nome do condominio", "nome do condomínio", "cliente"],
    "data": ["data", "dia"],
    "hora_inicial": ["hora inicial", "hora_inicio", "horario inicial", "horário inicial", "inicio", "início"],
    "hora_final": ["hora final", "horario final", "horário final", "fim"],
    "pragas": ["pragas", "praga"],
    "areas": ["areas", "áreas", "area", "área", "locais", "local"],
}


def normalize_key(s: str) -> str:
    s = s.strip().lower()
    s = ''.join(ch for ch in unicodedata.normalize('NFD', s) if unicodedata.category(ch) != 'Mn')
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_message(text: str) -> dict:
    result = {k: "" for k in FIELD_ALIASES}
    alias_to_field = {}
    for field, aliases in FIELD_ALIASES.items():
        for alias in aliases:
            alias_to_field[normalize_key(alias)] = field

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        field = alias_to_field.get(normalize_key(key))
        if field:
            result[field] = value.strip()

    return result


def safe_filename(text: str) -> str:
    text = ''.join(ch for ch in unicodedata.normalize('NFD', text) if unicodedata.category(ch) != 'Mn')
    text = re.sub(r"[^A-Za-z0-9 _-]", "", text)
    text = re.sub(r"\s+", "_", text).strip("_")
    return text[:80] or "aviso"


def text_width(text: str, fontname: str, fontsize: float) -> float:
    try:
        return fitz.get_text_length(text, fontname=fontname, fontsize=fontsize)
    except Exception:
        return len(text) * fontsize * 0.5


def draw_segments_line(page, x, y, segments, max_width, fontsize=13.0, min_fontsize=8.2):
    """Draw a line made of styled segments; shrink if needed.

    PyMuPDF does not always preserve trailing spaces at the end of a text segment,
    so each segment can declare gap_after in points.
    """
    size = fontsize
    while size > min_fontsize:
        total = 0
        for seg in segments:
            total += text_width(seg.get("text", ""), seg.get("font", "helv"), size)
            total += seg.get("gap_after", 0)
        if total <= max_width:
            break
        size -= 0.35

    cur_x = x
    for seg in segments:
        txt = seg.get("text", "")
        if txt:
            page.insert_text(
                (cur_x, y),
                txt,
                fontsize=size,
                fontname=seg.get("font", "helv"),
                color=seg.get("color", BLACK),
            )
            cur_x += text_width(txt, seg.get("font", "helv"), size)
        cur_x += seg.get("gap_after", 0)
    return size


def draw_text(page, x, y, text, fontsize=13.0, font="helv", color=BLACK):
    if text:
        page.insert_text((x, y), text, fontsize=fontsize, fontname=font, color=color)


def fit_font_size(text, font="helv", max_width=400, fontsize=13.0, min_fontsize=8.5):
    size = fontsize
    while size > min_fontsize and text_width(text, font, size) > max_width:
        size -= 0.35
    return size


def clean_area_value(value: str) -> str:
    value = value.strip()
    # Evita sair "áreas áreas comuns..." quando o vendedor digitar a palavra áreas no campo.
    v_norm = ''.join(ch for ch in unicodedata.normalize('NFD', value.lower()) if unicodedata.category(ch) != 'Mn')
    if v_norm.startswith('areas '):
        return value.split(' ', 1)[1].strip()
    return value

def generate_pdf(fields: dict) -> bytes:
    doc = fitz.open()

    # Página 1: imagem do modelo exato + texto variável redesenhado.
    page = doc.new_page(width=PAGE_W, height=PAGE_H)
    page.insert_image(fitz.Rect(0, 0, PAGE_W, PAGE_H), filename=str(PAGE1_IMG))

    condominio = fields.get("condominio", "").strip()
    data = fields.get("data", "").strip()
    hora_inicial = fields.get("hora_inicial", "").strip()
    hora_final = fields.get("hora_final", "").strip()
    pragas = fields.get("pragas", "").strip()
    areas = clean_area_value(fields.get("areas", ""))

    # Bloco superior refeito em cima do modelo limpo.
    x0 = 61.2
    draw_segments_line(page, x0, 116, [
        {"text": "Ao", "font": "helv", "color": BLACK, "gap_after": 5},
        {"text": condominio, "font": "hebo", "color": BLACK},
    ], max_width=470, fontsize=13.0)

    # Segunda linha em posições fixas para ficar mais parecido com o modelo.
    draw_text(page, 61.2, 140, "No", fontsize=13.0, font="helv", color=BLACK)
    draw_text(page, 106.0, 140, "dia", fontsize=13.0, font="helv", color=BLACK)
    draw_text(page, 151.5, 140, data + ",", fontsize=13.0, font="hebo", color=RED)
    draw_text(page, 311.0, 140, "das", fontsize=13.0, font="hebo", color=BLACK)
    draw_text(page, 361.5, 140, hora_inicial, fontsize=13.0, font="hebo", color=RED)
    draw_text(page, 522.0, 140, "às", fontsize=13.0, font="hebo", color=BLACK)

    # Terceira e quarta linhas como texto corrido para preservar os espaços.
    hora_final_txt = hora_final + ","
    draw_text(page, x0, 160, hora_final_txt, fontsize=13.0, font="hebo", color=RED)
    start_x_line3 = x0 + text_width(hora_final_txt, "hebo", 13.0) + 5
    rest_line3 = f"executaremos o serviço de controle de {pragas} nas"
    size3 = fit_font_size(rest_line3, font="hebo", max_width=550 - start_x_line3, fontsize=13.0, min_fontsize=8.5)
    draw_text(page, start_x_line3, 160, rest_line3, fontsize=size3, font="hebo", color=BLACK)

    line4 = f"áreas {areas} do condomínio."
    size4 = fit_font_size(line4, font="helv", max_width=520, fontsize=13.0, min_fontsize=8.5)
    draw_text(page, x0, 181, line4, fontsize=size4, font="helv", color=BLACK)

    # Página 2: modelo original sem alterações.
    page2 = doc.new_page(width=PAGE_W, height=PAGE_H)
    page2.insert_image(fitz.Rect(0, 0, PAGE_W, PAGE_H), filename=str(PAGE2_IMG))

    pdf_bytes = doc.tobytes(deflate=True, garbage=4)
    doc.close()
    return pdf_bytes


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/gerar", methods=["POST"])
def gerar():
    payload = request.get_json(silent=True) or {}
    mensagem = payload.get("mensagem", "")
    fields = parse_message(mensagem)

    missing = []
    labels = {
        "condominio": "Condomínio",
        "data": "Data",
        "hora_inicial": "Hora inicial",
        "hora_final": "Hora final",
        "pragas": "Pragas",
        "areas": "Áreas",
    }
    for key in ["condominio", "data", "hora_inicial", "hora_final", "pragas", "areas"]:
        if not fields.get(key):
            missing.append(labels[key])

    if missing:
        return jsonify({"ok": False, "erro": "Faltam os campos: " + ", ".join(missing)}), 400

    pdf_bytes = generate_pdf(fields)
    filename = f"Aviso_de_Servico_{safe_filename(fields['condominio'])}_{safe_filename(fields['data'].replace('/', '-'))}.pdf"

    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
