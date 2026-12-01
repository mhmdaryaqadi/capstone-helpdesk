# Changelog Versi Prompt

## v1 (Baseline Zero-Shot)
- Menggunakan instruksi *zero-shot* singkat untuk triase, penyusunan draf, dan verifikasi.
- Tidak memiliki contoh kasus tepi (*edge cases*) maupun aturan eskalasi eksplisit.
- Masalah yang ditemukan saat uji regresi: rentan salah mengklasifikasikan kalimat negasi (mis. *"bukan cuti, tapi aktif kembali"*) dan kadang tidak mencantumkan kode sitasi SOP.

## v2 (Produksi: Few-Shot Seimbang + Aturan Eskalasi & Sitasi Ketat)
- Menambahkan 4 contoh *few-shot* seimbang dan berselang-seling pada `prompts/v2/triage.txt` untuk menangani kasus negasi dan mengurangi *recency bias*.
- Menambahkan aturan eksplisit pada `prompts/v2/draft.txt` agar hanya mengutip fakta dari konteks SOP dengan sitasi wajib `[SOP-XXX-00]`.
- Memperketat audit pada `prompts/v2/verifier.txt` (`temperature=0.0`) untuk memblokir klaim tanpa dasar atau kebocoran PII ke `ESKALASI_ADMIN`.
