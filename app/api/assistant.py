import logging
from collections import deque
from threading import Lock
from time import monotonic

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import SQLAlchemyError

from app.services.operations_assistant import (
    AssistantProtocolError,
    AssistantReply,
    PROMPT_VERSION,
    AssistantUnavailable,
    answer_question,
)
from app.services.operations_dispatcher import ToolCallError


router = APIRouter(prefix="/assistant", tags=["Assistant"])
logger = logging.getLogger(__name__)
_recent_queries: deque[float] = deque()
_budget_lock = Lock()


def reserve_query():
    """Bound provider calls for the single API process used by Compose."""
    with _budget_lock:
        now = monotonic()
        while _recent_queries and now - _recent_queries[0] >= 60:
            _recent_queries.popleft()
        if len(_recent_queries) >= 20:
            raise HTTPException(429, "Assistant request limit reached.", headers={"Retry-After": "60"})
        _recent_queries.append(now)


class AssistantQuestion(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    question: str = Field(min_length=1, max_length=1000)


@router.post("/query", response_model=AssistantReply)
def query_assistant(body: AssistantQuestion):
    reserve_query()
    started = monotonic()
    try:
        reply = answer_question(body.question)
        logger.info("assistant_success prompt=%s tool=%s duration_ms=%d",
                    PROMPT_VERSION, reply.tool_name, (monotonic() - started) * 1000)
        return reply
    except AssistantUnavailable as exc:
        logger.warning("assistant_provider_unavailable")
        raise HTTPException(503, "Assistant provider unavailable.") from exc
    except (AssistantProtocolError, ToolCallError) as exc:
        logger.warning("assistant_invalid_response error_type=%s", type(exc).__name__)
        raise HTTPException(502, "Invalid assistant response.") from exc
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Operations data unavailable.") from exc
