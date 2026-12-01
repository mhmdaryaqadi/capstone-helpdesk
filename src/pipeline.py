"""Orkestrator pipeline 4-tahap untuk triase dan penyusunan draf balasan layanan mahasiswa."""

import time
from typing import Optional

from src.cost_calculator import estimate_request_cost_usd
from src.llm_client import DEFAULT_MODEL, LLMClientError, call_structured_interaction, create_genai_client
from src.rag import SOPRetriever
from src.schemas import (
    DraftResult,
    KategoriTiket,
    PipelineOutput,
    SentimenTiket,
    TingkatUrgensi,
    TriageResult,
    UsageMetrics,
    VerificationResult,
)
from src.security import run_security_checks
from prompts.registry import DEFAULT_PROMPT_VERSION, get_prompt_version

RAG_CONFIDENCE_THRESHOLD = 0.20


def _fallback_triage(teks_aman: str) -> TriageResult:
    """Triase heuristik lokal jika API tidak tersedia atau mengalami gangguan."""
    lower = teks_aman.lower()
    if any(k in lower for k in ("sso", "lms", "password", "login", "portal")):
        kat = KategoriTiket.LAYANAN_IT
    elif any(k in lower for k in ("ukt", "cicilan", "beasiswa", "bayar")):
        kat = KategoriTiket.UKT_BEASISWA
    elif any(k in lower for k in ("cuti", "aktif kembali")):
        kat = KategoriTiket.CUTI_AKTIF
    elif any(k in lower for k in ("ujian", "susulan", "uts", "uas", "koreksi nilai")):
        kat = KategoriTiket.UJIAN_NILAI
    elif any(k in lower for k in ("krs", "prs", "sks", "dpa")):
        kat = KategoriTiket.KRS_PERWALIAN
    elif any(k in lower for k in ("magang", "mbkm", "konversi")):
        kat = KategoriTiket.MAGANG_MBKM
    elif any(k in lower for k in ("surat keterangan", "aktif kuliah", "transkrip", "bpjs")):
        kat = KategoriTiket.SURAT_TRANSKRIP
    else:
        kat = KategoriTiket.LAINNYA

    butuh_eskalasi = kat == KategoriTiket.LAINNYA or any(
        k in lower
        for k in (
            "dekan",
            "terlambat cair",
            "belum cair",
            "sengketa",
            "opname",
            "rawat inap",
            "surat dokter",
            "ujian susulan",
            "visa",
        )
    )
    return TriageResult(
        kategori=kat,
        urgensi=TingkatUrgensi.TINGGI if "besok" in lower or "hari ini" in lower else TingkatUrgensi.SEDANG,
        sentimen=SentimenTiket.MENDESAK if "segera" in lower or "besok" in lower else SentimenTiket.NETRAL,
        ringkasan_masalah=teks_aman[:140],
        query_pencarian_sop=teks_aman[:180],
        butuh_eskalasi_manusia=butuh_eskalasi,
        alasan_triase="Triase cadangan berbasis aturan lokal (mode fallback).",
    )


def run_helpdesk_pipeline(
    raw_ticket: str,
    api_key: Optional[str] = None,
    model: str = DEFAULT_MODEL,
    prompt_version: str = DEFAULT_PROMPT_VERSION,
    retriever: Optional[SOPRetriever] = None,
) -> PipelineOutput:
    """Menjalankan seluruh pipeline: Keamanan -> Triase -> RAG -> Draf & Verifikasi."""
    start = time.perf_counter()
    prompts = get_prompt_version(prompt_version)
    rag = retriever or SOPRetriever()

    # Tahap 0: Anonimisasi PII & Deteksi Prompt Injection
    sec = run_security_checks(raw_ticket)
    if sec.terdeteksi_prompt_injection:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
        return PipelineOutput(
            prompt_version=prompts.version,
            security=sec,
            status_final="DIBLOKIR_KEAMANAN",
            pesan_final=(
                f"Permintaan ditahan oleh guardrail keamanan ({sec.alasan_keamanan}). "
                "Tiket diteruskan untuk pemeriksaan manual oleh admin."
            ),
            usage=UsageMetrics(model=model, latensi_ms=elapsed_ms, mode_eksekusi="blocked"),
        )

    client = create_genai_client(api_key)
    total_in = 0
    total_out = 0
    mode = "live" if client is not None else "fallback"

    # Tahap 1: Few-Shot + Structured Output Triage
    if client is not None:
        try:
            triage, in1, out1 = call_structured_interaction(
                client=client,
                model=model,
                system_instruction=prompts.triage_system_instruction,
                prompt_input=f"Tiket Mahasiswa (teranonimisasi):\n{sec.teks_aman}",
                response_model=TriageResult,
                temperature=0.1,
            )
            total_in += in1
            total_out += out1
        except LLMClientError:
            mode = "fallback"
            triage = _fallback_triage(sec.teks_aman)
    else:
        triage = _fallback_triage(sec.teks_aman)

    # Tahap 2: Hybrid RAG Retrieval
    retrieved = rag.retrieve(
        query=triage.query_pencarian_sop,
        top_k=3,
        min_score=0.05,
        client=client if mode == "live" else None,
        kategori_hint=triage.kategori.value,
    )

    top_score = retrieved[0].skor_relevansi if retrieved else 0.0
    if not retrieved or top_score < RAG_CONFIDENCE_THRESHOLD or triage.kategori == KategoriTiket.LAINNYA:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
        cost = estimate_request_cost_usd(model, total_in, total_out)
        return PipelineOutput(
            prompt_version=prompts.version,
            security=sec,
            triage=triage,
            retrieved_sops=retrieved,
            status_final="ESKALASI_ADMIN",
            pesan_final=(
                "Tiket ini tidak memiliki kecocokan kebijakan SOP yang cukup kuat atau berada di luar "
                "cakupan layanan otomatis. Diteruskan ke admin unit terkait untuk penanganan manual."
            ),
            usage=UsageMetrics(
                model=model,
                input_tokens=total_in,
                output_tokens=total_out,
                total_tokens=total_in + total_out,
                latensi_ms=elapsed_ms,
                estimasi_biaya_usd=cost,
                mode_eksekusi=mode,
            ),
        )

    sop_context = "\n\n".join(
        f"[{s.id}] {s.judul} (Unit: {s.unit_penanggung_jawab}, SLA: {s.sla_jam} jam)\n{s.isi}"
        for s in retrieved
    )

    # Tahap 3a: Grounded Draft Generation
    draft: Optional[DraftResult] = None
    verification: Optional[VerificationResult] = None

    if client is not None and mode == "live":
        try:
            draft_input = (
                f"Tiket Mahasiswa:\n{sec.teks_aman}\n\n"
                f"Hasil Triase: kategori={triage.kategori.value}, urgensi={triage.urgensi.value}\n\n"
                f"Konteks SOP Resmi:\n{sop_context}"
            )
            draft, in2, out2 = call_structured_interaction(
                client=client,
                model=model,
                system_instruction=prompts.draft_system_instruction,
                prompt_input=draft_input,
                response_model=DraftResult,
                temperature=0.2,
            )
            total_in += in2
            total_out += out2

            # Tahap 3b: Verifier / Anti-Hallucination & PII Leak Check
            verify_input = (
                f"Konteks SOP Resmi:\n{sop_context}\n\n"
                f"Draf Balasan yang Dihasilkan:\n{draft.model_dump_json(indent=2)}"
            )
            verification, in3, out3 = call_structured_interaction(
                client=client,
                model=model,
                system_instruction=prompts.verifier_system_instruction,
                prompt_input=verify_input,
                response_model=VerificationResult,
                temperature=0.0,
            )
            total_in += in3
            total_out += out3
        except LLMClientError:
            mode = "fallback"

    if draft is None:
        top_sop = retrieved[0]
        draft = DraftResult(
            sapaan_dan_empati="Halo, terima kasih telah menghubungi Layanan Akademik.",
            isi_jawaban=f"{top_sop.isi} [{top_sop.id}]",
            langkah_tindak_lanjut=[
                f"Silakan ikuti ketentuan pada [{top_sop.id}].",
                f"Unit penanggung jawab: {top_sop.unit_penanggung_jawab} (SLA {top_sop.sla_jam} jam).",
            ],
            kode_sop_dirujuk=[top_sop.id],
        )
        verification = VerificationResult(
            didukung_sop=True,
            bebas_pii=True,
            temuan_masalah="Draf disusun langsung dari kutipan SOP teratas (mode fallback).",
            status_akhir="ESKALASI_ADMIN" if triage.butuh_eskalasi_manusia else "SIAP_KIRIM",
        )

    assert verification is not None
    needs_escalation = (
        triage.butuh_eskalasi_manusia
        or not verification.didukung_sop
        or not verification.bebas_pii
        or verification.status_akhir == "ESKALASI_ADMIN"
    )
    status_final = "ESKALASI_ADMIN" if needs_escalation else "SIAP_KIRIM"
    langkah_txt = "\n".join(f"- {step}" for step in draft.langkah_tindak_lanjut)
    pesan_final = f"{draft.sapaan_dan_empati}\n\n{draft.isi_jawaban}\n\nLangkah selanjutnya:\n{langkah_txt}"

    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
    cost = estimate_request_cost_usd(model, total_in, total_out)

    return PipelineOutput(
        prompt_version=prompts.version,
        security=sec,
        triage=triage,
        retrieved_sops=retrieved,
        draft=draft,
        verification=verification,
        status_final=status_final,
        pesan_final=pesan_final,
        usage=UsageMetrics(
            model=model,
            input_tokens=total_in,
            output_tokens=total_out,
            total_tokens=total_in + total_out,
            latensi_ms=elapsed_ms,
            estimasi_biaya_usd=cost,
            mode_eksekusi=mode,
        ),
    )
