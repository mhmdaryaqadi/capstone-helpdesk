"""Registri versi prompt yang membaca artefak terversi dari prompts/v1/ dan prompts/v2/."""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict

PROMPTS_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class PromptVersion:
    version: str
    changelog: str
    triage_system_instruction: str
    draft_system_instruction: str
    verifier_system_instruction: str


def _load_version(version: str, changelog: str) -> PromptVersion:
    vdir = PROMPTS_DIR / version
    return PromptVersion(
        version=version,
        changelog=changelog,
        triage_system_instruction=(vdir / "triage.txt").read_text(encoding="utf-8").strip(),
        draft_system_instruction=(vdir / "draft.txt").read_text(encoding="utf-8").strip(),
        verifier_system_instruction=(vdir / "verifier.txt").read_text(encoding="utf-8").strip(),
    )


PROMPT_VERSIONS: Dict[str, PromptVersion] = {
    "v1": _load_version(
        "v1",
        "Baseline zero-shot tanpa contoh few-shot maupun aturan eskalasi/sitasi ketat.",
    ),
    "v2": _load_version(
        "v2",
        "Versi produksi: few-shot seimbang & selang-seling, aturan sitasi wajib, serta audit anti-halusinasi.",
    ),
}

DEFAULT_PROMPT_VERSION = "v2"


def get_prompt_version(version: str = DEFAULT_PROMPT_VERSION) -> PromptVersion:
    return PROMPT_VERSIONS.get(version, PROMPT_VERSIONS[DEFAULT_PROMPT_VERSION])
