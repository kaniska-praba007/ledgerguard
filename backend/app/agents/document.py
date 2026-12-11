"""The document agent (RQ-04, RQ-05, K5): classify, extract with per-field confidence, run a second
pass on the fields that matter, run the six rules, and write one Decision Card.

LLMs read; code decides (non-negotiable 1). The model only classifies and copies values with a
confidence. Everything else is code: normalising, the `uncertain` flag (confidence below
`field_confidence_min`, a DESIGN_CHOICE pack value), the validators, the rules and the card.

Second pass (docs/14 §8): only money fields, GSTINs and HSN codes (`ESCALATE_FIELDS`), only when
their confidence is below `field_confidence_min` or a validator fails (GSTIN format/checksum,
invoice total, line arithmetic), using the escalation model. The second reading is independent
(it does not see the first). Policy for the result, per run:
  * second reading agrees with the first      -> keep the value, take the higher confidence
  * they differ and adopting every second value lowers the number of validator failures
                                              -> adopt the second values and their confidence
  * they differ otherwise                     -> keep the first value, mark it uncertain, take the
                                                 lower confidence. A person decides.
Abstaining is a correct output.
"""

import copy
import json
import re
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from typing import Any

from app.agents import schemas
from app.agents.card import iso_z, seal
from app.agents.config import ModelConfig
from app.agents.fields import (
    DATE_FIELDS,
    ESCALATE_FIELDS,
    FLAT_FIELDS,
    GSTIN_FIELDS,
    LINE_ITEMS,
    NUMBER_FIELDS,
    RATE_FIELDS,
    YES_NO,
)
from app.agents.llm import DocPart, ModelClient
from app.agents.prompts import load_library
from app.agents.verifier import VerifyContext, verify_card
from app.api.models.documents import LINE_FIELD_NAMES
from app.db.enums import ActionType, Agent, AutonomyLevel, Confidence, DocType, RuleStatus
from app.rules.arithmetic import TOTAL_FIELDS, check_lines, check_total
from app.rules.base import TOLERANCES, RuleContext, RuleOutcome
from app.rules.gstin import check_gstin
from app.rules.service import run_rules
from app.runtime.port import DocumentRequest, DocumentRun, ExtractionDraft

CLASSIFY_PROMPT = "p-bill-classify-01"
EXTRACT_PROMPT = "p-bill-read-01"
ESCALATE_PROMPT = "p-bill-reread-01"
BANNED = "gst.banned_phrases"
LINE_PATH = re.compile(r"^line_items\[(\d+)\]\.(\w+)$")
LINE_ESCALATE = tuple(n for n in LINE_FIELD_NAMES if n in ESCALATE_FIELDS)
MONEY_NOISE = re.compile(r"[₹\s,]|^rs\.?|^inr", re.IGNORECASE)


def _sha(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _json_object(text: str) -> dict[str, Any] | None:
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def _confidence(raw: Any) -> float:
    try:
        c = Decimal(str(raw))
    except InvalidOperation:
        return 0.0
    return float(min(max(c, Decimal(0)), Decimal(1))) if c.is_finite() else 0.0


def normalise(name: str, value: Any) -> tuple[str | None, bool]:
    """Tidy a copied value. Returns (value, parsed_ok); not parseable keeps the text, not ok."""
    if value is None:
        return None, True
    text = str(value).strip()
    if not text:
        return None, True
    if name in GSTIN_FIELDS:
        return text.replace(" ", "").upper(), True
    if name == "hsn_code":
        return text.replace(" ", "").replace(".", ""), True
    if name in DATE_FIELDS:
        try:
            return date.fromisoformat(text).isoformat(), True
        except ValueError:
            return text, False
    if name == "reverse_charge":
        flag = YES_NO.get(text.upper())
        return (flag, True) if flag else (text, False)
    if name in NUMBER_FIELDS:
        cleaned = MONEY_NOISE.sub("", text)
        if name in RATE_FIELDS:
            cleaned = cleaned.removesuffix("%")
        try:
            d = Decimal(cleaned)
        except InvalidOperation:
            return text, False
        return (format(d, "f"), True) if d.is_finite() else (text, False)
    return text, True


def make_entry(name: str, raw: Any, floor: Decimal) -> dict[str, Any]:
    raw = raw if isinstance(raw, Mapping) else {}
    value, ok = normalise(name, raw.get("value"))
    conf = _confidence(raw.get("confidence"))
    return {"value": value, "confidence": conf, "uncertain": (not ok) or Decimal(str(conf)) < floor}


def _get(fields: Mapping[str, Any], path: str) -> dict[str, Any] | None:
    m = LINE_PATH.match(path)
    if m:
        lines = (fields.get(LINE_ITEMS) or {}).get("value") or []
        i = int(m.group(1)) - 1
        return lines[i].get(m.group(2)) if 0 <= i < len(lines) else None
    return fields.get(path)


def _set(fields: dict[str, Any], path: str, entry: dict[str, Any]) -> None:
    m = LINE_PATH.match(path)
    if m:
        fields[LINE_ITEMS]["value"][int(m.group(1)) - 1][m.group(2)] = entry
    else:
        fields[path] = entry


def _field_name(path: str) -> str:
    m = LINE_PATH.match(path)
    return m.group(2) if m else path


def _entries(path: str, fields: Mapping[str, Any]) -> bool:
    return _get(fields, path) is not None


@dataclass
class _Pass:
    """Working state of one document run."""

    tools: list[dict[str, str]] = field(default_factory=list)
    raw: dict[str, str] = field(default_factory=dict)  # sha256 -> raw model text


class DocumentAgent:
    def __init__(
        self,
        client: ModelClient,
        config: ModelConfig,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        new_id: Callable[[], str] = lambda: f"dc-{uuid.uuid4().hex[:12]}",
    ) -> None:
        self.client, self.config, self.clock, self.new_id = client, config, clock, new_id

    # -- model calls ---------------------------------------------------------------------------
    def _call(self, st: _Pass, req: DocumentRequest, step, model, prompt_id, schema, user=None):
        resp = self.client.generate(
            step=step, model=model, system=load_library()[prompt_id].system,
            document=DocPart(req.mime, req.content), schema=schema, user=user,
        )  # fmt: skip
        key = _sha(resp.text)
        st.raw[key] = resp.text
        st.tools.append({
            "tool": f"model:{step}",
            "args_hash": _sha(f"{step}|{model}|{prompt_id}|{req.sha256}"),
            "result_ref": f"sha256:{key}",
        })  # fmt: skip
        return resp.text

    # -- validators ----------------------------------------------------------------------------
    @staticmethod
    def _validator_outcomes(ctx: RuleContext) -> list[RuleOutcome]:
        out = [o for n in GSTIN_FIELDS for o in check_gstin(ctx, n)]
        return [*out, check_total(ctx), *check_lines(ctx)]

    def _failures(self, req, doc_type, fields) -> list[RuleOutcome]:
        ctx = RuleContext(fields, doc_type, req.packs, req.evaluated_on)
        return [o for o in self._validator_outcomes(ctx) if o.status == RuleStatus.FAIL]

    def _triggers(self, req, doc_type, fields, floor) -> list[str]:
        paths: list[str] = []

        def add(p: str) -> None:
            if p not in paths and _entries(p, fields):
                paths.append(p)

        def low(entry: Mapping[str, Any] | None) -> bool:
            return bool(entry) and (entry["uncertain"] or Decimal(str(entry["confidence"])) < floor)

        for name in ESCALATE_FIELDS & set(FLAT_FIELDS):
            if low(fields.get(name)):
                add(name)
        lines = (fields.get(LINE_ITEMS) or {}).get("value") or []
        for i, line in enumerate(lines, start=1):
            for name in LINE_ESCALATE:
                if low(line.get(name)):
                    add(f"line_items[{i}].{name}")
        for o in self._failures(req, doc_type, fields):  # a validator failed: re-read its inputs
            if o.rule_id.startswith("GSTIN") and o.evidence_refs.get("field"):
                add(o.evidence_refs["field"])
            elif o.rule_id == "ARITHMETIC_TOTAL":
                for n in TOTAL_FIELDS:
                    add(n)
            elif o.rule_id == "ARITHMETIC_LINE":
                for n in ("unit_price", "taxable_value"):
                    add(f"line_items[{o.evidence_refs['line']}].{n}")
        return [p for p in paths if _field_name(p) in ESCALATE_FIELDS]

    # -- extraction ----------------------------------------------------------------------------
    def _extract(self, st, req, floor) -> dict[str, Any] | None:
        text = self._call(
            st, req, "extract", self.config.extract, EXTRACT_PROMPT, schemas.EXTRACT_SCHEMA
        )
        data = _json_object(text)
        if data is None or not isinstance(data.get("fields"), Mapping):
            return None
        fields = {n: make_entry(n, data["fields"].get(n), floor) for n in FLAT_FIELDS}
        lines = [
            {n: make_entry(n, ln.get(n), floor) for n in LINE_FIELD_NAMES}
            for ln in data.get(LINE_ITEMS) or []
            if isinstance(ln, Mapping)
        ]
        if lines:
            confs = [e["confidence"] for ln in lines for e in ln.values()]
            fields[LINE_ITEMS] = {
                "value": lines,
                "confidence": min(confs),
                "uncertain": any(e["uncertain"] for ln in lines for e in ln.values()),
            }
        return fields

    def _second_pass(self, st, req, doc_type, fields, floor, paths) -> dict[str, Any]:
        text = self._call(
            st, req, "escalate", self.config.escalate, ESCALATE_PROMPT, schemas.ESCALATE_SCHEMA,
            user=json.dumps({"paths": paths}),
        )  # fmt: skip
        data = _json_object(text) or {}
        second = {
            r["path"]: make_entry(_field_name(r["path"]), r, floor)
            for r in data.get("fields") or []
            if isinstance(r, Mapping) and r.get("path") in paths
        }
        differ = [p for p, e in second.items() if e["value"] != _get(fields, p)["value"]]
        candidate = copy.deepcopy(fields)
        for p in differ:
            _set(candidate, p, second[p])
        adopt = bool(differ) and len(self._failures(req, doc_type, candidate)) < len(
            self._failures(req, doc_type, fields)
        )
        out = copy.deepcopy(fields)
        for p, e2 in second.items():
            e1 = _get(out, p)
            if p in differ and adopt:
                _set(out, p, e2)
            elif p in differ:
                conf = min(e1["confidence"], e2["confidence"])
                _set(out, p, {**e1, "confidence": conf, "uncertain": True})
            else:  # agreement: the higher confidence stands
                conf = max(e1["confidence"], e2["confidence"])
                unsure = e1["uncertain"] and Decimal(str(conf)) < floor
                _set(out, p, {**e1, "confidence": conf, "uncertain": unsure})
        if LINE_ITEMS in out:  # keep the list-level confidence in step with its lines
            rows = out[LINE_ITEMS]["value"]
            out[LINE_ITEMS]["confidence"] = min(e["confidence"] for r in rows for e in r.values())
            out[LINE_ITEMS]["uncertain"] = any(e["uncertain"] for r in rows for e in r.values())
        return out

    # -- the run -------------------------------------------------------------------------------
    def run(self, req: DocumentRequest) -> DocumentRun:
        tol = req.packs.resolve(TOLERANCES, req.evaluated_on, evaluated_on=req.evaluated_on)
        floor = Decimal(tol.value["field_confidence_min"])
        st = _Pass()
        cls_text = self._call(
            st, req, "classify", self.config.extract, CLASSIFY_PROMPT, schemas.CLASSIFY_SCHEMA
        )
        cls = _json_object(cls_text) or {}
        doc_type = cls.get("doc_type")
        cls_conf = Decimal(str(_confidence(cls.get("confidence"))))
        classification = {"doc_type": doc_type, "confidence": str(cls_conf)}
        valid = {d.value for d in DocType}
        if doc_type not in valid or cls_conf < floor:
            return self._finish(
                req, st, None, None, [], classification,
                abstain="The document could not be classified with enough confidence.",
                prompt=CLASSIFY_PROMPT,
            )  # fmt: skip
        if doc_type == DocType.NOT_INVOICE.value:
            return self._finish(req, st, doc_type, None, [], classification, prompt=CLASSIFY_PROMPT)

        fields = self._extract(st, req, floor)
        if fields is None:
            return self._finish(
                req, st, doc_type, None, [], classification,
                abstain="The extraction output could not be read.", prompt=EXTRACT_PROMPT,
            )  # fmt: skip
        paths = self._triggers(req, doc_type, fields, floor)
        if paths:
            fields = self._second_pass(st, req, doc_type, fields, floor, paths)
        ctx = RuleContext(fields, doc_type, req.packs, req.evaluated_on)
        outcomes = run_rules(ctx, req.others)
        classification["escalated_paths"] = paths
        return self._finish(
            req, st, doc_type, fields, outcomes, classification, prompt=EXTRACT_PROMPT
        )

    # -- the card ------------------------------------------------------------------------------
    def _finish(
        self, req, st, doc_type, fields, outcomes, classification, *, prompt, abstain=None
    ) -> DocumentRun:
        banned = req.packs.resolve(BANNED, req.evaluated_on, evaluated_on=req.evaluated_on)
        doc_ref = f"doc:{req.document_id}"
        claims: list[dict[str, Any]] = []
        failing = [o for o in outcomes if o.status == RuleStatus.FAIL]
        unsure = [o for o in outcomes if o.status == RuleStatus.UNCERTAIN]
        params: dict[str, Any] | None = None

        if abstain:
            action, level, conf = ActionType.ABSTAIN, AutonomyLevel.L0, Confidence.UNCERTAIN
            claims.append({"text": abstain, "cites": [doc_ref]})
        elif doc_type == DocType.NOT_INVOICE.value:
            action, level, conf = ActionType.NO_ACTION, AutonomyLevel.L0, Confidence.UNCERTAIN
            claims.append({
                "text": "The document was classified as not an invoice; "
                "no fields were extracted and no rules were run.",
                "cites": [doc_ref],
            })  # fmt: skip
        else:
            claims.append(
                {"text": f"The document was classified as {doc_type}.", "cites": [doc_ref]}
            )
            for o in [*failing, *unsure]:
                text = o.message
                if o.expected and o.actual:
                    text += f" Expected {o.expected}; actual {o.actual}."
                claims.append({"text": text, "cites": [f"rule:{o.rule_id}", doc_ref]})
            if failing:
                action, level = ActionType.OPEN_PASSPORT, AutonomyLevel.L1
                params = {"rule_ids": sorted({o.rule_id for o in failing})}
                conf = (
                    Confidence.NEEDS_PROFESSIONAL_REVIEW
                    if any(o.hedged for o in failing)
                    else Confidence.RULE_VERIFIED
                )
            elif unsure:
                action, level, conf = ActionType.ASK_OWNER, AutonomyLevel.L1, Confidence.UNCERTAIN
                params = {"rule_ids": sorted({o.rule_id for o in unsure})}
            else:
                action, level = ActionType.NO_ACTION, AutonomyLevel.L0
                conf = (
                    Confidence.UNCERTAIN
                    if any(o.hedged for o in outcomes)
                    else Confidence.RULE_VERIFIED
                )

        versions: dict[str, int] = {banned.pack: banned.version}
        for o in outcomes:
            for p in o.packs:
                versions[p.pack] = p.version
        evidence = [doc_ref, *sorted({f"rule:{o.rule_id}" for o in outcomes})]
        model_name = self.config.extract
        raw_ref = st.tools[-1]["result_ref"]
        for t in st.tools:  # the extraction answer is the card's main model output
            if t["tool"] == "model:extract":
                raw_ref = t["result_ref"]
        proposed: dict[str, Any] = {"type": action.value}
        if params:
            proposed["params"] = params
        draft = {
            "decision_id": self.new_id(),
            "passport_id": None,
            "ts": iso_z(self.clock()),
            "agent": Agent.DOCUMENT.value,
            "autonomy_level": level.value,
            "inputs": {"evidence_ids": evidence, "rule_pack_versions": versions},
            "tools_called": st.tools,
            "proposed_action": proposed,
            "rationale": {"claims": claims},
            "confidence": conf.value,
            "verifier": dict.fromkeys(
                (
                    "schema_ok",
                    "citations_valid",
                    "action_in_allowed_set",
                    "linter_ok",
                    "arithmetic_recomputed",
                ),
                False,
            ),  # fmt: skip
            "approval": {"required": False, "by": None, "at": None},
            "model": {
                "name": model_name,
                "prompt_version": prompt,
                "prompt_sha256": load_library()[prompt].sha256,
                "temperature": 0,
                "raw_output_ref": raw_ref,
            },
            "prev_hash": req.prev_card_hash,
            "hash": "",
        }
        vctx = VerifyContext(
            document_id=req.document_id,
            fields=fields or {},
            outcomes=list(outcomes),
            banned_phrases=banned.value["phrases"],
            classification=doc_type,
        )
        report = verify_card(draft, vctx)
        draft["verifier"] = dict(report.flags)
        card = seal(draft)
        extraction = None
        if fields is not None and doc_type is not None:
            extraction = ExtractionDraft(doc_type, fields, model_name, prompt)
        return DocumentRun(card, extraction, st.raw, classification)
