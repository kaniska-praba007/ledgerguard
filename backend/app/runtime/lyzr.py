"""LyzrRuntime: the monthly loop's words written by agents on Lyzr, behind the same port.

It is LocalRuntime with one difference, where the model call goes. The facts, the fencing, the
card and every check afterwards are the same, and bill reading stays local.

Kept to SAMPLE businesses: Lyzr's docs say nothing about how long inputs are kept or whether they
are used for training.

Lyzr's docs, read 11 Dec 2026:
- https://docs.lyzr.ai/enterprise/api/agents/chat : POST /v3/inference/chat/, header x-api-key,
  body user_id, agent_id, session_id, message; answer {"response": "..."}.
- https://docs.lyzr.ai/enterprise/get-started/concepts/agents : a new session_id per request
  means no memory between calls.
- https://docs.lyzr.ai/enterprise/adk/providers/providers : Lyzr's managed credential ids, e.g.
  `lyzr_openai`. Documented for their Python SDK; UNVERIFIED for the REST API.
The docs mention no token counts, but a live answer (11 Dec 2026) carried prompt_tokens and
completion_tokens. The budget takes the larger of those and an ESTIMATE from the size of the
text, rounded up.
"""

import math
import os
import re
import uuid
from collections.abc import Mapping

import httpx

from app.agents.textmodel import FailedCall, ModelUnavailable, TextModel, TextReply
from app.runtime.local import LocalRuntime
from app.runtime.port import AgentRuntime, AgentStepRequest, DocumentRequest, DocumentRun

BASE_URL = "https://agent-prod.studio.lyzr.ai"
CHAT_PATH = "/v3/inference/chat/"
TIMEOUT_S = 45
# Lyzr's managed credential, so calls are paid from the account's Lyzr credits. A small model:
# it only words messages that code has already decided on.
PROVIDER_ID = "OpenAI"
MODEL = "gpt-4o-mini"
CREDENTIAL_ID = "lyzr_openai"
# ASSUMED, and deliberately high: English is nearer 4 bytes a token, and a Tamil or Kannada
# character is 3 bytes.
BYTES_PER_TOKEN = 3
# Added to each question for what Lyzr puts around it (the agent's own instructions). ASSUMED,
# a little above the 624 tokens Lyzr counted for a one-line message on 11 Dec 2026.
OVERHEAD_TOKENS = 700
_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


def estimate_tokens(text: str) -> int:
    return math.ceil(len(text.encode("utf-8")) / BYTES_PER_TOKEN)


def _count(body: Mapping, name: str) -> int:
    value = body.get(name)
    return value if isinstance(value, int) else 0


def agent_id_var(agent_id: str) -> str:
    return f"LYZR_AGENT_ID_{agent_id.upper()}"


class LyzrText:
    """One Lyzr agent as a TextModel."""

    provider = "lyzr"

    def __init__(self, api_key: str, agent_id: str, model: str, client: httpx.Client) -> None:
        self._key, self.agent_id, self.model, self._client = api_key, agent_id, model, client

    def complete(self, *, prompt_id, system, user, schema, max_output_tokens) -> TextReply:
        message = f"{system}\n\n{user}"
        try:
            response = self._client.post(
                BASE_URL + CHAT_PATH,
                headers={"x-api-key": self._key},
                json={
                    "user_id": "ledgerguard",
                    "agent_id": self.agent_id,
                    "session_id": f"{self.agent_id}-{uuid.uuid4().hex}",
                    "message": message,
                },
            )
            response.raise_for_status()
            body = response.json()
            text = body["response"]
            if not isinstance(text, str) or not text.strip():
                raise RuntimeError("no text")
        except Exception as exc:  # network, quota, an unexpected answer: the template is used
            failed = FailedCall(self.provider, self.model, type(exc).__name__)
            raise ModelUnavailable((failed,)) from exc
        if fenced := _FENCE.match(text):  # chat models often wrap JSON in ```
            text = fenced.group(1)
        return TextReply(
            text,
            self.provider,
            self.model,
            tokens_in=max(
                _count(body, "prompt_tokens"), estimate_tokens(message) + OVERHEAD_TOKENS
            ),
            tokens_out=max(_count(body, "completion_tokens"), estimate_tokens(text)),
        )


class LyzrRuntime(LocalRuntime):
    name = "lyzr"
    sample_only = True

    def __init__(
        self,
        api_key: str | None,
        agent_ids: Mapping[str, str],
        elsewhere: AgentRuntime,
        model: str = MODEL,
        client: httpx.Client | None = None,
    ) -> None:
        super().__init__()
        self._key = api_key
        self.agent_ids = dict(agent_ids)
        self.model_name = model
        self.elsewhere = elsewhere  # for businesses that are not samples, and for bill reading
        self._client = client or httpx.Client(timeout=TIMEOUT_S)

    @classmethod
    def from_env(
        cls, env: Mapping[str, str] | None = None, *, elsewhere: AgentRuntime
    ) -> "LyzrRuntime":
        """Without a key or an agent's id, that agent uses its templates."""
        env = os.environ if env is None else env
        ids = {
            name.removeprefix("LYZR_AGENT_ID_").lower(): value
            for name, value in env.items()
            if name.startswith("LYZR_AGENT_ID_") and value
        }
        return cls(env.get("LYZR_API_KEY"), ids, elsewhere, env.get("LYZR_MODEL") or MODEL)

    def _model_for(self, request: AgentStepRequest) -> TextModel | None:
        agent_id = self.agent_ids.get(request.agent.id)
        if not self._key or not agent_id:
            return None
        return LyzrText(self._key, agent_id, self.model_name, self._client)

    def run_document(self, request: DocumentRequest) -> DocumentRun:
        return self.elsewhere.run_document(request)
