"""Skema data terstruktur (Pydantic) untuk pipeline triase layanan mahasiswa."""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class KategoriTiket(str, Enum):
    KRS_PERWALIAN = "krs_perwalian"
    CUTI_AKTIF = "cuti_aktif"
    UKT_BEASISWA = "ukt_beasiswa"
    MAGANG_MBKM = "magang_mbkm"
    SURAT_TRANSKRIP = "surat_transkrip"
    LAYANAN_IT = "layanan_it"
    UJIAN_NILAI = "ujian_nilai"
    LAINNYA = "lainnya"


class TingkatUrgensi(str, Enum):
    RENDAH = "rendah"
    SEDANG = "sedang"
    TINGGI = "tinggi"
    KRITIS = "kritis"


class SentimenTiket(str, Enum):
    NETRAL = "netral"
    FRUSTRASI = "frustrasi"
    MENDESAK = "mendesak"
    POSITIF = "positif"


class TriageResult(BaseModel):
    """Keluaran terstruktur dari tahap klasifikasi & triase (Stage 1)."""

    kategori: KategoriTiket = Field(description="Kategori layanan yang paling sesuai")
    urgensi: TingkatUrgensi = Field(description="Tingkat urgensi penanganan tiket")
    sentimen: SentimenTiket = Field(description="Nada/sentimen pengirim tiket")
    ringkasan_masalah: str = Field(
        description="Ringkasan inti masalah dalam 1 kalimat ringkas tanpa data pribadi"
    )
    query_pencarian_sop: str = Field(
        description="Kata kunci pencarian untuk mengambil dokumen SOP yang relevan"
    )
    butuh_eskalasi_manusia: bool = Field(
        description="True jika kasus kritis, di luar SOP standar, atau butuh keputusan pejabat/admin"
    )
    alasan_triase: str = Field(
        description="Alasan singkat penentuan kategori dan tingkat urgensi"
    )


class DraftResult(BaseModel):
    """Keluaran tahap penyusunan draf balasan berbasis SOP (Stage 3a)."""

    sapaan_dan_empati: str = Field(description="Pembuka balasan yang sopan dan profesional")
    isi_jawaban: str = Field(
        description="Jawaban berbasis fakta SOP lengkap dengan sitasi kode seperti [SOP-AKD-01]"
    )
    langkah_tindak_lanjut: List[str] = Field(
        description="Daftar langkah konkret yang harus dilakukan mahasiswa"
    )
    kode_sop_dirujuk: List[str] = Field(
        description="Daftar kode SOP yang benar-benar dijadikan dasar jawaban"
    )


class VerificationResult(BaseModel):
    """Keluaran tahap verifikasi kepatuhan & anti-halusinasi (Stage 3b)."""

    didukung_sop: bool = Field(
        description="True jika seluruh klaim kebijakan, tenggat, dan angka didukung oleh konteks SOP"
    )
    bebas_pii: bool = Field(
        description="True jika tidak ada data pribadi (NIM, HP, email, NIK) di dalam draf"
    )
    temuan_masalah: Optional[str] = Field(
        default=None,
        description="Penjelasan singkat jika ditemukan klaim tanpa dasar atau kebocoran PII",
    )
    status_akhir: str = Field(
        description="SIAP_KIRIM atau ESKALASI_ADMIN"
    )


class RetrievedSOP(BaseModel):
    """Dokumen SOP hasil retrieval beserta skor relevansinya."""

    id: str
    judul: str
    kategori: str
    isi: str
    sla_jam: int
    unit_penanggung_jawab: str
    skor_relevansi: float


class SecurityCheckResult(BaseModel):
    """Hasil pemeriksaan keamanan & anonimisasi PII sebelum memanggil LLM."""

    teks_aman: str
    pii_terdeteksi: List[str]
    jumlah_pii_disamarkan: int
    terdeteksi_prompt_injection: bool
    alasan_keamanan: Optional[str] = None


class UsageMetrics(BaseModel):
    """Catatan penggunaan token, latensi, dan estimasi biaya per permintaan."""

    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    latensi_ms: float = 0.0
    estimasi_biaya_usd: float = 0.0
    mode_eksekusi: str = "live"  # "live" atau "fallback"


class PipelineOutput(BaseModel):
    """Hasil lengkap satu kali eksekusi pipeline end-to-end."""

    prompt_version: str
    security: SecurityCheckResult
    triage: Optional[TriageResult] = None
    retrieved_sops: List[RetrievedSOP] = Field(default_factory=list)
    draft: Optional[DraftResult] = None
    verification: Optional[VerificationResult] = None
    status_final: str  # "SIAP_KIRIM" | "ESKALASI_ADMIN" | "DIBLOKIR_KEAMANAN"
    pesan_final: str
    usage: UsageMetrics
