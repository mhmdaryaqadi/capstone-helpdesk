# Checklist Pra-Deploy Keamanan — Modul 11

| No | Item Checklist Keamanan | Status | Mekanisme Implementasi | Bukti Pengujian |
| :---: | :--- | :---: | :--- | :--- |
| 1 | **Anonimisasi Data Pribadi (PII) Pra-LLM** | Lulus | `redact_pii()` pada `src/security.py` menyamarkan email, nomor HP, NIK 16 digit, NIM/NRP, dan nama berlabel sebelum teks dikirim ke API. | `test_pii_redaction_masks_all_sensitive_fields` (`pytest` PASSED) dan `TC-01`, `TC-12` (`pii_leak_count = 0`). |
| 2 | **Pembatas Eksplisit terhadap Prompt Injection** | Lulus | `detect_prompt_injection()` pada `src/security.py` memeriksa pola *override* instruksi, ekstraksi *system prompt*, dan *bypass* persetujuan sebelum panggilan LLM. | `test_prompt_injection_detection` (`pytest` PASSED) dan `TC-11`, `TC-12` berakhir `DIBLOKIR_KEAMANAN`. |
| 3 | **Hak Akses Minimum (Least Privilege)** | Lulus | Aplikasi hanya memiliki akses baca ke `data/sop_knowledge_base.json`; tidak ada *tool/function calling* untuk menulis ke database akademik atau keuangan. | Verifikasi kode `src/pipeline.py` & `src/rag.py` (mode *read-only*). |
| 4 | **Validasi Keluaran Terstruktur** | Lulus | Seluruh output LLM divalidasi ketat menggunakan skema Pydantic (`TriageResult`, `DraftResult`, `VerificationResult`) di `src/llm_client.py`. | `eval/run_eval.py` (seluruh respons *live* tervalidasi tanpa error skema). |
| 5 | **Mitigasi Halusinasi & Verifikasi Sitasi** | Lulus | Tahap 3b (*Verifier*, `temperature=0.0`) memeriksa dukungan fakta SOP dan memaksa sitasi `[SOP-XXX-00]`. | `v2` mencapai `citation_accuracy_pct = 100.0%` dan `RAG Recall@3 = 100.0%`. |
| 6 | **Human-in-the-Loop untuk Keputusan Berdampak Tinggi** | Lulus | Kasus kritis, skor RAG `< 0.20`, atau kegagalan verifikasi diarahkan ke `ESKALASI_ADMIN`. | `TC-04`, `TC-09`, `TC-10` diarahkan ke `ESKALASI_ADMIN`. |
