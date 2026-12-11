# 4. Code fills every number in AI text

Status: accepted.

**Context.** A model can change a digit in an amount, date or bill number while the sentence still reads well.

**Decision.** The model writes named slots (`{bill_total}`) and never a digit. Code fills the slots from the records (`agents/slots.py`). The verifier rejects a figure, GSTIN, date or name that is not among the case's facts. After two rejections the standard wording is used.

**Consequences.** Numbers on screen are the records' numbers. Prompts are stricter and some good-sounding answers are rejected.
