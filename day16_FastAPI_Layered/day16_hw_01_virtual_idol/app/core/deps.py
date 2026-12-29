import sqlite3
from collections.abc import Iterator
from contextlib import closing
from typing import Annotated

from fastapi import Depends
from langchain_core.language_models import BaseChatModel
from langchain_upstage import ChatUpstage

from app.agents.idol_agent import Agent, build_agent
from app.core.config import Settings, find_env_file
from app.db.connection import open_connection


def get_connection() -> Iterator[sqlite3.Connection]:
    with closing(open_connection()) as connection:
        yield connection


ConnectionDep = Annotated[sqlite3.Connection, Depends(get_connection)]


def get_settings() -> Settings:
    return Settings(_env_file=find_env_file())


SettingsDep = Annotated[Settings, Depends(get_settings, scope="lifespan")]


def get_model(settings: SettingsDep) -> BaseChatModel | None:
    if settings.upstage_api_key is None:
        return None
    return ChatUpstage(
        api_key=settings.upstage_api_key,
        base_url="https://api.upstage.ai/v1",
        model=settings.answer_model,
        temperature=0,
        timeout=45,
        max_retries=1,
    )


ModelDep = Annotated[BaseChatModel | None, Depends(get_model, scope="lifespan")]


def get_agent(model: ModelDep, settings: SettingsDep) -> Agent | None:
    if model is None:
        return None
    return build_agent(model, settings.model_call_limit)


AgentDep = Annotated[Agent | None, Depends(get_agent, scope="lifespan")]
