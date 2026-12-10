"""LocalRuntime: the default AgentRuntime. The document agent runs in-process against any
ModelClient (a live Gemini client, or a recorded one in tests). The monthly loop's exception,
resolution and watcher agents arrive in S2 PR 4."""

from app.agents.document import DocumentAgent
from app.runtime.port import (
    AgentStep,
    DocumentRequest,
    DocumentRun,
    ExceptionRequest,
    ResolutionRequest,
    WatcherRequest,
)


class LocalRuntime:
    def __init__(self, document_agent: DocumentAgent) -> None:
        self.document_agent = document_agent

    def run_document(self, request: DocumentRequest) -> DocumentRun:
        return self.document_agent.run(request)

    def run_exception(self, request: ExceptionRequest) -> AgentStep:
        raise NotImplementedError("the exception agent arrives in S2 PR 4")

    def run_resolution(self, request: ResolutionRequest) -> AgentStep:
        raise NotImplementedError("the resolution agent arrives in S2 PR 4")

    def run_watcher(self, request: WatcherRequest) -> AgentStep:
        raise NotImplementedError("the watcher agent arrives in S2 PR 4")
