"""S3: possessives, and every "Why?" wording present in every language."""

import pytest

from app.agents.month_steps import possessive
from app.passports.why_story import CLAUSES, _texts


def test_s3_possessive_of_a_name_ending_in_s():
    assert possessive("Nandi Paint Distributors") == "Nandi Paint Distributors'"
    assert possessive("Prakash") == "Prakash's"


@pytest.mark.parametrize("lang", ["en", "ta", "kn", "hi"])
def test_s3_why_has_three_clauses_for_every_kind_in_every_language(lang):
    texts = _texts()
    assert set(texts[lang]) == set(texts["en"])
    assert all(set(clauses) == set(CLAUSES) for clauses in texts[lang].values())
