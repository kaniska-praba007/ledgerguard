from pydantic import BaseModel, computed_field

from app.db.enums import PackStatus


class PackRef(BaseModel):
    """Which rule-pack version produced a result (K1, K2)."""

    id: str
    version: int
    status: PackStatus

    @computed_field
    @property
    def hedged(self) -> bool:
        """UNVERIFIED packs may only show hedged wording and cannot close a passport alone."""
        return self.status == PackStatus.UNVERIFIED
