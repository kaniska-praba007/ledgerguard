"""The GSTIN check contract (S2, PR 9.0). The frontend takes these types from the generated
api-types.ts (`just types`).

A check is information for a person to confirm. It never changes a rule result, a figure or a
case, and says nothing about ITC.
"""

from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.api.models.story import Contract, IsoDate

# What is sent is tidied before it is looked at; a wrong length is answered, not rejected.
GstinInput = Annotated[
    str, StringConstraints(strip_whitespace=True, to_upper=True, min_length=1, max_length=20)
]
GstinSubject = Literal["own_business", "supplier_on_bill"]
GstinSource = Literal["live", "test", "offline"]
GstinOutcome = Literal["found", "not_found", "not_checked"]
GstinReason = Literal[
    "bad_format",  # wrong length or characters: nothing to look up
    "offline_only",  # no provider is set up: only the format and check character were looked at
    "sample_data",  # sample data is never sent to the live provider
    "consent_needed",  # show `consentNotice`, then ask again with its id
    "daily_limit_reached",
    "not_in_test_data",  # the provider's test service knows only its own examples
    "provider_unavailable",
]


class GstinCheckIn(Contract):
    business_id: str
    gstin: GstinInput
    subject: GstinSubject = Field(
        description="own_business: the GSTIN the person typed about their business at onboarding. "
        "supplier_on_bill: the supplier GSTIN read from a bill this business uploaded."
    )
    document_id: int | None = Field(
        default=None, description="The bill. Required for supplier_on_bill."
    )
    consent_id: str | None = Field(
        default=None, description="The id of the consent notice the person agreed to."
    )
    pincode: str | None = Field(
        default=None,
        pattern=r"^[1-9][0-9]{5}$",
        description="Optional, from the onboarding address. Used only to compare its State with "
        "the GSTIN's; not stored and not sent anywhere.",
    )


class ConsentNotice(Contract):
    id: str
    text: str


class GstinCheckOut(Contract):
    gstin: str
    source: GstinSource = Field(description="Show this label next to the result.")
    outcome: GstinOutcome
    checked_on: IsoDate
    cached: bool
    format_ok: bool
    check_digit_ok: bool | None = Field(
        default=None,
        description="Absent when the format is wrong. The algorithm is UNVERIFIED, so a mismatch "
        "is a reason to look again, not proof the GSTIN is wrong.",
    )
    state_code: str | None = None
    state_name: str | None = None
    legal_name: str | None = None
    trade_name: str | None = None
    registration_status: str | None = Field(
        default=None, description="As the provider words it, e.g. Active or Cancelled."
    )
    reason: GstinReason | None = Field(default=None, description="Why the registry was not asked.")
    consent_notice: ConsentNotice | None = None
    address_matches: bool | None = Field(
        default=None,
        description="Is the pincode in the GSTIN's State, going by the India Post directory "
        "(UNVERIFIED copy)? Absent without a pincode, or when the pincode is not in it. false is "
        "a reason to ask the person to look again.",
    )
