"""Make a fresh copy of the sample business (Sri Murugan Stores, synthetic) from
data/synthetic/sms-2026-11, through the same code real data goes through: the rules,
`receive_import` and `reconcile`. No model is called: each bill's reading is copied from its
manifest and labelled `synthetic-manifest`.

Every load is a new business (`sri-murugan-run-N`), so it can be run any number of times. The files
themselves are stored once in `originals`, however many copies point at them. Only the newest
KEEP_COPIES copies stay usable; older ones are retired, and their rows are kept.

Everything happens in the caller's transaction (the caller commits).
"""

import json
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Any

from sqlmodel import Session, select

from app.audit.chain import append_event, doc_chain_id
from app.db.enums import (
    ActorType,
    AuditEventType,
    DataBadge,
    DocType,
    ImportKind,
    Role,
    StorageBackend,
)
from app.db.models import (
    CaFlag,
    Client,
    Document,
    Extraction,
    Passport,
    Supplier,
    User,
    utcnow,
)
from app.passports.imports import receive_import
from app.passports.reconcile import reconcile
from app.rules.matching import number_key
from app.rules.packs import REPO_ROOT, PackRegistry
from app.rules.service import evaluate_extraction
from app.storage import put_original

SAMPLE_DIR = REPO_ROOT / "data" / "synthetic" / "sms-2026-11"
KEEP_COPIES = 10
ROLES = {
    "owner": Role.OWNER,
    "family": Role.FAMILY,
    "bookkeeper": Role.BOOKKEEPER,
    "ca": Role.ACCOUNTANT,
}
MODEL_NAME = "synthetic-manifest"  # not a model: the reading is the manifest's own


def read_manifest(sample_dir: Path = SAMPLE_DIR) -> dict[str, Any]:
    return json.loads((sample_dir / "manifest.json").read_text("utf-8"))


def _checked(path: Path, expected: str) -> bytes:
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path.name} does not match the SHA-256 in its manifest")
    return data


def _bill_source(entry: dict, sample_dir: Path) -> tuple[dict, bytes]:
    """The bill's ground truth and file, from this set or the one it is reused from."""
    folder = sample_dir
    source = entry
    if "from" in entry:
        folder = sample_dir.parent / entry["from"]
        source = next(b for b in read_manifest(folder)["bills"] if b["id"] == entry["id"])
    files = source["files"]
    return source, _checked(folder / files["html"], files["html_sha256"])


def _field(value: Any) -> dict[str, Any]:
    return {"value": value, "confidence": 1.0, "uncertain": False}


def _store_bill(
    session: Session, client: Client, entry: dict, sample_dir: Path, packs: PackRegistry
) -> Document:
    source, data = _bill_source(entry, sample_dir)
    digest = put_original(session, data)
    document = Document(
        client_id=client.id,
        sha256=digest,
        mime="text/html",
        size=len(data),
        original_filename=source["files"]["html"],
        storage_backend=StorageBackend.SHARED.value,
        storage_key=digest,
        channel="sample",
        received_on=date.fromisoformat(entry["received_on"]),
        external_ref=entry["id"],
        badge=DataBadge.SAMPLE.value,
        source=entry["source"],
    )
    session.add(document)
    session.flush()
    append_event(
        session,
        chain_id=doc_chain_id(document.id),
        client_id=client.id,
        event_type=AuditEventType.DOCUMENT_UPLOADED,
        actor_type=ActorType.SYSTEM,
        actor_id="sample-loader",
        payload={
            "document_id": document.id,
            "sha256": digest,
            "size": len(data),
            "mime": document.mime,
            "original_filename": document.original_filename,
            "channel": document.channel,
        },
    )
    fields = {k: _field(v) for k, v in source["fields"].items() if v is not None}
    fields["line_items"] = _field(
        [{k: _field(v) for k, v in line.items()} for line in source["line_items"]]
    )
    extraction = Extraction(
        document_id=document.id,
        doc_type=DocType.INVOICE.value,
        fields=fields,
        model_name=MODEL_NAME,
        prompt_version="none",
    )
    session.add(extraction)
    session.flush()
    evaluate_extraction(
        session, extraction.id, packs, evaluated_on=packs.settings_date(), actor_id="sample-loader"
    )
    return document


def _name_cases(session: Session, client: Client, manifest: dict, documents: dict, packs) -> None:
    """Give the cases reconcile opened the ids the story uses."""
    passports = list(session.exec(select(Passport).where(Passport.client_id == client.id)))
    tolerances = packs.resolve(
        "gst.tolerances", packs.settings_date(), evaluated_on=packs.settings_date()
    )
    for case in manifest["case_ids"]:
        if "bill" in case:
            subject = f"{case['kind']}:bill:{documents[case['bill']].id}"
            found = [p for p in passports if p.subject_ref == subject]
        else:
            part = f":{number_key(case['record'], tolerances).text}:"
            found = [
                p
                for p in passports
                if p.subject_ref.startswith("2b:record:") and part in p.subject_ref
            ]
        if len(found) != 1:
            raise RuntimeError(f"expected one case for {case['id']}, found {len(found)}")
        found[0].external_ref = case["id"]
        session.add(found[0])


def _retire_old_copies(session: Session, sample_of: str) -> None:
    stmt = (
        select(Client)
        .where(Client.sample_of == sample_of, Client.retired_at.is_(None))
        .order_by(Client.copy_no.desc())
    )
    for old in list(session.exec(stmt))[KEEP_COPIES:]:
        old.retired_at = utcnow()
        session.add(old)


def load_sample(session: Session, packs: PackRegistry, sample_dir: Path = SAMPLE_DIR) -> Client:
    manifest = read_manifest(sample_dir)
    about = manifest["business"]
    numbers = session.exec(select(Client.copy_no).where(Client.sample_of == about["id"]))
    copy_no = max((n for n in numbers if n is not None), default=0) + 1
    client = Client(
        slug=f"{about['id']}-run-{copy_no}",
        sample_of=about["id"],
        copy_no=copy_no,
        is_sample=True,
        name=about["name"],
        gstin=about["gstin"],
        state_code=about["state_code"],
        default_filing_frequency=about["filing_frequency"],
        town=about["town"],
        state_name=about["state"],
        scheme=about["scheme"],
    )
    session.add(client)
    session.flush()

    users = {}
    for p in manifest["people"]:
        user = User(
            client_id=client.id,
            slug=p["id"],
            name=p["name"],
            role=ROLES[p["role"]].value,
            lang=p["lang"],
        )
        session.add(user)
        users[p["id"]] = user
    for s in manifest["suppliers"]:
        session.add(
            Supplier(
                client_id=client.id,
                slug=s["id"],
                gstin=s["gstin"],
                name=s["name"],
                city=s["city"],
                state=s["state"],
                lang=s["lang"],
                wa_number=s["wa_number"],
                filing_frequency=s["filing_frequency"],
            )
        )
    session.flush()

    documents = {
        entry["id"]: _store_bill(session, client, entry, sample_dir, packs)
        for entry in manifest["bills"]
    }
    for item in manifest["imports"]:
        receive_import(
            session,
            client,
            kind=ImportKind(item["kind"]),
            period=item["period"],
            filename=item["file"],
            data=_checked(sample_dir / item["file"], item["sha256"]),
            received_on=date.fromisoformat(item["received_on"]),
            received_by=users[item["by"]],
            badge=DataBadge.SAMPLE,
            packs=packs,
            evaluated_on=packs.settings_date(),
            shared=True,
            external_ref=item["id"],
        )
    for flag in manifest["ca_flags"]:
        session.add(
            CaFlag(
                client_id=client.id,
                external_ref=flag["id"],
                period=manifest["period"],
                document_id=documents[flag["bill"]].id,
                title=flag["title"],
                detail=flag["detail"],
                amount=Decimal(flag["amount"]),
                rule_ref=flag["rule_ref"],
                options=flag["options"],
                source=flag["source"],
                raised_on=date.fromisoformat(flag["raised_on"]),
            )
        )
    session.flush()
    for day in manifest["reconcile_on"]:
        reconcile(
            session,
            client,
            manifest["period"],
            date.fromisoformat(day),
            packs,
            actor_id="sample-loader",
        )
    _name_cases(session, client, manifest, documents, packs)
    _retire_old_copies(session, about["id"])
    session.flush()
    return client
