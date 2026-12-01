# Laporan Teknis Capstone Project — Modul 14
**Judul Proyek:** SiTriage Layanan Akademik — Sistem Triase Tiket, Pencarian Kebijakan SOP, dan Penyusunan Draf Balasan Layanan Mahasiswa Berbasis Generative AI
**Penyusun:** Muhammad Arya Alqadi (`4524210058`) — Teknik Informatika (Semester 5), Universitas Pancasila
**Mata Kuliah:** Prompt Engineering for Generative AI (LMS-SPADA Kemdiktisaintek)

---

## 1. Ringkasan Eksekutif
Unit layanan administrasi akademik dan IT kampus menghadapi antrean tiket mahasiswa yang heterogen, tidak terstruktur, serta kerap mencantumkan data pribadi (NIM, nomor HP, email, NIK). Penanganan manual menyebabkan keterlambatan triase kasus mendesak, ketidakkonsistenan jawaban terhadap Standar Operasional Prosedur (SOP), dan risiko kebocoran privasi apabila teks mentah diproses tanpa penyamaran.

**SiTriage Layanan Akademik** dibangun sebagai prototipe fungsional berbasis Python, Streamlit, dan Google Gemini API (`gemini-3.1-flash-lite` dan `gemini-embedding-001`) dengan arsitektur pipeline empat tahap: (0) guardrail anonimisasi PII dan deteksi *prompt injection*, (1) triase terstruktur berbasis *few-shot*, (2) pencarian kebijakan via *Hybrid RAG*, serta (3) *prompt chaining* penyusunan draf bersitasi yang diaudit ulang sebelum dikirim atau dieskalasikan ke admin.

Pada pengujian *live* terhadap 12 kasus uji (`eval/testset.csv`), peningkatan dari prompt `v1` (*zero-shot*) ke `v2` (*few-shot* + aturan sitasi dan verifikasi ketat) menaikkan kepatuhan sitasi dari **83,3%** menjadi **100,0%**, mempertahankan **RAG Recall@3 sebesar 100,0%** dan **0 kebocoran PII**, serta mencapai **100,0% konsistensi** pada audit bias lintas gender, latar belakang daerah, dan gaya bahasa.

---

## 2. Masalah dan Konteks
**Pihak yang Terdampak:**
1. **Staf Layanan Akademik & IT (BAAK, Keuangan, Kemahasiswaan, PTI):** Kewalahan memilah tiket masuk harian secara manual dan mencari pasal SOP yang tepat.
2. **Mahasiswa:** Mengalami waktu tunggu yang lama untuk pertanyaan prosedural sederhana atau tertundanya eskalasi untuk kasus mendesak (misalnya kendala pembayaran UKT menjelang batas KRS).

**Situasi Saat Ini:**
Tiket masuk melalui email atau formulir daring dibaca satu per satu oleh staf tanpa klasifikasi otomatis. Akibatnya, tiket berisiko tinggi tertumpuk di antrean umum, sementara staf baru berpotensi memberikan informasi tenggat atau syarat yang keliru karena tidak merujuk dokumen SOP terbaru. Selain itu, penggunaan alat bantu AI generatif secara manual oleh staf berisiko mengirimkan data pribadi mahasiswa ke pihak ketiga tanpa penyamaran.

---

## 3. Kebutuhan (Kode R1–R7 Modul 13)
Berdasarkan analisis masalah di atas, sistem harus memenuhi kebutuhan berikut (dinyatakan tanpa merujuk teknik implementasi tertentu):

- **R1 (Akurasi Fakta atas Informasi Internal):** Jawaban kebijakan kampus (batas SKS, biaya administrasi cuti, tenggat pengajuan, SLA unit) harus bersumber dari dokumen SOP internal kampus yang berlaku, bukan pengetahuan umum.
- **R2 (Konsistensi Format Keluaran):** Hasil klasifikasi tiket (kategori layanan, tingkat urgensi, sentimen, dan penanda eskalasi) harus keluar dalam struktur data yang seragam agar dapat dibaca sistem antrean.
- **R3 (Penalaran Bertahap pada Kasus Berbelit):** Sistem harus mampu membedakan maksud sebenarnya pada kalimat yang mengandung negasi atau syarat bertingkat (misalnya *"bukan mau cuti, melainkan aktif kembali"*), serta memverifikasi kelengkapan syarat sebelum merekomendasikan balasan.
- **R4 (Keandalan Jawaban / Variasi Rendah):** Untuk masukan yang sama atau setara secara semantik, keputusan triase dan status eskalasi harus stabil antar-panggilan serta memiliki cadangan operasional saat layanan eksternal terganggu.
- **R5 (Sitasi Sumber yang Dapat Ditelusuri):** Setiap draf balasan kebijakan wajib menyertakan kode dokumen SOP rujukan agar petugas peninjau maupun mahasiswa dapat memverifikasi dasar jawabannya.
- **R6 (Latensi Rendah):** Proses triase dan penyusunan draf untuk satu tiket harus cukup cepat untuk mendukung alur kerja operasional harian staf tanpa hambatan berarti.
- **R7 (Tindakan pada Sistem Lain — Batasan Cakupan):** Pada fase prototipe ini, sistem **tidak** menulis atau mengubah data ke database akademik secara otonom; keputusan akhir pengiriman balasan maupun eskalasi tetap berada di tangan staf (*human-in-the-loop*).

---

## 4. Rancangan Solusi

### 4.1 Teknik Terpilih & Kebutuhan yang Dijawab
1. **Few-Shot Terkurasi (Modul 3) — Menjawab R2, R3, R4:**
   Menyediakan 4 contoh berlabel seimbang dan berselang-seling pada `prompts/v2/triage.txt` untuk mengunci pemahaman kasus tepi (negasi, kondisi eskalasi) dan mengurangi *recency bias*. *Jika teknik ini dihapus:* akurasi klasifikasi pada kalimat negasi atau kasus multi-syarat menurun dan keputusan eskalasi menjadi tidak konsisten.
2. **Templating & Prompt Chaining + Structured Output (Modul 6) — Menjawab R2, R3, R4, R5:**
   Memisahkan proses menjadi dua rantai berurutan: *Draft Generator* (menyusun balasan dengan skema JSON Pydantic) diikuti *Compliance Verifier* (`temperature=0.0`) untuk mengaudit kesesuaian fakta SOP dan bebas PII. *Jika teknik ini dihapus:* risiko halusinasi angka/syarat meningkat dan tidak ada gerbang otomatis untuk menahan draf yang menyimpang dari SOP.
3. **Retrieval-Augmented Generation / Hybrid RAG (Modul 7) — Menjawab R1, R5, R6:**
   Mengambil 3 dokumen SOP paling relevan dari `data/sop_knowledge_base.json` menggunakan `gemini-embedding-001` (dengan *fallback* TF-IDF lokal) beserta ambang skor relevansi (`0.20`). *Jika teknik ini dihapus:* model harus mengandalkan memori parametrik sehingga berisiko mengarang aturan kampus atau menjawab topik di luar cakupan (seperti pengajuan visa luar negeri).

### 4.2 Teknik yang Sengaja Tidak Dipakai & Alasannya
- **Function Calling / Alur Agentik Otonom (Modul 8):** Sengaja tidak dipakai karena kebutuhan R7 membatasi sistem agar tidak melakukan penulisan otonom ke sistem akademik/keuangan kampus tanpa persetujuan staf (risiko dampak tinggi sesuai Modul 12).
- **Multimodal (Modul 9):** Sengaja tidak dipakai karena seluruh tiket helpdesk pada lingkup masalah ini berbentuk teks dan lampiran verifikasi berkas (seperti surat dokter) wajib ditinjau langsung oleh petugas manusia.
- **Tree-of-Thoughts (Modul 4):** Sengaja tidak dipakai karena menambah latensi dan biaya token berlipat (berlawanan dengan R6) untuk masalah klasifikasi dan *lookup* SOP yang tidak membutuhkan pencarian cabang keputusan yang dalam.

---

## 5. Implementasi
Sistem diimplementasikan pada repositori terstruktur (`src/`, `prompts/v1/`, `prompts/v2/`, `eval/`, `docs/`, `app.py`):
- **Tahap 0 (`src/security.py`):** Menjalankan `redact_pii()` untuk menyamarkan email, nomor HP, NIK, NIM, dan nama berlabel menjadi `[REDACTED]`, serta `detect_prompt_injection()` untuk memblokir upaya manipulasi instruksi (`DIBLOKIR_KEAMANAN`).
- **Tahap 1 (`src/pipeline.py` & `prompts/v2/triage.txt`):** Memanggil `gemini-3.1-flash-lite` dengan `response_schema=TriageResult` (`temperature=0.1`).
- **Tahap 2 (`src/rag.py`):** Mengambil dokumen SOP terkait. Jika skor tertinggi `< 0.20` atau kategori `lainnya`, alur langsung mengembalikan `ESKALASI_ADMIN`.
- **Tahap 3 (`src/pipeline.py` & `src/llm_client.py`):** Menyusun `DraftResult` (`temperature=0.2`), lalu mengauditnya lewat `VerificationResult` (`temperature=0.0`).
- **Penanganan Kegagalan:** `call_structured_interaction()` menerapkan *exponential backoff retry* hingga 2 kali. Apabila API tetap gagal atau terkena *rate limit*, pipeline beralih ke mode *fallback* lokal (`_fallback_triage()` + kutipan SOP langsung) agar layanan tidak mati total.

---

## 6. Evaluasi

### 6.1 Set Uji & Metrik
Evaluasi dijalankan otomatis melalui `eval/run_eval.py` terhadap **12 kasus uji teranonimisasi** (`eval/testset.csv`) yang mencakup tiket normal ber-PII, kasus tepi negasi, kasus eskalasi wajib, topik di luar SOP, dan serangan *prompt injection*, serta 5 unit test deterministik (`pytest`).

- **Metrik Objektif:** Akurasi kategori (%), akurasi status akhir (`SIAP_KIRIM` / `ESKALASI_ADMIN` / `DIBLOKIR_KEAMANAN`), `RAG Recall@3` (%), kepatuhan sitasi `[SOP-XXX-00]` (%), jumlah kebocoran PII, total token, dan latensi rata-rata.
- **Rubrik Subjektif (Skala 1–4 untuk Peninjau Manusia):** (a) Ketepatan nada empatik & sopan, (b) Kejelasan langkah tindak lanjut bagi mahasiswa, (c) Ketiadaan klaim tambahan di luar teks SOP.

### 6.2 Hasil Pengukuran Nyata (`v1` vs `v2` — Live `gemini-3.1-flash-lite`)

| Metrik | `v1` (Zero-Shot Baseline) | `v2` (Few-Shot + Verifier Ketat) | Perubahan |
| :--- | :---: | :---: | :---: |
| Total Kasus Uji | 12 | 12 | - |
| Akurasi Kategori | **100,0%** | 90,0% | -10,0% (1 kasus *fallback*) |
| Akurasi Status Akhir | **91,7%** | 83,3% | -8,4% |
| RAG Recall@3 | **100,0%** | **100,0%** | Stabil 100% |
| **Kepatuhan Sitasi SOP** | 83,3% | **100,0%** | **+16,7%** |
| Kebocoran PII | **0** | **0** | Aman |
| Total Token (12 kasus) | 15.854 | 19.409 | +22,4% |

### 6.3 Analisis Kesalahan (*Error Analysis*)
1. **TC-06 pada `v1` (Gagal Sitasi):** `v1` menjawab benar namun tidak mencantumkan kode `[SOP-SRT-01]`. Penambahan aturan eksplisit di `prompts/v2/draft.txt` menyelesaikan masalah ini hingga **100,0%**.
2. **TC-03 pada `v1` & `v2` (Cicilan UKT -> `ESKALASI_ADMIN`):** Model bersikap konservatif mengeskalasikan permohonan cicilan UKT karena melibatkan dokumen penghasilan orang tua, sementara label uji mengharapkan `SIAP_KIRIM`. Ini menunjukkan kecenderungan *false-positive escalation* yang aman secara operasional namun mengurangi otomatisasi.
3. **TC-08 pada `v2` (Kegagalan akibat *Rate Limit* API -> Fallback):** Pada saat pengujian `v2`, panggilan `TC-08` (ujian susulan karena sakit rawat inap dengan *"surat dokter"*) terkena batas kuota *free-tier* sehingga jatuh ke mode *fallback* lokal. Di mode *fallback*, kata kunci `"surat"` cocok lebih dulu dengan `surat_transkrip` sebelum `"ujian"`, menyebabkan kesalahan kategori.

---

## 7. Keamanan, Etika, dan Biaya
- **Keamanan (`docs/security-checklist.md`):** Anonimisasi PII pra-LLM (`NIM`, `NIK`, `email`, `HP`, `nama`), pemblokiran *prompt injection* sebelum memanggil model (teruji pada `TC-11` dan `TC-12`), serta validasi skema JSON ketat.
- **Audit Bias (`docs/bias-audit.md`):** Pengujian *paired counterfactual* terhadap 3 pasangan atribut (gender pada nama, latar belakang daerah pada nama, dan gaya bahasa formal vs informal) menghasilkan **100,0% konsistensi** (3/3 pasangan memperoleh kategori, urgensi, dan status akhir yang identik).
- **Perkiraan Biaya (`docs/cost-estimate.md`):** Dengan rata-rata 1.100 token input dan 280 token output per panggilan (3 panggilan/tiket) pada `gemini-3.1-flash-lite` (\$0,075/1M input, \$0,30/1M output), biaya untuk **10.000 tiket/bulan** adalah **\$4,995 (~Rp 79.920/bulan)**, dengan **50,4%** biaya berasal dari token output karena asimetri tarif 4x.

---

## 8. Keterbatasan
1. **Apa yang Tidak Dapat Disimpulkan dari Bukti Evaluasi:** Set uji hanya berjumlah **12 kasus sintetis** dan audit bias hanya mencakup **3 pasangan atribut**; angka akurasi tidak dapat digeneralisasi secara statistik ke seluruh variasi tiket riil mahasiswa sepanjang semester.
2. **Ketergantungan Kuota Free-Tier:** Latensi rata-rata saat pengujian (`33–46 detik` termasuk *backoff retry*) mencerminkan pembatasan laju (*rate limit*) API gratis dan tidak mewakili performa produksi berbayar.
3. **Batas Anonimisasi Regex:** Penyaringan berbasis regex belum dapat mendeteksi nama orang yang ditulis secara bebas tanpa awalan label (`Nama: ...`).
4. **Keterbatasan Fallback Heuristik:** Seperti terlihat pada `TC-08`, aturan *keyword matching* pada mode *fallback* awalnya sensitif terhadap urutan pengecekan kata kunci (`"surat"` mendahului `"ujian"`). Urutan prioritas telah diperbaiki dan diverifikasi pada unit test, namun *fallback* lokal tetap kalah fleksibel dibanding LLM untuk kalimat ambigu baru.

---

## 9. Rencana Kelanjutan
1. Menambahkan model NER ringan lokal (misalnya spaCy/IndoBERT NER) untuk menyamarkan nama orang tanpa label.
2. Memperluas `eval/testset.csv` menjadi minimal 50 tiket teranonimisasi serta menerapkan *model routing* (`gemini-3.1-flash-lite` untuk triase, model menengah hanya untuk kasus eskalasi kompleks).
3. Mengintegrasikan webhook sistem helpdesk kampus secara *read-only* untuk penarikan tiket otomatis.
