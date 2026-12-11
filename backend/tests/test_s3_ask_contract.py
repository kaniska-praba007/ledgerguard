"""S3 PR 10.0: the contract for Ask Kaaval and the AI-written marker. Answers are PR 10a."""

from typing import get_args

import pytest
from pydantic import ValidationError

from app.api.models import story as m
from tests.test_s2_contract import _model_fields, _ts_interfaces


@pytest.mark.parametrize(
    "model",
    [m.AiFact, m.AiWritten, m.Draft, m.Explanation, m.AskIn, m.Refusal, m.Answer],
)
def test_s3_ask_contract_matches_types_ts(model):
    assert _model_fields(model) == _ts_interfaces()[model.__name__]


def test_s3_ask_refusal_reasons():
    assert get_args(m.RefusalReason) == (
        "itc_eligibility",
        "legal_advice",
        "filing",
        "out_of_scope",
    )


@pytest.mark.parametrize("question", ["", "   ", "x" * 501])
def test_s3_ask_question_is_bounded(question):
    with pytest.raises(ValidationError):
        m.AskIn(question=question)
