"""LocalRuntime: the default AgentRuntime. The document agent runs in-process against any
ModelClient (a live Gemini client, or a recorded one in tests). Exception and resolution agents
arrive in S3."""

from typing import Any

from app.agents.document import DocumentAgent
from app.runtime.port import DocumentRequest, DocumentRun, ExceptionRequest, ResolutionRequest


class LocalRuntime:
    def __init__(self, document_agent: DocumentAgent) -> None:
        self.document_agent = document_agent

    def run_document(self, request: DocumentRequest) -> DocumentRun:
        return self.document_agent.run(request)

    def run_exception(self, request: ExceptionRequest) -> dict[str, Any]:
        raise NotImplementedError("the exception agent arrives in S3")

    def run_resolution(self, request: ResolutionRequest) -> dict[str, Any]:
        raise NotImplementedError("the resolution agent arrives in S3")
