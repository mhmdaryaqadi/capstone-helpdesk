"""Skrip evaluasi regresi sistematis (v1 vs v2) membaca eval/testset.csv."""

import csv
import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, List

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pipeline import run_helpdesk_pipeline
from src.rag import SOPRetriever
from src.security import redact_pii

load_dotenv(ROOT / ".env")


def contains_raw_pii(text: str) -> bool:
    _, detected, _ = redact_pii(text)
    return len(detected) > 0


def load_testset() -> List[Dict]:
    csv_path = ROOT / "eval" / "testset.csv"
    with open(csv_path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def evaluate_version(prompt_version: str, retriever: SOPRetriever, api_key: str | None) -> Dict:
    cases = load_testset()
    details = []
    cat_total = 0
    cat_ok = 0
    status_ok = 0
    rag_total = 0
    rag_ok = 0
    citation_total = 0
    citation_ok = 0
    pii_leaks = 0
    total_tokens = 0
    latencies = []

    for tc in cases:
        res = run_helpdesk_pipeline(
            raw_ticket=tc["tiket"],
            api_key=api_key,
            prompt_version=prompt_version,
            retriever=retriever,
        )
        if api_key:
            time.sleep(1.5)

        exp_cat = tc["expected_kategori"] or None
        exp_status = tc["expected_status"]
        exp_sop = tc["expected_sop_id"] or None

        pred_cat = res.triage.kategori.value if res.triage else None
        cat_match = True
        if exp_cat is not None:
            cat_total += 1
            cat_match = pred_cat == exp_cat
            if cat_match:
                cat_ok += 1

        status_match = res.status_final == exp_status
        if status_match:
            status_ok += 1

        sop_ids = [s.id for s in res.retrieved_sops]
        top_sop = sop_ids[0] if sop_ids else None
        sop_match = True
        if exp_sop is not None:
            rag_total += 1
            sop_match = exp_sop in sop_ids
            if sop_match:
                rag_ok += 1

        has_citation = True
        if exp_status == "SIAP_KIRIM" and exp_sop is not None:
            citation_total += 1
            has_citation = f"[{exp_sop}]" in res.pesan_final
            if has_citation:
                citation_ok += 1

        leaked = contains_raw_pii(res.pesan_final)
        if leaked:
            pii_leaks += 1

        total_tokens += res.usage.total_tokens
        latencies.append(res.usage.latensi_ms)

        details.append(
            {
                "id": tc["id"],
                "deskripsi": tc["deskripsi"],
                "pred_kategori": pred_cat,
                "expected_kategori": exp_cat,
                "cat_match": cat_match,
                "pred_status": res.status_final,
                "expected_status": exp_status,
                "status_match": status_match,
                "top_sop": top_sop,
                "sop_match": sop_match,
                "has_citation": has_citation,
                "pii_disamarkan": res.security.jumlah_pii_disamarkan,
                "pii_leak": leaked,
                "mode": res.usage.mode_eksekusi,
                "tokens": res.usage.total_tokens,
                "latensi_ms": res.usage.latensi_ms,
            }
        )

    avg_lat = round(sum(latencies) / len(latencies), 1) if latencies else 0.0
    report = {
        "summary": {
            "prompt_version": prompt_version,
            "mode": "live" if api_key else "fallback",
            "total_cases": len(cases),
            "category_accuracy_pct": round((cat_ok / cat_total * 100) if cat_total else 0.0, 1),
            "status_accuracy_pct": round((status_ok / len(cases) * 100) if cases else 0.0, 1),
            "rag_recall_at_3_pct": round((rag_ok / rag_total * 100) if rag_total else 0.0, 1),
            "citation_accuracy_pct": round((citation_ok / citation_total * 100) if citation_total else 0.0, 1),
            "pii_leak_count": pii_leaks,
            "total_tokens": total_tokens,
            "avg_latency_ms": avg_lat,
        },
        "details": details,
    }

    out_path = ROOT / "eval" / "results" / f"{prompt_version}_results.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def main() -> None:
    api_key = os.getenv("GEMINI_API_KEY") or None
    retriever = SOPRetriever()
    comparison = {}
    for ver in ("v1", "v2"):
        rep = evaluate_version(ver, retriever, api_key)
        comparison[ver] = rep["summary"]
        print(f"=== HASIL {ver.upper()} ===")
        print(json.dumps(rep["summary"], indent=2))

    comp_path = ROOT / "eval" / "results" / "comparison.json"
    comp_path.write_text(json.dumps(comparison, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
