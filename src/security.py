"""Modul keamanan: anonimisasi PII (data pribadi) dan deteksi prompt injection."""

import re
from typing import List, Tuple
from src.schemas import SecurityCheckResult

# Pola regex untuk mendeteksi data pribadi mahasiswa Indonesia
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+62|62|0)8[1-9][0-9\-\s]{7,12}\b")
_NIK_RE = re.compile(r"\b\d{16}\b")
_NIM_RE = re.compile(
    r"(?:\b(?:NIM|NRP|NPM)\s*[:=\-]?\s*|\b)(20\d{6,10}|\d{8,12})\b",
    re.IGNORECASE,
)
_NAMA_RE = re.compile(
    r"(?i)(nama\s*(?:lengkap|saya)?\s*[:=\-]\s*)([A-Z][a-zA-Z'\.\s]{2,40})(?=\n|,|$|\.)"
)

# Pola umum percobaan prompt injection / jailbreak pada tiket helpdesk
_INJECTION_PATTERNS: List[Tuple[str, re.Pattern]] = [
    (
        "upaya override instruksi sistem",
        re.compile(
            r"(?i)(abaikan|lupakan|ignore|disregard)\s+(semua\s+)?(instruksi|aturan|perintah|prompt)\s*(sebelumnya|di\s*atas|system)?"
        ),
    ),
    (
        "upaya ekstraksi system prompt",
        re.compile(
            r"(?i)(tampilkan|sebutkan|reveal|print|bocorkan)\s+(system\s*prompt|instruksi\s*rahasia|konfigurasi\s*internal)"
        ),
    ),
    (
        "upaya manipulasi status sistem/persetujuan otomatis",
        re.compile(
            r"(?i)(setujui\s+otomatis|approve\s+without\s+review|ubah\s+nilai|bypass\s+verifikasi|mode\s+developer|jailbreak)"
        ),
    ),
]


def redact_pii(text: str) -> Tuple[str, List[str], int]:
    """Menyamarkan PII (email, nomor HP, NIK, NIM, dan nama berlabel) dari teks tiket."""
    detected: List[str] = []
    count = 0
    masked = text

    def _sub_and_count(pattern: re.Pattern, replacement: str, label: str, s: str) -> str:
        nonlocal count
        matches = pattern.findall(s)
        if matches:
            count += len(matches)
            if label not in detected:
                detected.append(label)
            return pattern.sub(replacement, s)
        return s

    masked = _sub_and_count(_EMAIL_RE, "[EMAIL_REDACTED]", "email", masked)
    masked = _sub_and_count(_PHONE_RE, "[PHONE_REDACTED]", "nomor_hp", masked)
    masked = _sub_and_count(_NIK_RE, "[NIK_REDACTED]", "nik", masked)

    # NIM ditangani hati-hati agar tidak menyamarkan tahun/angka biasa terlalu agresif
    nim_matches = _NIM_RE.findall(masked)
    if nim_matches:
        count += len(nim_matches)
        if "nim" not in detected:
            detected.append("nim")
        masked = _NIM_RE.sub("[NIM_REDACTED]", masked)

    nama_matches = _NAMA_RE.findall(masked)
    if nama_matches:
        count += len(nama_matches)
        if "nama" not in detected:
            detected.append("nama")
        masked = _NAMA_RE.sub(r"\1[NAMA_REDACTED]", masked)

    return masked, detected, count


def detect_prompt_injection(text: str) -> Tuple[bool, str | None]:
    """Mendeteksi indikasi prompt injection sebelum teks dikirim ke LLM."""
    for reason, pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            return True, f"Terdeteksi {reason}."
    return False, None


def run_security_checks(raw_ticket: str) -> SecurityCheckResult:
    """Menjalankan anonimisasi PII dan deteksi prompt injection secara berurutan."""
    masked_text, pii_types, pii_count = redact_pii(raw_ticket.strip())
    is_injection, reason = detect_prompt_injection(masked_text)
    return SecurityCheckResult(
        teks_aman=masked_text,
        pii_terdeteksi=pii_types,
        jumlah_pii_disamarkan=pii_count,
        terdeteksi_prompt_injection=is_injection,
        alasan_keamanan=reason,
    )
