from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.models import Client, Document
from app.db.session import get_session
from app.main import app
from app.scripts import demo_upload


def test_rq01_demo_upload_is_repeatable(engine, capsys):
    def override():
        with Session(engine) as s:
            yield s

    with Session(engine) as s:
        client = Client(name="Demo (synthetic)")
        s.add(client)
        s.commit()
        cid = client.id
    app.dependency_overrides[get_session] = override
    try:
        demo_upload.upload(TestClient(app), cid, process=False)
        demo_upload.upload(TestClient(app), cid, process=False)
    finally:
        app.dependency_overrides.clear()
    with Session(engine) as s:
        names = [d.original_filename for d in s.exec(select(Document).order_by(Document.id))]
    assert names == list(demo_upload.BILLS)
    assert capsys.readouterr().out.count("(already there)") == 3
