"""Kaaval's own one-line questions and reasons, in the chat's language.

The agent steps write these lines in English (they are also the audit record). The bot
shows them to people, so each known shape is matched and re-said in Tamil, Kannada or
Hindi with the same bill numbers, names and dates. A line that matches no shape is shown
as written. Supplier messages are never passed through here: they stay in the
supplier's own language.
"""

# ruff: noqa: E501  (translated sentences read better unbroken)

import re

# (pattern over the English line, (ta, kn, hi)); English is the line itself.
_LINES: list[tuple[re.Pattern[str], tuple[str, str, str]]] = [
    (
        re.compile(
            r"^No bill in the books for this record; suggest reject\. If nobody acts, it counts "
            r"as accepted\.$"
        ),
        (
            "இந்தப் பதிவுக்கு கணக்கில் பில் இல்லை; நிராகரிக்கப் பரிந்துரை. யாரும் செயல்படாவிட்டால், அது ஏற்கப்பட்டதாகக் கருதப்படும்.",
            "ಈ ದಾಖಲೆಗೆ ಲೆಕ್ಕದಲ್ಲಿ ಬಿಲ್ ಇಲ್ಲ; ತಿರಸ್ಕರಿಸಲು ಸಲಹೆ. ಯಾರೂ ಕ್ರಮ ಕೈಗೊಳ್ಳದಿದ್ದರೆ, ಅದನ್ನು ಸ್ವೀಕರಿಸಿದಂತೆ ಪರಿಗಣಿಸಲಾಗುತ್ತದೆ.",
            "इस रिकॉर्ड का कोई बिल खातों में नहीं है; अस्वीकार करने का सुझाव। अगर कोई कुछ नहीं करता, तो इसे स्वीकार माना जाएगा।",
        ),
    ),
    (
        re.compile(
            r"^Bill (?P<bill>\S+) is not in (?P<supplier>.+?)(?:'s|') filing; the cut-off is "
            r"(?P<date>.+)\.$"
        ),
        (
            "பில் {bill} இன்னும் {supplier}-இன் தாக்கலில் இல்லை; கடைசி தேதி {date}.",
            "ಬಿಲ್ {bill} ಇನ್ನೂ {supplier} ಅವರ ಫೈಲಿಂಗ್‌ನಲ್ಲಿ ಇಲ್ಲ; ಕೊನೆಯ ದಿನಾಂಕ {date}.",
            "बिल {bill} अभी {supplier} की फ़ाइलिंग में नहीं है; आख़िरी तारीख {date}।",
        ),
    ),
    (
        re.compile(r"^The GSTIN on bill (?P<bill>\S+) fails its check\.$"),
        (
            "பில் {bill}-ல் உள்ள GSTIN சரிபார்ப்பில் தோல்வியடைகிறது.",
            "ಬಿಲ್ {bill} ನಲ್ಲಿರುವ GSTIN ಪರಿಶೀಲನೆಯಲ್ಲಿ ವಿಫಲವಾಗಿದೆ.",
            "बिल {bill} का GSTIN जाँच में विफल है।",
        ),
    ),
    (
        re.compile(r"^The rate on bill (?P<bill>\S+) differs from the rate list\.$"),
        (
            "பில் {bill}-ல் உள்ள வரி விகிதம் விகிதப் பட்டியலிலிருந்து வேறுபடுகிறது.",
            "ಬಿಲ್ {bill} ನಲ್ಲಿನ ತೆರಿಗೆ ದರ ದರ ಪಟ್ಟಿಗಿಂತ ಭಿನ್ನವಾಗಿದೆ.",
            "बिल {bill} की टैक्स दर दर-सूची से अलग है।",
        ),
    ),
    (
        re.compile(
            r"^Floor tiles on bill (?P<bill>\S+) from (?P<supplier>.+): are they for sale, or "
            r"for the shop floor\?$"
        ),
        (
            "{supplier}-இன் பில் {bill}-ல் உள்ள தரை டைல்ஸ்: விற்பனைக்கா, கடைத் தரைக்கா?",
            "{supplier} ಅವರ ಬಿಲ್ {bill} ನಲ್ಲಿನ ನೆಲದ ಟೈಲ್ಸ್: ಮಾರಾಟಕ್ಕೆ ಅಥವಾ ಅಂಗಡಿ ನೆಲಕ್ಕೆ?",
            "{supplier} के बिल {bill} पर फ़र्श की टाइलें: बेचने के लिए या दुकान के फ़र्श के लिए?",
        ),
    ),
    (
        re.compile(r"^Is record (?P<record>\S+) the same purchase as bill (?P<bill>\S+)\?$"),
        (
            "பதிவு {record}-ம் பில் {bill}-ம் ஒரே கொள்முதலா?",
            "ದಾಖಲೆ {record} ಮತ್ತು ಬಿಲ್ {bill} ಒಂದೇ ಖರೀದಿಯೇ?",
            "क्या रिकॉर्ड {record} और बिल {bill} एक ही खरीद है?",
        ),
    ),
    (
        re.compile(
            r"^Bill (?P<bill>\S+) \((?P<supplier>.+)\): the printed supplier GSTIN fails its "
            r"check\. Is it printed wrong on the bill, or was it read wrong\?$"
        ),
        (
            "பில் {bill} ({supplier}): அச்சிடப்பட்ட சப்ளையர் GSTIN சரிபார்ப்பில் தோல்வியடைகிறது. பில்லில் தவறாக அச்சிடப்பட்டதா, அல்லது தவறாகப் படிக்கப்பட்டதா?",
            "ಬಿಲ್ {bill} ({supplier}): ಮುದ್ರಿತ ಪೂರೈಕೆದಾರರ GSTIN ಪರಿಶೀಲನೆಯಲ್ಲಿ ವಿಫಲವಾಗಿದೆ. ಬಿಲ್‌ನಲ್ಲಿ ತಪ್ಪಾಗಿ ಮುದ್ರಿತವಾಗಿದೆಯೇ ಅಥವಾ ತಪ್ಪಾಗಿ ಓದಲಾಗಿದೆಯೇ?",
            "बिल {bill} ({supplier}): छपा हुआ सप्लायर GSTIN जाँच में विफल है। क्या बिल पर गलत छपा है, या गलत पढ़ा गया?",
        ),
    ),
    (
        re.compile(
            r"^You said record (?P<record>\S+) is bill (?P<bill>\S+)\. Shall I remember that "
            r"for this supplier, .+\?$",
            re.S,
        ),
        (
            "பதிவு {record} என்பது பில் {bill} என்று நீங்கள் சொன்னீர்கள். இந்த சப்ளையருக்கு இந்த எண் முறையை நினைவில் வைக்கட்டுமா?",
            "ದಾಖಲೆ {record} ಎಂದರೆ ಬಿಲ್ {bill} ಎಂದು ನೀವು ಹೇಳಿದ್ದೀರಿ. ಈ ಪೂರೈಕೆದಾರರಿಗೆ ಈ ಸಂಖ್ಯೆ ಕ್ರಮವನ್ನು ನೆನಪಿಟ್ಟುಕೊಳ್ಳಲೇ?",
            "आपने बताया कि रिकॉर्ड {record} ही बिल {bill} है। क्या इस सप्लायर के लिए यह नंबर का तरीका याद रखूँ?",
        ),
    ),
    (
        re.compile(
            r"^Shop-floor tile bills go to (?P<ca>.+?): shall I do that for tile bills from "
            r"(?P<supplier>.+) from now on\?$"
        ),
        (
            "கடைத் தரை டைல்ஸ் பில்கள் {ca}-க்குச் செல்லும்: இனி {supplier}-இன் டைல்ஸ் பில்களுக்கு இப்படியே செய்யட்டுமா?",
            "ಅಂಗಡಿ ನೆಲದ ಟೈಲ್ಸ್ ಬಿಲ್‌ಗಳು {ca} ಅವರಿಗೆ ಹೋಗುತ್ತವೆ: ಇನ್ನು ಮುಂದೆ {supplier} ಅವರ ಟೈಲ್ಸ್ ಬಿಲ್‌ಗಳಿಗೆ ಹೀಗೆಯೇ ಮಾಡಲೇ?",
            "दुकान के फ़र्श की टाइल वाले बिल {ca} को जाते हैं: क्या आगे से {supplier} के टाइल बिलों के लिए भी ऐसा करूँ?",
        ),
    ),
    (
        re.compile(
            r"^You have undone this rule (?P<count>\d+) times, so I have stopped using it\. "
            r"Shall I use it again\?$"
        ),
        (
            "இந்த விதியை {count} முறை நீங்கள் திரும்பப் பெற்றதால், அதைப் பயன்படுத்துவதை நிறுத்திவிட்டேன். மீண்டும் பயன்படுத்தட்டுமா?",
            "ನೀವು ಈ ನಿಯಮವನ್ನು {count} ಬಾರಿ ರದ್ದುಗೊಳಿಸಿದ್ದರಿಂದ, ಅದನ್ನು ಬಳಸುವುದನ್ನು ನಿಲ್ಲಿಸಿದ್ದೇನೆ. ಮತ್ತೆ ಬಳಸಲೇ?",
            "आपने यह नियम {count} बार पलटा, इसलिए मैंने इसे इस्तेमाल करना बंद कर दिया है। क्या फिर से इस्तेमाल करूँ?",
        ),
    ),
]

_INDEX = {"ta": 0, "kn": 1, "hi": 2}


def localize(text: str | None, lang: str) -> str | None:
    """The line in `lang` if Kaaval knows its shape; else the line as written."""
    if not text or lang not in _INDEX:
        return text
    stripped = text.strip()
    for pattern, said in _LINES:
        if found := pattern.match(stripped):
            return said[_INDEX[lang]].format(**found.groupdict())
    return text
