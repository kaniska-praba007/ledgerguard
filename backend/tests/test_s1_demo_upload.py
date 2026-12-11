import json

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.models import Document
from app.db.session import get_session
from app.main import app
from app.scripts import demo_upload, seed
from tests.rule_helpers import PACKS


@pytest.mark.parametrize("bill_set", sorted(demo_upload.SETS))
def test_rq01_demo_upload_is_repeatable(engine, capsys, bill_set):
    def override():
        with Session(engine) as s:
            yield s

    with Session(engine) as s:
        cid, _ = seed.seed(s, PACKS)  # the client `just demo-upload-hosur` points at
    app.dependency_overrides[get_session] = override
    try:
        demo_upload.upload(TestClient(app), cid, process=False, bill_set=bill_set)
        demo_upload.upload(TestClient(app), cid, process=False, bill_set=bill_set)
    finally:
        app.dependency_overrides.clear()
    with Session(engine) as s:
        names = [d.original_filename for d in s.exec(select(Document).order_by(Document.id))]
    assert names == list(demo_upload.SETS[bill_set][1])
    assert capsys.readouterr().out.count("(already there)") == 3


def test_s1_hosur_demo_upload_includes_bill_0457():
    folder, bills = demo_upload.SETS["hosur"]
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    by_pdf = {b["files"]["pdf"]: b for b in manifest["bills"]}
    assert all(name in by_pdf for name in bills)
    numbers = {by_pdf[n]["fields"]["invoice_number"] for n in bills}
    assert "0457" in numbers
