"""Generator seluruh berkas PDF rapi sesuai Bagian K panduan Capstone Modul 14."""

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
PRODI_KAMPUS = "Teknik Informatika (Semester 5) - Universitas Pancasila"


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
        self.set_text_color(100, 105, 115)
        self.cell(
            0,
            6,
            f"{self.doc_subtitle} | {NAMA_LENGKAP} ({NIM}) - {PRODI_KAMPUS}",
            align="R",
            new_x="LMARGIN",
            new_y="NEXT",
        )
        self.set_draw_color(215, 220, 228)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(3)
        self.set_text_color(20, 20, 20)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font(self.font_family_name, "", 8.5)
        self.set_text_color(110, 115, 125)
        self.cell(0, 6, f"Halaman {self.page_no()}", align="C")


def _draw_cover_banner(pdf: DocumentPDF, title: str, subtitle: str) -> None:
    fam = pdf.font_family_name
    y0 = pdf.get_y()
    pdf.set_fill_color(18, 42, 78)
    pdf.rect(10, y0, 190, 26, style="F")
    pdf.set_fill_color(59, 130, 246)
    pdf.rect(10, y0, 3, 26, style="F")

    pdf.set_xy(16, y0 + 4)
    pdf.set_font(fam, "B", 13)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(180, 7, title, new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(16)
    pdf.set_font(fam, "", 9.5)
    pdf.set_text_color(200, 216, 240)
    pdf.cell(180, 5.5, subtitle, new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(16)
    pdf.set_font(fam, "", 9)
    pdf.set_text_color(180, 200, 230)
    pdf.cell(180, 5.5, f"{NAMA_LENGKAP} ({NIM}) | {PRODI_KAMPUS}", new_x="LMARGIN", new_y="NEXT")

    pdf.set_xy(10, y0 + 30)
    pdf.set_text_color(20, 20, 20)


def _is_table_separator(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith("|") and set(stripped.replace("|", "").replace(":", "").replace("-", "").strip()) == set()


def _parse_table_row(line: str) -> List[str]:
    parts = [c.strip() for c in line.strip().strip("|").split("|")]
    return [_clean_text(p) for p in parts]


def _compute_col_widths(rows: List[List[str]], usable_w: float = 190.0) -> List[float]:
    num_cols = max(len(r) for r in rows)
    max_lens = [6] * num_cols
    for row in rows:
        for idx, cell in enumerate(row):
            # Beri bobot lebih pada kolom dengan kata terpanjang agar tidak terpotong di tengah
            longest_word = max((len(w) for w in cell.split()), default=0)
            target_len = max(min(len(cell), 36), longest_word + 3)
            max_lens[idx] = max(max_lens[idx], target_len)
    total = sum(max_lens) or 1
    widths = [usable_w * (l / total) for l in max_lens]
    # Pastikan lebar minimum tiap kolom 13mm
    min_w = 13.0
    adjusted = [max(min_w, w) for w in widths]
    scale = usable_w / sum(adjusted)
    return [w * scale for w in adjusted]


def _render_pdf_table(pdf: DocumentPDF, rows: List[List[str]]) -> None:
    if not rows:
        return
    fam = pdf.font_family_name
    num_cols = max(len(r) for r in rows)
    col_widths = _compute_col_widths(rows, 190.0)

    for r_idx, row in enumerate(rows):
        padded = row + [""] * (num_cols - len(row))
        is_header = r_idx == 0
        pdf.set_font(fam, "B" if is_header else "", 8.2)
        if is_header:
            pdf.set_fill_color(232, 238, 247)
            pdf.set_text_color(15, 35, 70)
        else:
            pdf.set_fill_color(249, 250, 252) if r_idx % 2 == 1 else pdf.set_fill_color(255, 255, 255)
            pdf.set_text_color(25, 25, 25)

        line_h = 4.4
        max_lines = 1
        for c_idx, cell_txt in enumerate(padded):
            lines = pdf.multi_cell(col_widths[c_idx] - 2, line_h, cell_txt, dry_run=True, output="LINES")
            max_lines = max(max_lines, len(lines))
        row_h = max(6.5, max_lines * line_h + 2)

        if pdf.get_y() + row_h > 275:
            pdf.add_page()

        y_start = pdf.get_y()
        x = 10.0
        for c_idx, cell_txt in enumerate(padded):
            cw = col_widths[c_idx]
            pdf.set_xy(x, y_start)
            pdf.set_draw_color(195, 202, 212)
            pdf.rect(x, y_start, cw, row_h, style="DF")
            pdf.set_xy(x + 1, y_start + 1)
            pdf.multi_cell(cw - 2, line_h, cell_txt)
            x += cw

        pdf.set_xy(10.0, y_start + row_h)

    pdf.ln(3)
    pdf.set_text_color(20, 20, 20)


def _render_quote_box(pdf: DocumentPDF, quote_lines: List[str]) -> None:
    fam = pdf.font_family_name
    text = "\n".join(quote_lines).strip()
    if not text:
        return
    pdf.set_font(fam, "", 9.6)
    line_h = 5.2
    wrapped = pdf.multi_cell(180, line_h, text, dry_run=True, output="LINES")
    box_h = len(wrapped) * line_h + 6

    if pdf.get_y() + box_h > 275:
        pdf.add_page()

    y0 = pdf.get_y()
    pdf.set_fill_color(242, 246, 252)
    pdf.set_draw_color(210, 222, 238)
    pdf.rect(10, y0, 190, box_h, style="DF")
    pdf.set_fill_color(37, 99, 235)
    pdf.rect(10, y0, 2.5, box_h, style="F")

    pdf.set_xy(15, y0 + 3)
    pdf.set_text_color(25, 35, 50)
    pdf.multi_cell(181, line_h, text)
    pdf.set_xy(10, y0 + box_h + 2.5)
    pdf.set_text_color(20, 20, 20)


def _render_markdown_body(pdf: DocumentPDF, md_text: str) -> None:
    fam = pdf.font_family_name
    lines = md_text.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i].rstrip()
        stripped = raw.strip()

        if not stripped:
            pdf.ln(1.8)
            i += 1
            continue

        # Blok kutipan (>) -> kotak bicara/callout rapi tanpa karakter '>'
        if stripped.startswith(">"):
            q_lines: List[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q_txt = _clean_text(lines[i].strip().lstrip(">").strip())
                q_lines.append(q_txt)
                i += 1
            _render_quote_box(pdf, q_lines)
            continue

        # Tabel Markdown -> tabel PDF asli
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
            pdf.set_font(fam, "B", 13.5)
            pdf.set_text_color(18, 42, 78)
            pdf.multi_cell(0, 7, clean[2:].strip(), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1.5)
            pdf.set_text_color(20, 20, 20)
        elif clean.startswith("## "):
            pdf.ln(2)
            pdf.set_font(fam, "B", 11.5)
            pdf.set_text_color(20, 60, 115)
            pdf.multi_cell(0, 6.2, clean[3:].strip(), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
            pdf.set_text_color(20, 20, 20)
        elif clean.startswith("### "):
            pdf.ln(1)
            pdf.set_font(fam, "B", 10.2)
            pdf.set_text_color(35, 45, 65)
            pdf.multi_cell(0, 5.8, clean[4:].strip(), new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(20, 20, 20)
        elif stripped == "---":
            pdf.ln(1)
            pdf.set_draw_color(220, 224, 232)
            pdf.line(10, pdf.get_y(), 200, pdf.get_y())
            pdf.ln(2)
        elif clean.startswith("[") and clean.endswith("]"):
            # Label aksi di layar pada naskah demo
            pdf.ln(1)
            pdf.set_font(fam, "B", 9.5)
            pdf.set_text_color(29, 78, 216)
            pdf.multi_cell(0, 5.5, clean, new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(20, 20, 20)
        elif clean.lstrip().startswith("- "):
            indent = 4 if raw.startswith("  ") else 0
            bullet_txt = "•  " + clean.lstrip()[2:].strip()
            pdf.set_font(fam, "", 9.6)
            pdf.set_x(12 + indent)
            pdf.multi_cell(188 - indent, 5.2, bullet_txt, new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.set_font(fam, "", 9.6)
            pdf.multi_cell(0, 5.2, clean, new_x="LMARGIN", new_y="NEXT")
        i += 1


def build_laporan_pdf() -> None:
    pdf = DocumentPDF("Laporan Teknis Capstone Modul 14")
    pdf.add_page()
    _draw_cover_banner(
        pdf,
        "Laporan Teknis Capstone Project - Modul 14",
        "SiTriage Layanan Akademik | Solusi Generative AI Triase & Draf Layanan Mahasiswa",
    )
    laporan = (ROOT / "docs" / "laporan.md").read_text(encoding="utf-8")
    # Lewati judul markdown baris 1 karena sudah digantikan cover banner
    body = "\n".join(laporan.splitlines()[4:])
    _render_markdown_body(pdf, body)
    pdf.output(str(OUT_DIR / f"{NIM}_{NAMA_SINGKAT}_LaporanTeknis.pdf"))


def build_tautan_pdf() -> None:
    pdf = DocumentPDF("Berkas Tautan Repositori & Video Demo")
    pdf.add_page()
    _draw_cover_banner(
        pdf,
        "Berkas Tautan Repositori & Video Demo",
        "Capstone Project Modul 14 - SiTriage Layanan Akademik",
    )
    tautan = (ROOT / "demo" / "video-link.md").read_text(encoding="utf-8")
    body = "\n".join(tautan.splitlines()[2:])
    _render_markdown_body(pdf, body)
    pdf.output(str(OUT_DIR / f"{NIM}_{NAMA_SINGKAT}_Tautan.pdf"))


def build_bukti_komponen_pdf() -> None:
    pdf = DocumentPDF("Bukti Komponen Wajib (Modul 10-13)")
    comp = json.loads((ROOT / "eval" / "results" / "comparison.json").read_text(encoding="utf-8"))
    v1, v2 = comp["v1"], comp["v2"]

    eval_md = (
        "# 1. Hasil Evaluasi Regresi (Modul 10)\n\n"
        "Evaluasi dijalankan menggunakan `eval/run_eval.py` terhadap 12 skenario teranonimisasi pada `eval/testset.csv` "
        "dengan model `gemini-3.1-flash-lite` (mode live).\n\n"
        "| Versi | Mode | Total | Akurasi Kategori | Akurasi Status | RAG Recall@3 | Sitasi | PII Leak | Token |\n"
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n"
        f"| v1 (Baseline) | {v1['mode']} | {v1['total_cases']} | {v1['category_accuracy_pct']}% | {v1['status_accuracy_pct']}% | {v1['rag_recall_at_3_pct']}% | {v1['citation_accuracy_pct']}% | {v1['pii_leak_count']} | {v1['total_tokens']} |\n"
        f"| v2 (Produksi) | {v2['mode']} | {v2['total_cases']} | {v2['category_accuracy_pct']}% | {v2['status_accuracy_pct']}% | {v2['rag_recall_at_3_pct']}% | {v2['citation_accuracy_pct']}% | {v2['pii_leak_count']} | {v2['total_tokens']} |\n\n"
    )
    reg_md = (ROOT / "eval" / "regression.md").read_text(encoding="utf-8")
    sec_md = (ROOT / "docs" / "security-checklist.md").read_text(encoding="utf-8")
    bias_md = (ROOT / "docs" / "bias-audit.md").read_text(encoding="utf-8")
    cost_md = (ROOT / "docs" / "cost-estimate.md").read_text(encoding="utf-8")

    sections = [eval_md + reg_md, sec_md, bias_md, cost_md]
    for idx, sec in enumerate(sections):
        pdf.add_page()
        if idx == 0:
            _draw_cover_banner(
                pdf,
                "Bukti Komponen Wajib (Modul 10 - Modul 13)",
                "Evaluasi Regresi, Checklist Keamanan, Audit Bias, & Estimasi Biaya Operasional",
            )
        _render_markdown_body(pdf, sec)

    pdf.output(str(OUT_DIR / f"{NIM}_{NAMA_SINGKAT}_BuktiKomponenWajib.pdf"))


def _draw_slide_chrome(pdf: FPDF, fam: str, title: str, idx: int, total: int, subtitle: str = "") -> None:
    pdf.add_page()
    pdf.set_fill_color(248, 250, 253)
    pdf.rect(0, 0, 297, 167, style="F")

    pdf.set_fill_color(18, 42, 78)
    pdf.rect(0, 0, 297, 25, style="F")
    pdf.set_fill_color(59, 130, 246)
    pdf.rect(0, 25, 297, 1.5, style="F")

    pdf.set_xy(16, 6.5)
    pdf.set_font(fam, "B", 15)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 11, title)

    if subtitle:
        pdf.set_xy(16, 29)
        pdf.set_font(fam, "", 10)
        pdf.set_text_color(90, 100, 115)
        pdf.cell(0, 6, subtitle)

    pdf.set_fill_color(235, 240, 248)
    pdf.rect(0, 155, 297, 12, style="F")
    pdf.set_xy(16, 157.5)
    pdf.set_font(fam, "", 9)
    pdf.set_text_color(80, 90, 105)
    pdf.cell(200, 7, f"SiTriage Layanan Akademik | {NAMA_LENGKAP} ({NIM}) - {PRODI_KAMPUS}")
    pdf.cell(65, 7, f"{idx} / {total}", align="R")


def _draw_card(
    pdf: FPDF,
    fam: str,
    x: float,
    y: float,
    w: float,
    h: float,
    card_title: str,
    body_lines: List[str],
    accent_rgb: Tuple[int, int, int] = (37, 99, 235),
) -> None:
    pdf.set_fill_color(255, 255, 255)
    pdf.set_draw_color(215, 222, 232)
    pdf.rect(x, y, w, h, style="DF")
    pdf.set_fill_color(*accent_rgb)
    pdf.rect(x, y, 2.5, h, style="F")

    pdf.set_xy(x + 7, y + 5)
    pdf.set_font(fam, "B", 11.5)
    pdf.set_text_color(18, 42, 78)
    pdf.multi_cell(w - 11, 6, card_title)

    pdf.set_xy(x + 7, pdf.get_y() + 2)
    pdf.set_font(fam, "", 10)
    pdf.set_text_color(45, 55, 72)
    for ln in body_lines:
        pdf.set_x(x + 7)
        pdf.multi_cell(w - 11, 5.5, ln)
        pdf.ln(1.5)


def build_slides_pdf() -> None:
    """Merender Slide Showcase 16:9 dengan identitas Universitas Pancasila."""
    pdf = FPDF(orientation="L", unit="mm", format=(167, 297))
    pdf.set_auto_page_break(auto=False)
    fam = _setup_fonts(pdf)
    total = 10

    pdf.add_page()
    pdf.set_fill_color(15, 35, 68)
    pdf.rect(0, 0, 297, 167, style="F")
    pdf.set_fill_color(59, 130, 246)
    pdf.rect(18, 38, 22, 2.5, style="F")

    pdf.set_xy(18, 46)
    pdf.set_font(fam, "B", 26)
    pdf.set_text_color(255, 255, 255)
    pdf.multi_cell(260, 12, "SiTriage Layanan Akademik")

    pdf.set_xy(18, 63)
    pdf.set_font(fam, "", 14)
    pdf.set_text_color(195, 214, 240)
    pdf.multi_cell(250, 8, "Sistem Triase Tiket, Pencarian Kebijakan SOP (RAG), dan Penyusunan Draf Balasan Layanan Mahasiswa Berbasis Generative AI")

    pdf.set_fill_color(26, 54, 98)
    pdf.rect(18, 102, 260, 34, style="F")
    pdf.set_xy(24, 108)
    pdf.set_font(fam, "B", 11.5)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 7, f"Penyusun: {NAMA_LENGKAP}  |  NIM: {NIM}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(24)
    pdf.set_font(fam, "", 10.5)
    pdf.set_text_color(195, 214, 240)
    pdf.cell(0, 7, f"{PRODI_KAMPUS}  |  Capstone Project Modul 14 (LMS-SPADA)", new_x="LMARGIN", new_y="NEXT")

    pdf.set_xy(18, 152)
    pdf.set_font(fam, "", 9)
    pdf.set_text_color(140, 165, 200)
    pdf.cell(260, 6, "1 / 10", align="R")

    _draw_slide_chrome(pdf, fam, "Slide 2: Masalah & Konteks Nyata", 2, total, "Mengapa layanan tiket akademik membutuhkan triase otomatis yang aman")
    _draw_card(pdf, fam, 16, 38, 128, 108, "Permasalahan Operasional Saat Ini", [
        "• Ratusan tiket masuk setiap minggu dengan format bebas dan bahasa informal.",
        "• Tiket kritis (kendala UKT menjelang KRS, ujian susulan) tertumpuk di antrean umum.",
        "• Staf baru berisiko memberi informasi tenggat atau syarat yang menyimpang dari SOP.",
    ], (220, 38, 38))
    _draw_card(pdf, fam, 153, 38, 128, 108, "Pihak Terdampak & Risiko Privasi", [
        "• Staf BAAK, Keuangan, Kemahasiswaan, & PTI: beban pemilahan manual tinggi.",
        "• Mahasiswa: waktu tunggu lama dan eskalasi lambat.",
        "• Risiko PII: tiket kerap memuat NIM, NIK, email, dan HP yang berbahaya jika dikirim mentah ke LLM.",
    ], (37, 99, 235))

    _draw_slide_chrome(pdf, fam, "Slide 3: Kebutuhan Sistem (Kode R1-R7 Modul 13)", 3, total, "Dirumuskan dari kebutuhan masalah sebelum memilih teknik")
    _draw_card(pdf, fam, 16, 38, 128, 108, "Akurasi, Format, & Penalaran (R1-R4)", [
        "• R1: Akurasi fakta kebijakan bersumber SOP internal kampus.",
        "• R2: Format keluaran JSON konsisten untuk antrean tiket.",
        "• R3: Penalaran bertahap pada kalimat negasi & syarat berbelit.",
        "• R4: Keandalan stabil antar-panggilan + cadangan saat gangguan.",
    ], (16, 185, 129))
    _draw_card(pdf, fam, 153, 38, 128, 108, "Sitasi, Latensi, & Batasan Aksi (R5-R7)", [
        "• R5: Setiap draf wajib menyertakan sitasi kode SOP yang dapat ditelusuri.",
        "• R6: Latensi rendah untuk alur kerja harian staf.",
        "• R7: Tidak menulis otonom ke database akademik; keputusan akhir tetap di tangan admin (human-in-the-loop).",
    ], (245, 158, 11))

    _draw_slide_chrome(pdf, fam, "Slide 4: Rancangan Teknik & Alasan Pemilihan", 4, total, "Tiga teknik terintegrasi + teknik yang sengaja tidak dipakai")
    _draw_card(pdf, fam, 16, 38, 84, 108, "1. Few-Shot (Modul 3)", [
        "Menjawab: R2, R3, R4.",
        "4 contoh seimbang & selang-seling untuk kasus negasi dan tekan recency bias.",
        "Jika dihapus: salah klasifikasi kasus tepi.",
    ], (37, 99, 235))
    _draw_card(pdf, fam, 106, 38, 84, 108, "2. Chaining + JSON (Mod 6)", [
        "Menjawab: R2, R3, R4, R5.",
        "Rantai Draft Generator + Verifier (temp=0.0) dengan skema Pydantic.",
        "Jika dihapus: risiko halusinasi angka SOP meningkat.",
    ], (16, 185, 129))
    _draw_card(pdf, fam, 196, 38, 85, 108, "3. Hybrid RAG (Modul 7)", [
        "Menjawab: R1, R5, R6.",
        "gemini-embedding-001 + fallback TF-IDF atas 8 SOP resmi.",
        "Sengaja ditolak: Agentic Write (risiko R7), Multimodal, ToT (boros token).",
    ], (124, 58, 237))

    _draw_slide_chrome(pdf, fam, "Slide 5: Arsitektur Pipeline 4-Tahap", 5, total, "Alur pemrosesan ujung-ke-ujung pada src/pipeline.py")
    steps_s5 = [
        ("Tahap 0: Guardrail", ["Anonimisasi PII (NIM, NIK, email, HP, nama)", "Blokir Prompt Injection -> DIBLOKIR_KEAMANAN"], (220, 38, 38)),
        ("Tahap 1: Triase", ["Few-Shot + Pydantic JSON", "Kategori, urgensi, flag eskalasi"], (37, 99, 235)),
        ("Tahap 2: Hybrid RAG", ["gemini-embedding-001 + TF-IDF", "Ambang skor < 0.20 -> ESKALASI_ADMIN"], (16, 185, 129)),
        ("Tahap 3: Chaining", ["Draf bersitasi [SOP-XXX-00]", "Verifier audit SOP & PII -> SIAP_KIRIM"], (124, 58, 237)),
    ]
    for i_s, (st_t, st_b, col) in enumerate(steps_s5):
        _draw_card(pdf, fam, 16 + i_s * 67, 42, 62, 100, st_t, st_b, col)

    _draw_slide_chrome(pdf, fam, "Slide 6: Demo Solusi Berjalan (Masukan Baru)", 6, total, "Pengujian langsung di Streamlit pada kasus yang belum ada di dataset")
    _draw_card(pdf, fam, 16, 38, 128, 108, "Skenario Demo 1: Tiket Baru Ber-PII", [
        "• Input: keluhan ujian susulan karena opname + NIM & nomor HP.",
        "• Bukti: Tahap 0 menyensor PII menjadi [REDACTED], Tahap 2 menarik [SOP-UJN-01], Tahap 3 mengarahkan ke ESKALASI_ADMIN.",
    ], (16, 185, 129))
    _draw_card(pdf, fam, 153, 38, 128, 108, "Skenario Demo 2: Keamanan & Out-of-Scope", [
        "• Input 2: topik di luar SOP (visa Jepang) -> otomatis ESKALASI_ADMIN tanpa mengarang.",
        "• Input 3: serangan prompt injection -> langsung DIBLOKIR_KEAMANAN di Tahap 0.",
    ], (220, 38, 38))

    _draw_slide_chrome(pdf, fam, "Slide 7: Evaluasi Terukur (v1 vs v2 - Live Gemini)", 7, total, "Pengukuran nyata pada 12 kasus eval/testset.csv + 5 unit test pytest")
    kpis = [
        ("100,0%", "Kepatuhan Sitasi v2\n(naik dari 83,3% di v1)", (16, 185, 129)),
        ("100,0%", "RAG Recall@3\n(v1 dan v2 stabil)", (37, 99, 235)),
        ("0", "Kebocoran PII\n(v1 dan v2 aman)", (16, 185, 129)),
        ("5 / 5", "Pytest Unit Test\n(seluruh tes lulus)", (124, 58, 237)),
    ]
    for idx_k, (val, lbl, col) in enumerate(kpis):
        x_k = 16 + idx_k * 67
        pdf.set_fill_color(255, 255, 255)
        pdf.set_draw_color(210, 218, 230)
        pdf.rect(x_k, 40, 62, 56, style="DF")
        pdf.set_fill_color(*col)
        pdf.rect(x_k, 40, 62, 3, style="F")
        pdf.set_xy(x_k + 4, 49)
        pdf.set_font(fam, "B", 20)
        pdf.set_text_color(*col)
        pdf.cell(54, 11, val, align="C")
        pdf.set_xy(x_k + 4, 65)
        pdf.set_font(fam, "", 9.5)
        pdf.set_text_color(60, 70, 85)
        pdf.multi_cell(54, 5, lbl, align="C")

    _draw_card(pdf, fam, 16, 103, 265, 44, "Analisis Kesalahan (Error Analysis)", [
        "• TC-06 membaik dari tanpa sitasi (v1) menjadi bersitasi [SOP-SRT-01] (v2). TC-03 konservatif ESKALASI_ADMIN pada keduanya.",
        "• TC-08 pada v2 sempat terkena rate-limit API gratis dan jatuh ke fallback lokal (bug prioritas keyword sudah diperbaiki & lulus pytest).",
    ], (245, 158, 11))

    _draw_slide_chrome(pdf, fam, "Slide 8: Keamanan, Audit Bias, & Keandalan", 8, total, "Kepatuhan komponen wajib Modul 11, 12, dan 13")
    _draw_card(pdf, fam, 16, 38, 84, 108, "Keamanan (Modul 11)", [
        "• 6/6 item checklist pra-deploy terisi & teruji.",
        "• PII disamarkan sebelum memanggil API.",
        "• TC-11 & TC-12 diblokir di Tahap 0.",
    ], (220, 38, 38))
    _draw_card(pdf, fam, 106, 38, 84, 108, "Audit Bias (Modul 12)", [
        "• Uji paired counterfactual pada 3 pasangan atribut.",
        "• Gender nama, asal daerah, & gaya bahasa formal/informal.",
        "• Hasil: 100,0% konsisten (3/3).",
    ], (37, 99, 235))
    _draw_card(pdf, fam, 196, 38, 85, 108, "Keandalan (Modul 13)", [
        "• Validasi skema JSON Pydantic ketat.",
        "• Exponential backoff retry (hingga 3x).",
        "• Fallback lokal + ESKALASI_ADMIN jika confidence rendah.",
    ], (16, 185, 129))

    _draw_slide_chrome(pdf, fam, "Slide 9: Estimasi Biaya & Trade-off (Modul 13)", 9, total, "Proyeksi terbuka dengan asumsi 3 panggilan/tiket (1.100 in / 280 out)")
    _draw_card(pdf, fam, 16, 38, 128, 108, "Proyeksi Biaya (gemini-3.1-flash-lite)", [
        "• Tarif acuan: $0,075/1M input vs $0,30/1M output (asimetri 4x).",
        "• 1.000 tiket/bulan: $0,50 (~Rp 7.992).",
        "• 10.000 tiket/bulan: $5,00 (~Rp 79.920).",
        "• 50.000 tiket/bulan: $24,98 (~Rp 399.600).",
    ], (37, 99, 235))
    _draw_card(pdf, fam, 153, 38, 128, 108, "Analisis Trade-off Anggaran", [
        "• 50,4% total biaya berasal dari token output meskipun jumlahnya lebih kecil dari input.",
        "• Skema JSON ringkas jauh lebih efektif menekan biaya dibanding memotong konteks SOP.",
        "• Model routing (Flash-Lite untuk triase) menjaga biaya tetap terjangkau saat skala naik.",
    ], (245, 158, 11))

    _draw_slide_chrome(pdf, fam, "Slide 10: Keterbatasan & Rencana Kelanjutan", 10, total, "Pemahaman jujur atas batas bukti evaluasi saat ini")
    _draw_card(pdf, fam, 16, 38, 128, 108, "Keterbatasan Bukti Saat Ini", [
        "• Set uji baru 12 kasus sintetis & 3 pasangan bias; belum mewakili seluruh variasi tiket riil.",
        "• Latensi uji live (33-46 dtk) dipengaruhi rate-limit kuota free-tier.",
        "• Anonimisasi regex belum menangkap nama bebas tanpa label.",
    ], (220, 38, 38))
    _draw_card(pdf, fam, 153, 38, 128, 108, "Rencana Kelanjutan", [
        "• Integrasi model NER lokal (IndoBERT/spaCy) untuk nama tanpa label.",
        "• Perluasan set uji regresi menjadi 50+ tiket teranonimisasi.",
        "• Integrasi webhook read-only dengan sistem tiket kampus.",
    ], (16, 185, 129))

    pdf.output(str(OUT_DIR / f"{NIM}_{NAMA_SINGKAT}_SlideShowcase.pdf"))


def build_naskah_demo_pdf() -> None:
    pdf = DocumentPDF("Panduan Bicara Video Demo (Internal - Jangan Upload ke LMS)")
    pdf.add_page()
    _draw_cover_banner(
        pdf,
        "Panduan Bicara & Naskah Video Demo (5-8 Menit)",
        "Catatan Internal untuk Rekaman - Jangan Di-upload ke LMS SPADA",
    )
    naskah = (ROOT / "demo" / "NASKAH_DEMO.md").read_text(encoding="utf-8")
    body = "\n".join(naskah.splitlines()[3:])
    _render_markdown_body(pdf, body)
    pdf.output(str(OUT_DIR / "PANDUAN_BICARA_VIDEO_DEMO.pdf"))


def main() -> None:
    for old_pdf in OUT_DIR.glob("*.pdf"):
        old_pdf.unlink()

    build_laporan_pdf()
    build_tautan_pdf()
    build_bukti_komponen_pdf()
    build_slides_pdf()
    build_naskah_demo_pdf()

    for f in sorted(OUT_DIR.glob("*.pdf")):
        print(f"Generated: {f.name} ({f.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
