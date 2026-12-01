"""Generator 4 berkas PDF rapi sesuai Bagian K panduan Capstone Modul 14.

Fitur:
- Merender tabel Markdown menjadi tabel PDF asli (bukan teks pipa mentah).
- Merender Slide Showcase dalam format landscape 16:9 yang terstruktur per slide.
- Menambahkan header, footer nomor halaman, dan penamaan NIM_NamaSingkat_JenisBerkas.pdf.
"""

import json
from pathlib import Path
import re
from typing import List, Tuple
from fpdf import FPDF

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "pdf_output"
OUT_DIR.mkdir(exist_ok=True)

NIM = "4524210058"
NAMA_SINGKAT = "AryaAlqadi"
NAMA_LENGKAP = "Muhammad Arya Alqadi"


def _clean_text(text: str) -> str:
    text = text.replace("\\$", "$")
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*", r"\1", text)
    text = text.replace("`", "")
    replacements = {
        "—": "-",
        "–": "-",
        "→": "->",
        "“": '"',
        "”": '"',
        "’": "'",
        "≥": ">=",
        "≤": "<=",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text


def _setup_fonts(pdf: FPDF) -> str:
    font_path = Path("C:/Windows/Fonts/arial.ttf")
    bold_path = Path("C:/Windows/Fonts/arialbd.ttf")
    if font_path.exists() and bold_path.exists():
        pdf.add_font("ArialUni", "", str(font_path))
        pdf.add_font("ArialUni", "B", str(bold_path))
        return "ArialUni"
    return "Helvetica"


class DocumentPDF(FPDF):
    def __init__(self, doc_subtitle: str) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.doc_subtitle = doc_subtitle
        self.font_family_name = _setup_fonts(self)
        self.set_auto_page_break(auto=True, margin=16)

    def header(self) -> None:
        self.set_font(self.font_family_name, "", 8.5)
        self.set_text_color(100, 100, 100)
        self.cell(0, 6, f"{self.doc_subtitle} | {NAMA_LENGKAP} ({NIM})", align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(210, 210, 210)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(3)
        self.set_text_color(20, 20, 20)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font(self.font_family_name, "", 8.5)
        self.set_text_color(110, 110, 110)
        self.cell(0, 6, f"Halaman {self.page_no()}", align="C")


def _is_table_separator(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith("|") and set(stripped.replace("|", "").replace(":", "").replace("-", "").strip()) == set()


def _parse_table_row(line: str) -> List[str]:
    parts = [c.strip() for c in line.strip().strip("|").split("|")]
    return [_clean_text(p) for p in parts]


def _render_pdf_table(pdf: DocumentPDF, rows: List[List[str]]) -> None:
    if not rows:
        return
    fam = pdf.font_family_name
    num_cols = max(len(r) for r in rows)
    usable_w = 190.0
    col_w = usable_w / num_cols

    for r_idx, row in enumerate(rows):
        padded = row + [""] * (num_cols - len(row))
        is_header = r_idx == 0
        pdf.set_font(fam, "B" if is_header else "", 8.5)
        if is_header:
            pdf.set_fill_color(232, 238, 247)
            pdf.set_text_color(15, 35, 70)
        else:
            pdf.set_fill_color(250, 250, 250) if r_idx % 2 == 1 else pdf.set_fill_color(255, 255, 255)
            pdf.set_text_color(25, 25, 25)

        # Hitung tinggi baris maksimum agar sel sejajar rapi
        line_h = 4.5
        max_lines = 1
        for cell_txt in padded:
            lines = pdf.multi_cell(col_w - 2, line_h, cell_txt, dry_run=True, output="LINES")
            max_lines = max(max_lines, len(lines))
        row_h = max(6.5, max_lines * line_h + 2)

        if pdf.get_y() + row_h > 275:
            pdf.add_page()

        y_start = pdf.get_y()
        x_start = 10.0
        for c_idx, cell_txt in enumerate(padded):
            x = x_start + c_idx * col_w
            pdf.set_xy(x, y_start)
            pdf.set_draw_color(190, 195, 205)
            pdf.rect(x, y_start, col_w, row_h, style="DF")
            pdf.set_xy(x + 1, y_start + 1)
            pdf.multi_cell(col_w - 2, line_h, cell_txt)

        pdf.set_xy(10.0, y_start + row_h)

    pdf.ln(3)
    pdf.set_text_color(20, 20, 20)


def _render_markdown_body(pdf: DocumentPDF, md_text: str) -> None:
    fam = pdf.font_family_name
    lines = md_text.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i].rstrip()
        stripped = raw.strip()

        if not stripped:
            pdf.ln(2)
            i += 1
            continue

        # Deteksi tabel Markdown
        if stripped.startswith("|") and i + 1 < len(lines) and _is_table_separator(lines[i + 1]):
            table_rows = [_parse_table_row(stripped)]
            i += 2  # lewati header dan separator
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_rows.append(_parse_table_row(lines[i]))
                i += 1
            _render_pdf_table(pdf, table_rows)
            continue

        clean = _clean_text(raw)
        if clean.startswith("# "):
            pdf.set_font(fam, "B", 14)
            pdf.set_text_color(15, 45, 90)
            pdf.multi_cell(0, 7, clean[2:].strip(), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
            pdf.set_text_color(20, 20, 20)
        elif clean.startswith("## "):
            pdf.ln(2)
            pdf.set_font(fam, "B", 11.5)
            pdf.set_text_color(20, 60, 110)
            pdf.multi_cell(0, 6.5, clean[3:].strip(), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
            pdf.set_text_color(20, 20, 20)
        elif clean.startswith("### "):
            pdf.ln(1)
            pdf.set_font(fam, "B", 10.5)
            pdf.multi_cell(0, 6, clean[4:].strip(), new_x="LMARGIN", new_y="NEXT")
        elif stripped == "---":
            pdf.ln(1)
            pdf.set_draw_color(220, 220, 220)
            pdf.line(10, pdf.get_y(), 200, pdf.get_y())
            pdf.ln(2)
        else:
            pdf.set_font(fam, "", 9.8)
            pdf.multi_cell(0, 5.2, clean, new_x="LMARGIN", new_y="NEXT")
        i += 1


def build_laporan_pdf() -> None:
    pdf = DocumentPDF("Laporan Teknis Capstone Modul 14")
    pdf.add_page()
    laporan = (ROOT / "docs" / "laporan.md").read_text(encoding="utf-8")
    _render_markdown_body(pdf, laporan)
    pdf.output(str(OUT_DIR / f"{NIM}_{NAMA_SINGKAT}_LaporanTeknis.pdf"))


def build_tautan_pdf() -> None:
    pdf = DocumentPDF("Berkas Tautan Repositori & Video Demo")
    pdf.add_page()
    tautan = (ROOT / "demo" / "video-link.md").read_text(encoding="utf-8")
    _render_markdown_body(pdf, tautan)
    pdf.output(str(OUT_DIR / f"{NIM}_{NAMA_SINGKAT}_Tautan.pdf"))


def build_bukti_komponen_pdf() -> None:
    pdf = DocumentPDF("Bukti Komponen Wajib (Modul 10-13)")
    comp = json.loads((ROOT / "eval" / "results" / "comparison.json").read_text(encoding="utf-8"))
    v1, v2 = comp["v1"], comp["v2"]

    eval_md = (
        "# 1. Hasil Evaluasi Regresi (Modul 10)\n\n"
        "Evaluasi dijalankan menggunakan `eval/run_eval.py` terhadap 12 skenario teranonimisasi pada `eval/testset.csv` "
        "dengan model `gemini-3.1-flash-lite` (mode live).\n\n"
        "| Versi | Mode | Total Kasus | Akurasi Kategori | Akurasi Status | RAG Recall@3 | Kepatuhan Sitasi | Kebocoran PII | Total Token |\n"
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n"
        f"| v1 (Baseline) | {v1['mode']} | {v1['total_cases']} | {v1['category_accuracy_pct']}% | {v1['status_accuracy_pct']}% | {v1['rag_recall_at_3_pct']}% | {v1['citation_accuracy_pct']}% | {v1['pii_leak_count']} | {v1['total_tokens']} |\n"
        f"| v2 (Produksi) | {v2['mode']} | {v2['total_cases']} | {v2['category_accuracy_pct']}% | {v2['status_accuracy_pct']}% | {v2['rag_recall_at_3_pct']}% | {v2['citation_accuracy_pct']}% | {v2['pii_leak_count']} | {v2['total_tokens']} |\n\n"
    )
    reg_md = (ROOT / "eval" / "regression.md").read_text(encoding="utf-8")
    sec_md = (ROOT / "docs" / "security-checklist.md").read_text(encoding="utf-8")
    bias_md = (ROOT / "docs" / "bias-audit.md").read_text(encoding="utf-8")
    cost_md = (ROOT / "docs" / "cost-estimate.md").read_text(encoding="utf-8")

    sections = [eval_md + reg_md, sec_md, bias_md, cost_md]
    for sec in sections:
        pdf.add_page()
        _render_markdown_body(pdf, sec)

    pdf.output(str(OUT_DIR / f"{NIM}_{NAMA_SINGKAT}_BuktiKomponenWajib.pdf"))


def build_slides_pdf() -> None:
    """Merender Slide Showcase dalam format landscape 16:9 (297x167 mm)."""
    pdf = FPDF(orientation="L", unit="mm", format=(167, 297))
    pdf.set_auto_page_break(auto=False)
    fam = _setup_fonts(pdf)

    slides_raw = (ROOT / "docs" / "SLIDE_PRESENTASI.md").read_text(encoding="utf-8")
    slide_blocks = [b.strip() for b in slides_raw.split("\n## Slide ") if b.strip()]
    # Elemen pertama adalah judul file "# Slide Showcase...", gabungkan atau lewati
    parsed_slides: List[Tuple[str, List[str]]] = []
    for block in slide_blocks:
        if block.startswith("# "):
            continue
        lines = block.splitlines()
        title = _clean_text("Slide " + lines[0].strip())
        bullets = [_clean_text(ln.strip()) for ln in lines[1:] if ln.strip()]
        parsed_slides.append((title, bullets))

    total = len(parsed_slides)
    for idx, (title, bullets) in enumerate(parsed_slides, start=1):
        pdf.add_page()
        # Header bar gelap profesional
        pdf.set_fill_color(18, 42, 78)
        pdf.rect(0, 0, 297, 24, style="F")
        pdf.set_xy(16, 7)
        pdf.set_font(fam, "B", 15)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 10, title)

        # Konten slide
        pdf.set_xy(18, 36)
        pdf.set_text_color(25, 25, 25)
        for b in bullets:
            is_bullet = b.startswith("- ")
            txt = ("•  " + b[2:]) if is_bullet else b
            pdf.set_font(fam, "", 12.5 if idx > 1 else 14)
            pdf.set_x(18)
            pdf.multi_cell(260, 8.5, txt, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)

        # Footer slide
        pdf.set_fill_color(242, 245, 250)
        pdf.rect(0, 155, 297, 12, style="F")
        pdf.set_xy(16, 157)
        pdf.set_font(fam, "", 9)
        pdf.set_text_color(90, 95, 105)
        pdf.cell(200, 7, f"SiTriage Layanan Akademik | {NAMA_LENGKAP} ({NIM})")
        pdf.cell(65, 7, f"{idx} / {total}", align="R")

    pdf.output(str(OUT_DIR / f"{NIM}_{NAMA_SINGKAT}_SlideShowcase.pdf"))


def main() -> None:
    # Bersihkan PDF lama agar hanya ada 4 PDF bernomor NIM yang rapi
    for old_pdf in OUT_DIR.glob("*.pdf"):
        old_pdf.unlink()

    build_laporan_pdf()
    build_tautan_pdf()
    build_bukti_komponen_pdf()
    build_slides_pdf()

    for f in sorted(OUT_DIR.glob("*.pdf")):
        print(f"Generated: {f.name} ({f.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
