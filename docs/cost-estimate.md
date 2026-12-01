# Perkiraan Biaya Operasional & Rancangan Keandalan — Modul 13

## 1. Asumsi Terbuka Perhitungan Biaya
- **Arsitektur Panggilan:** Setiap tiket normal memanggil model sebanyak **3 kali** (Triase, Penyusunan Draf, Verifikasi).
- **Rata-rata Token per Panggilan:** `1.100` token input (instruksi + few-shot + konteks SOP) dan `280` token output (JSON terstruktur).
- **Asimetri Tarif Input vs Output:** Token output berharga **4x lebih mahal** daripada token input (`$0,075/1M input` vs `$0,30/1M output` pada `gemini-3.1-flash-lite`). Kurs acuan: `1 USD = Rp 16.000`.

## 2. Matriks Proyeksi Biaya Bulanan

| Volume / Bulan | Model | Biaya Input (USD) | Biaya Output (USD) | Total / Bulan (USD) | Estimasi Rupiah | Porsi Output |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| 1.000 tiket | `gemini-3.1-flash-lite` | \$0,2475 | \$0,2520 | **\$0,50** | Rp 7.992 | 50,4% |
| 1.000 tiket | `gemini-3.5-flash-lite` | \$0,3300 | \$0,3360 | **\$0,67** | Rp 10.656 | 50,4% |
| 1.000 tiket | `gemini-4-hydrogen` | \$0,9900 | \$1,0080 | **\$2,00** | Rp 31.968 | 50,4% |
| 10.000 tiket | `gemini-3.1-flash-lite` | \$2,4750 | \$2,5200 | **\$5,00** | Rp 79.920 | 50,4% |
| 10.000 tiket | `gemini-3.5-flash-lite` | \$3,3000 | \$3,3600 | **\$6,66** | Rp 106.560 | 50,4% |
| 10.000 tiket | `gemini-4-hydrogen` | \$9,9000 | \$10,0800 | **\$19,98** | Rp 319.680 | 50,4% |
| 50.000 tiket | `gemini-3.1-flash-lite` | \$12,3750 | \$12,6000 | **\$24,98** | Rp 399.600 | 50,4% |
| 50.000 tiket | `gemini-3.5-flash-lite` | \$16,5000 | \$16,8000 | **\$33,30** | Rp 532.800 | 50,4% |
| 50.000 tiket | `gemini-4-hydrogen` | \$49,5000 | \$50,4000 | **\$99,90** | Rp 1.598.400 | 50,4% |

**Trade-off Desain:** Karena >50% biaya berasal dari token output, penggunaan `response_schema` JSON yang ringkas menekan biaya jauh lebih efektif dibanding memperpendek konteks SOP.

## 3. Rancangan Keandalan (*Reliability*)
1. **Validasi Skema Ketat:** `model_validate_json()` menolak respons yang tidak sesuai skema Pydantic.
2. **Exponential Backoff Retry:** Maksimal 2 kali *retry* (`1s`, `2s`) untuk mengatasi gangguan jaringan sementara atau *rate limit*.
3. **Graceful Fallback Lokal:** Jika seluruh *retry* gagal, pipeline beralih ke klasifikasi heuristik + kutipan SOP langsung (`mode_eksekusi = "fallback"`).
4. **Confidence Threshold & Eskalasi:** Skor RAG `< 0.20` atau kegagalan verifikasi selalu mengalihkan tiket ke `ESKALASI_ADMIN`.
