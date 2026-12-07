import os
from dataclasses import dataclass


class ModelNotConfigured(Exception):
    pass


@dataclass(frozen=True)
class ModelConfig:
    extract: str  # first-pass model, from GEMINI_MODEL_EXTRACT
    escalate: str  # second-pass model, from GEMINI_MODEL_ESCALATE

    @classmethod
    def from_env(cls) -> "ModelConfig":
        extract, escalate = (
            os.environ.get("GEMINI_MODEL_EXTRACT"),
            os.environ.get("GEMINI_MODEL_ESCALATE"),
        )
        if not extract or not escalate:
            raise ModelNotConfigured("set GEMINI_MODEL_EXTRACT and GEMINI_MODEL_ESCALATE")
        return cls(extract=extract, escalate=escalate)
