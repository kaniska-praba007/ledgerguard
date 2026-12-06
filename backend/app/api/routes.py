"""Contract routes. Bodies are 501 stubs until the slice that implements them, so the OpenAPI
document (and `just types`) already shows the response shapes lane C builds against."""

from fastapi import APIRouter, HTTPException, UploadFile

from app.api.models.decision_card import DecisionCardOut
from app.api.models.documents import DocumentOut, ExtractionOut, UploadBatchResponse
from app.api.models.passports import ApprovalOut, LineageOut, PassportOut

router = APIRouter()


def _stub(slice_: str) -> HTTPException:
    return HTTPException(status_code=501, detail=f"Contract only; implemented in {slice_}")


@router.post("/documents", response_model=UploadBatchResponse, tags=["documents"])
def upload_documents(files: list[UploadFile]) -> UploadBatchResponse:
    raise _stub("S0 PR-1b")


@router.get("/documents", response_model=list[DocumentOut], tags=["documents"])
def list_documents() -> list[DocumentOut]:
    raise _stub("S0 PR-1b")


@router.get("/documents/{document_id}", response_model=DocumentOut, tags=["documents"])
def get_document(document_id: int) -> DocumentOut:
    raise _stub("S0 PR-1b")


@router.get(
    "/documents/{document_id}/extractions", response_model=list[ExtractionOut], tags=["documents"]
)
def list_extractions(document_id: int) -> list[ExtractionOut]:
    raise _stub("S1")


@router.get("/passports", response_model=list[PassportOut], tags=["passports"])
def list_passports() -> list[PassportOut]:
    raise _stub("S1")


@router.get("/passports/{ref}", response_model=PassportOut, tags=["passports"])
def get_passport(ref: str) -> PassportOut:
    raise _stub("S1")


@router.get("/passports/{ref}/lineage", response_model=LineageOut, tags=["passports"])
def get_lineage(ref: str) -> LineageOut:
    raise _stub("S1")


@router.get("/passports/{ref}/approvals", response_model=list[ApprovalOut], tags=["passports"])
def list_approvals(ref: str) -> list[ApprovalOut]:
    raise _stub("S3")


@router.get("/decision-cards/{decision_id}", response_model=DecisionCardOut, tags=["agents"])
def get_decision_card(decision_id: str) -> DecisionCardOut:
    raise _stub("S1")
