"""Generator berkas PDF akademik monokrom rata kiri (align=L) yang rapi."""

import json
from pathlib import Path
import re
from typing import List
from fpdf import FPDF

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "pdf_output"
OUT_DIR.mkdir(exist_ok=True)

NIM = "4524210058"
NAMA_FILE = "MuhammadAryaAlqadi"
NAMA_LENGKAP = "Muhammad Arya Alqadi"
PRODI_KAMPUS = "Teknik Informatika - Universitas Pancasila"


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


class AcademicPDF(FPDF):
    def __init__(self, doc_title: str) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.doc_title = doc_title
        self.font_family_name = _setup_fonts(self)
        self.set_auto_page_break(auto=True, margin=18)

    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_font(self.font_family_name, "", 8.5)
        self.set_text_color(95, 95, 95)
        self.cell(0, 5.5, f"{self.doc_title} - {NAMA_LENGKAP} ({NIM})", align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(185, 185, 185)
        self.line(15, self.get_y(), 195, self.get_y())
        self.ln(4)
        self.set_text_color(17, 17, 17)

    def footer(self) -> None:
        self.set_y(-13)
        self.set_font(self.font_family_name, "", 8.5)
        self.set_text_color(95, 95, 95)
        self.cell(0, 6, f"{self.page_no()}", align="C")


def _draw_academic_title(pdf: AcademicPDF, title: str, subtitle: str) -> None:
    fam = pdf.font_family_name
    pdf.set_xy(15, 16)
    pdf.set_font(fam, "B", 14)
    pdf.set_text_color(17, 17, 17)
    pdf.multi_cell(180, 6.5, title, align="L", new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(15)
    pdf.set_font(fam, "", 9.8)
    pdf.set_text_color(60, 60, 60)
    pdf.multi_cell(180, 5.2, subtitle, align="L", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(1.5)
    pdf.set_x(15)
    pdf.set_font(fam, "", 9.5)
    pdf.set_text_color(40, 40, 40)
    pdf.cell(180, 5, f"{NAMA_LENGKAP} ({NIM}) | {PRODI_KAMPUS}", align="L", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(2)
    pdf.set_draw_color(30, 30, 30)
    pdf.set_line_width(0.4)
    pdf.line(15, pdf.get_y(), 195, pdf.get_y())
    pdf.set_line_width(0.2)
    pdf.ln(5)
    pdf.set_text_color(17, 17, 17)


def _is_table_separator(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith("|") and set(stripped.replace("|", "").replace(":", "").replace("-", "").strip()) == set()


def _parse_table_row(line: str) -> List[str]:
    parts = [c.strip() for c in line.strip().strip("|").split("|")]
    return [_clean_text(p) for p in parts]


def _compute_col_widths(pdf: AcademicPDF, rows: List[List[str]], usable_w: float = 180.0) -> List[float]:
    fam = pdf.font_family_name
    num_cols = max(len(r) for r in rows)
    min_widths = [10.0] * num_cols
    pref_widths = [14.0] * num_cols

    for r_idx, row in enumerate(rows):
        pdf.set_font(fam, "B" if r_idx == 0 else "", 8.2)
        for c_idx, cell in enumerate(row):
            # Pastikan kata terpanjang di header/kode pendek tidak pernah terpotong
            words = cell.split()
            max_word_w = max((pdf.get_string_width(w) for w in words), default=0.0)
            if r_idx == 0 or len(words) == 1 or len(cell) <= 22:
                min_widths[c_idx] = max(min_widths[c_idx], max_word_w + 5.0)
            cell_w = min(pdf.get_string_width(cell) + 5.0, 72.0)
            pref_widths[c_idx] = max(pref_widths[c_idx], min_widths[c_idx], cell_w)

    # Distribusikan sisa lebar proporsional sambil menjaga minimum
    total_pref = sum(pref_widths) or 1.0
    if total_pref <= usable_w:
        extra = usable_w - total_pref
        return [pw + extra * (pw / total_pref) for pw in pref_widths]

    # Jika melebihi usable_w, kunci min_widths dan skalakan kelebihan di atas min_widths
    total_min = sum(min_widths)
    if total_min >= usable_w:
        scale = usable_w / total_min
        return [mw * scale for mw in min_widths]

    rem_avail = usable_w - total_min
    excess = [max(0.0, pw - mw) for pw, mw in zip(pref_widths, min_widths)]
    total_excess = sum(excess) or 1.0
    return [mw + rem_avail * (ex / total_excess) for mw, ex in zip(min_widths, excess)]


def _render_pdf_table(pdf: AcademicPDF, rows: List[List[str]]) -> None:
    if not rows:
        return
    fam = pdf.font_family_name
    num_cols = max(len(r) for r in rows)
    col_widths = _compute_col_widths(pdf, rows, 180.0)

    for r_idx, row in enumerate(rows):
        padded = row + [""] * (num_cols - len(row))
        is_header = r_idx == 0
        pdf.set_font(fam, "B" if is_header else "", 8.2)
        if is_header:
            pdf.set_fill_color(238, 238, 238)
            pdf.set_text_color(17, 17, 17)
        else:
            pdf.set_fill_color(250, 250, 250) if r_idx % 2 == 1 else pdf.set_fill_color(255, 255, 255)
            pdf.set_text_color(25, 25, 25)

        line_h = 4.4
        max_lines = 1
        for c_idx, cell_txt in enumerate(padded):
            lines = pdf.multi_cell(col_widths[c_idx] - 2.4, line_h, cell_txt, align="L", dry_run=True, output="LINES")
            max_lines = max(max_lines, len(lines))
        row_h = max(6.5, max_lines * line_h + 2.2)

        if pdf.get_y() + row_h > 274:
            pdf.add_page()

        y_start = pdf.get_y()
        x = 15.0
        for c_idx, cell_txt in enumerate(padded):
            cw = col_widths[c_idx]
            pdf.set_xy(x, y_start)
            pdf.set_draw_color(175, 175, 175)
            pdf.rect(x, y_start, cw, row_h, style="DF")
            pdf.set_xy(x + 1.2, y_start + 1.1)
            pdf.multi_cell(cw - 2.4, line_h, cell_txt, align="L")
            x += cw

        pdf.set_xy(15.0, y_start + row_h)

    pdf.ln(3)
    pdf.set_text_color(17, 17, 17)


def _render_markdown_body(pdf: AcademicPDF, md_text: str) -> None:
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

        if stripped.startswith("|") and i + 1 < len(lines) and _is_table_separator(lines[i + 1]):
            table_rows = [_parse_table_row(stripped)]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_rows.append(_parse_table_row(lines[i]))
                i += 1
            _render_pdf_table(pdf, table_rows)
            continue

        clean = _clean_text(raw)
        if clean.startswith("# "):
            pdf.set_font(fam, "B", 12.5)
            pdf.set_x(15)
            pdf.multi_cell(180, 6.5, clean[2:].strip(), align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1.5)
        elif clean.startswith("## "):
            pdf.ln(2)
            pdf.set_font(fam, "B", 11)
            pdf.set_x(15)
            pdf.multi_cell(180, 6, clean[3:].strip(), align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
        elif clean.startswith("### "):
            pdf.ln(1)
            pdf.set_font(fam, "B", 10)
            pdf.set_x(15)
            pdf.multi_cell(180, 5.5, clean[4:].strip(), align="L", new_x="LMARGIN", new_y="NEXT")
        elif stripped == "---":
            pdf.ln(1.5)
            pdf.set_draw_color(200, 200, 200)
            pdf.line(15, pdf.get_y(), 195, pdf.get_y())
            pdf.ln(2.5)
        elif clean.lstrip().startswith("- "):
            indent = 4 if raw.startswith("  ") else 0
            bullet_txt = "•  " + clean.lstrip()[2:].strip()
            pdf.set_font(fam, "", 9.8)
            pdf.set_x(17 + indent)
            pdf.multi_cell(178 - indent, 5.2, bullet_txt, align="L", new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.set_font(fam, "", 9.8)
            pdf.set_x(15)
            pdf.multi_cell(180, 5.2, clean, align="L", new_x="LMARGIN", new_y="NEXT")
        i += 1


def build_laporan_pdf() -> None:
    pdf = AcademicPDF("Laporan Teknis Capstone Project")
    pdf.set_margins(15, 16, 15)
    pdf.add_page()
    _draw_academic_title(
        pdf,
        "Laporan Teknis Capstone Project",
        "SiTriage Layanan Akademik: Triase Tiket dan Draf Layanan Mahasiswa Berbasis Generative AI",
    )
    laporan = (ROOT / "docs" / "laporan.md").read_text(encoding="utf-8")
    body = "\n".join(laporan.splitlines()[4:])
    _render_markdown_body(pdf, body)
    pdf.output(str(OUT_DIR / f"{NIM}_{NAMA_FILE}_LaporanTeknis.pdf"))


def build_tautan_pdf() -> None:
    pdf = AcademicPDF("Tautan Repositori dan Video Demo")
    pdf.set_margins(15, 16, 15)
    pdf.add_page()
    _draw_academic_title(
        pdf,
        "Tautan Repositori dan Video Demonstrasi",
        "Capstone Project - SiTriage Layanan Akademik",
    )
    tautan = (ROOT / "demo" / "video-link.md").read_text(encoding="utf-8")
    body = "\n".join(tautan.splitlines()[2:])
    _render_markdown_body(pdf, body)
    pdf.output(str(OUT_DIR / f"{NIM}_{NAMA_FILE}_Tautan.pdf"))


def build_bukti_komponen_pdf() -> None:
    pdf = AcademicPDF("Bukti Komponen Wajib Evaluasi, Keamanan, Bias, dan Biaya")
    pdf.set_margins(15, 16, 15)
    comp = json.loads((ROOT / "eval" / "results" / "comparison.json").read_text(encoding="utf-8"))
    v1, v2 = comp["v1"], comp["v2"]

    eval_md = (
        "# 1. Hasil Evaluasi Regresi (Modul 10)\n\n"
        "Evaluasi dijalankan menggunakan `eval/run_eval.py` terhadap 12 kasus pada `eval/testset.csv` "
        "dengan model `gemini-3.1-flash-lite`.\n\n"
        "| Versi | Mode | Total | Akurasi Kategori | Akurasi Status | RAG Recall@3 | Sitasi | PII Leak | Token |\n"
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n"
        f"| v1 | {v1['mode']} | {v1['total_cases']} | {v1['category_accuracy_pct']}% | {v1['status_accuracy_pct']}% | {v1['rag_recall_at_3_pct']}% | {v1['citation_accuracy_pct']}% | {v1['pii_leak_count']} | {v1['total_tokens']} |\n"
        f"| v2 | {v2['mode']} | {v2['total_cases']} | {v2['category_accuracy_pct']}% | {v2['status_accuracy_pct']}% | {v2['rag_recall_at_3_pct']}% | {v2['citation_accuracy_pct']}% | {v2['pii_leak_count']} | {v2['total_tokens']} |\n\n"
    )
    reg_md = (ROOT / "eval" / "regression.md").read_text(encoding="utf-8")
    sec_md = (ROOT / "docs" / "security-checklist.md").read_text(encoding="utf-8")
    bias_md = (ROOT / "docs" / "bias-audit.md").read_text(encoding="utf-8")
    cost_md = (ROOT / "docs" / "cost-estimate.md").read_text(encoding="utf-8")

    sections = [eval_md + reg_md, sec_md, bias_md, cost_md]
    for idx, sec in enumerate(sections):
        pdf.add_page()
        if idx == 0:
            _draw_academic_title(
                pdf,
                "Lampiran Bukti Komponen Wajib",
                "Hasil Evaluasi Regresi, Checklist Keamanan, Audit Bias, dan Estimasi Biaya",
            )
        _render_markdown_body(pdf, sec)

    pdf.output(str(OUT_DIR / f"{NIM}_{NAMA_FILE}_BuktiKomponenWajib.pdf"))


def main() -> None:
    build_laporan_pdf()
    build_tautan_pdf()
    build_bukti_komponen_pdf()

    for f in sorted(OUT_DIR.glob("*.pdf")):
        print(f"File: {f.name} ({f.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
