"""The bot says Kaaval's own questions in the chat's language, and starts in English."""

import pytest

from app.agents.month_steps import possessive
from app.channels import bot
from app.channels.lines import localize

# The English lines exactly as the agent steps write them (month_steps, ca_routing, learning).
LINES = {
    "ims": "No bill in the books for this record; suggest reject. If nobody acts, it counts as "
    "accepted.",
    "chase": f"Bill 0457 is not in {possessive('Nandi Paint Distributors')} filing; "
    "the cut-off is 11-12-2026.",
    "gstin_chase": "The GSTIN on bill A-117 fails its check.",
    "rate": "The rate on bill A-045 differs from the rate list.",
    "tiles": "Floor tiles on bill HTH-094 from Hosur Tile House: are they for sale, or for the "
    "shop floor?",
    "match": "Is record T-212 the same purchase as bill S-212?",
    "gstin_read": "Bill A-117 (Kaveri Agencies): the printed supplier GSTIN fails its check. Is "
    "it printed wrong on the bill, or was it read wrong?",
    "numbering": "You said record T-212 is bill S-212. Shall I remember that for this supplier, "
    'series "S" on the bill is series "T" in the government list?',
    "route": "Shop-floor tile bills go to Prakash: shall I do that for tile bills from Hosur Tile "
    "House from now on?",
    "undone": "You have undone this rule 3 times, so I have stopped using it. "
    "Shall I use it again?",
}


@pytest.mark.parametrize("lang", ["ta", "kn", "hi"])
@pytest.mark.parametrize("key", list(LINES))
def test_s3_telegram_kaavals_lines_are_said_in_the_chats_language(key, lang):
    english = LINES[key]
    said = localize(english, lang)
    assert said and said != english
    # the facts carry over: every bill, record and supplier named stays in the line
    for fact in ("0457", "A-117", "A-045", "HTH-094", "T-212", "S-212", "Prakash", "3"):
        if fact in english:
            assert fact in said, (key, lang, said)
    # no English sentence left behind
    for word in ("Shall I", "Is record", "are they for sale", "fails its check", "filing"):
        assert word not in said


def test_s3_telegram_english_and_unknown_lines_are_left_as_written():
    assert localize(LINES["match"], "en") == LINES["match"]
    assert localize("Something new the agent says.", "ta") == "Something new the agent says."
    assert localize(None, "ta") is None


def test_s3_telegram_starts_in_english_until_the_person_picks(monkeypatch):
    class Person:
        lang = "ta"  # the role's starting language on the web

    monkeypatch.setattr(bot, "chosen_language", lambda session, user: None)
    assert bot.chat_language(None, Person()) == "en"
    monkeypatch.setattr(bot, "chosen_language", lambda session, user: "kn")
    assert bot.chat_language(None, Person()) == "kn"
