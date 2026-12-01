"""Kalkulator biaya operasional & analisis trade-off token input vs output (Modul 13)."""

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class ModelPricing:
    model_id: str
    label: str
    input_usd_per_1m: float
    output_usd_per_1m: float
    catatan: str


# Tarif referensi per 1 juta token (USD) untuk simulasi perencanaan biaya
MODEL_PRICING_TABLE: Dict[str, ModelPricing] = {
    "gemini-3.1-flash-lite": ModelPricing(
        model_id="gemini-3.1-flash-lite",
        label="Gemini 3.1 Flash-Lite (Aktif — Cepat & Hemat)",
        input_usd_per_1m=0.075,
        output_usd_per_1m=0.30,
        catatan="Output 4x lebih mahal dari input; ideal untuk triase, draf RAG, dan verifikasi cepat.",
    ),
    "gemini-3.5-flash-lite": ModelPricing(
        model_id="gemini-3.5-flash-lite",
        label="Gemini 3.5 Flash-Lite",
        input_usd_per_1m=0.10,
        output_usd_per_1m=0.40,
        catatan="Alternatif throughput tinggi dengan biaya sangat rendah.",
    ),
    "gemini-4-hydrogen": ModelPricing(
        model_id="gemini-4-hydrogen",
        label="Gemini 4 Hydrogen (Menengah)",
        input_usd_per_1m=0.30,
        output_usd_per_1m=1.20,
        catatan="Keseimbangan penalaran & biaya; cocok jika perlu routing untuk kasus kompleks.",
    ),
}

USD_TO_IDR = 16000


def estimate_request_cost_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
) -> float:
    """Menghitung estimasi biaya 1 eksekusi berdasarkan asimetri tarif input vs output."""
    pricing = MODEL_PRICING_TABLE.get(model, MODEL_PRICING_TABLE["gemini-3.1-flash-lite"])
    input_cost = (input_tokens / 1_000_000) * pricing.input_usd_per_1m
    output_cost = (output_tokens / 1_000_000) * pricing.output_usd_per_1m
    return round(input_cost + output_cost, 6)


def simulate_monthly_budget(
    monthly_tickets: int,
    avg_input_tokens_per_ticket: int,
    avg_output_tokens_per_ticket: int,
    model: str,
    calls_per_ticket: int = 3,
) -> Dict:
    """Menghitung proyeksi biaya bulanan untuk skenario volume tiket tertentu."""
    pricing = MODEL_PRICING_TABLE.get(model, MODEL_PRICING_TABLE["gemini-3.1-flash-lite"])
    total_input = monthly_tickets * avg_input_tokens_per_ticket * calls_per_ticket
    total_output = monthly_tickets * avg_output_tokens_per_ticket * calls_per_ticket

    input_cost_usd = (total_input / 1_000_000) * pricing.input_usd_per_1m
    output_cost_usd = (total_output / 1_000_000) * pricing.output_usd_per_1m
    total_usd = input_cost_usd + output_cost_usd

    return {
        "model": model,
        "monthly_tickets": monthly_tickets,
        "calls_per_ticket": calls_per_ticket,
        "total_input_tokens": total_input,
        "total_output_tokens": total_output,
        "input_cost_usd": round(input_cost_usd, 4),
        "output_cost_usd": round(output_cost_usd, 4),
        "total_cost_usd": round(total_usd, 4),
        "total_cost_idr": round(total_usd * USD_TO_IDR, 0),
        "output_share_pct": round((output_cost_usd / total_usd * 100) if total_usd > 0 else 0.0, 1),
    }


def compare_scenarios(
    avg_input_tokens_per_call: int = 1100,
    avg_output_tokens_per_call: int = 280,
) -> List[Dict]:
    """Menghasilkan matriks perbandingan biaya lintas volume (1k, 10k, 50k tiket/bulan)."""
    rows: List[Dict] = []
    for vol in (1_000, 10_000, 50_000):
        for model_id in ("gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-4-hydrogen"):
            rows.append(
                simulate_monthly_budget(
                    monthly_tickets=vol,
                    avg_input_tokens_per_ticket=avg_input_tokens_per_call,
                    avg_output_tokens_per_ticket=avg_output_tokens_per_call,
                    model=model_id,
                    calls_per_ticket=3,
                )
            )
    return rows
