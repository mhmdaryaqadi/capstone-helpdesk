# SiTriage Layanan Akademik — Capstone Project Modul 14

Sistem triase tiket, pencarian kebijakan SOP berbasis RAG, dan penyusunan draf balasan layanan akademik mahasiswa menggunakan **Google Gemini API (`gemini-3.1-flash-lite` & `gemini-embedding-001`)**.

## Struktur Repositori
```text
capstone-helpdesk-genai/
├── README.md
├── requirements.txt
├── app.py                     # Antarmuka Streamlit (4 tab operasional & evaluasi)
├── prompts/
│   ├── v1/                    # Baseline zero-shot (triage, draft, verifier)
│   ├── v2/                    # Produksi: few-shot seimbang + aturan sitasi & audit
│   ├── CHANGELOG.md           # Riwayat perubahan antar versi prompt
│   └── registry.py
├── src/
│   ├── schemas.py             # Skema Pydantic (TriageResult, DraftResult, VerificationResult)
│   ├── security.py            # Anonimisasi PII & deteksi prompt injection
│   ├── rag.py                 # Hybrid RAG (Gemini Embeddings + fallback TF-IDF)
│   ├── llm_client.py          # Wrapper google-genai + retry eksponensial
│   ├── pipeline.py            # Orkestrator pipeline 4-tahap
│   └── cost_calculator.py     # Simulasi biaya bulanan & asimetri token input/output
├── data/
│   └── sop_knowledge_base.json
├── eval/
│   ├── testset.csv            # 12 kasus uji teranonimisasi
│   ├── run_eval.py            # Evaluasi perbandingan v1 vs v2
│   ├── run_bias_audit.py      # Audit bias counterfactual lintas atribut
│   ├── regression.md          # Kasus wajib tetap benar & catatan temuan
│   └── results/               # Hasil pengukuran JSON (v1, v2, comparison, bias_audit)
├── tests/
│   └── test_core.py           # 5 unit test deterministik (pytest)
├── docs/
│   ├── laporan.md             # Laporan teknis 9 bagian
│   ├── security-checklist.md  # Checklist pra-deploy Modul 11
│   ├── bias-audit.md          # Dokumentasi audit bias Modul 12
│   ├── cost-estimate.md       # Perkiraan biaya & keandalan Modul 13
│   └── SLIDE_PRESENTASI.md    # Materi slide showcase
└── demo/
    └── video-link.md          # Tautan & naskah demo 5-8 menit
```

## Cara Menjalankan dari Nol (Uji Keterulangan)
Prasyarat: Python 3.10+ terpasang di sistem.

1. **Masuk ke folder proyek dan buat virtual environment:**
   ```powershell
   cd capstone-helpdesk-genai
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r requirements.txt
   ```
2. **Konfigurasi API Key:**
   Salin `.env.example` menjadi `.env`, lalu isi `GEMINI_API_KEY=<kunci_ai_studio_anda>`.
   *(Catatan: Tanpa API key, aplikasi dan seluruh unit test tetap dapat berjalan menggunakan mode fallback lokal.)*
3. **Jalankan Unit Test (harus 5/5 passed):**
   ```powershell
   .\.venv\Scripts\pytest.exe -v
   ```
4. **Jalankan Evaluasi Regresi (`v1` vs `v2`) & Audit Bias:**
   ```powershell
   .\.venv\Scripts\python.exe eval/run_eval.py
   .\.venv\Scripts\python.exe eval/run_bias_audit.py
   ```
5. **Jalankan Aplikasi Web (Streamlit):**
   ```powershell
   .\.venv\Scripts\streamlit.exe run app.py
   ```
   Buka URL lokal yang muncul di terminal (biasanya `http://localhost:8501`).
