from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import (
    ModelCallLimitMiddleware,
    ModelRequest,
    dynamic_prompt,
)
from langchain_core.language_models import BaseChatModel
from langgraph.graph.state import CompiledStateGraph

from app.agents.context import ChatContext
from app.agents.prompts import system_prompt
from app.agents.tools import find_schedule, remember_fan, send_photo

Agent = CompiledStateGraph[Any, Any, Any, Any]


@dynamic_prompt
def idol_prompt(request: ModelRequest[ChatContext]) -> str:
    return system_prompt(request.runtime.context)


def build_agent(model: BaseChatModel, run_limit: int) -> Agent:
    return create_agent(
        model,
        [find_schedule, remember_fan, send_photo],
        context_schema=ChatContext,
        middleware=[
            idol_prompt,
            ModelCallLimitMiddleware(run_limit=run_limit, exit_behavior="error"),
        ],
    )
