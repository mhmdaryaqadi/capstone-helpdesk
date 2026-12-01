# Slide Showcase — SiTriage Layanan Akademik (Capstone Modul 14)

## Slide 1: SiTriage Layanan Akademik
- **Subjudul:** Sistem Triase Tiket, Pencarian SOP, & Draf Balasan Layanan Mahasiswa Berbasis GenAI
- **Penyusun:** Muhammad Arya Alqadi (4524210058) — Teknik Informatika (Semester 5), Universitas Pancasila
- **Mata Kuliah:** Prompt Engineering for Generative AI — Modul 14

## Slide 2: Masalah & Konteks Nyata
- Staf layanan akademik menerima ratusan tiket tidak terstruktur setiap minggu.
- Masalah utama: salah prioritas tiket mendesak, inkonsistensi terhadap SOP resmi, dan risiko kebocoran PII (NIM, HP, email, NIK) jika ditempel langsung ke AI publik.

## Slide 3: Kebutuhan Sistem (Kode R1–R7 Modul 13)
- **R1 & R5:** Akurasi fakta berbasis SOP internal + sitasi yang dapat ditelusuri.
- **R2 & R4:** Format keluaran JSON konsisten + keandalan antar-panggilan.
- **R3 & R6:** Penalaran kasus berbelit (negasi/syarat) + latensi rendah.
- **R7:** Tidak melakukan penulisan otonom ke sistem akademik (*human-in-the-loop*).

## Slide 4: Rancangan Teknik & Alasan Pemilihan
- **Few-Shot Terkurasi (Modul 3):** Menangani negasi & mengurangi *recency bias* (menjawab R2, R3, R4).
- **Prompt Chaining + Structured Output (Modul 6):** Generator draf + Verifier audit SOP (menjawab R2, R3, R4, R5).
- **Hybrid RAG (Modul 7):** `gemini-embedding-001` + fallback TF-IDF pada 8 SOP (menjawab R1, R5, R6).
- **Sengaja Tidak Dipakai:** Function Calling otonom (risiko R7), Multimodal (tiket berbasis teks), Tree-of-Thoughts (boros token & latensi).

## Slide 5: Arsitektur Pipeline 4-Tahap
- **Tahap 0:** Anonimisasi PII (`[REDACTED]`) + Deteksi *Prompt Injection*.
- **Tahap 1:** Triase Terstruktur (`TriageResult` Pydantic).
- **Tahap 2:** Retrieval SOP + ambang keyakinan (`0.20`).
- **Tahap 3:** Draf bersitasi `[SOP-XXX-00]` + Verifier (`temperature=0.0`) -> `SIAP_KIRIM` / `ESKALASI_ADMIN`.

## Slide 6: Demo Langsung (Masukan Baru)
- Tunjukkan pengujian langsung pada tiket baru ber-PII, kasus di luar SOP, dan serangan *prompt injection*.

## Slide 7: Evaluasi Terukur (`v1` vs `v2` Live `gemini-3.1-flash-lite`)
- `RAG Recall@3`: **100,0%** (v1 & v2)
- `Kepatuhan Sitasi SOP`: **83,3% (v1) -> 100,0% (v2)** (+16,7%)
- `Kebocoran PII`: **0**
- `Pytest Unit Test`: **5/5 Passed**

## Slide 8: Keamanan, Audit Bias, & Keandalan
- **Modul 11:** 6/6 item checklist pra-deploy terisi & teruji (`TC-11`, `TC-12` diblokir).
- **Modul 12:** Audit *paired counterfactual* lintas gender, nama daerah, & gaya bahasa -> **100,0% konsisten (3/3)**.
- **Modul 13 Keandalan:** Exponential backoff retry + fallback lokal + eskalasi admin.

## Slide 9: Estimasi Biaya & Trade-off (Modul 13)
- Model aktif: `gemini-3.1-flash-lite` (`$0,075/1M in`, `$0,30/1M out` — asimetri 4x).
- **10.000 tiket/bulan (3 panggilan/tiket):** **\$5,00/bulan (~Rp 79.920)**; 50,4% biaya berasal dari output.

## Slide 10: Keterbatasan & Rencana Kelanjutan
- **Keterbatasan:** Set uji 12 kasus sintetis; regex belum menangkap nama bebas tanpa label; latensi live terpengaruh *rate-limit* API gratis.
- **Kelanjutan:** NER lokal untuk nama bebas, perluasan set uji menjadi 50+ tiket, serta integrasi webhook *read-only*.
