import json

from fastapi import APIRouter, Response
from fastapi.responses import StreamingResponse

from app.api.deps import Services, User
from app.chat.memory import Preference, TurnIn, TurnOut
from app.core.errors import Problem
from app.core.types import AnswerOut, SearchIn, SearchOut, Slug, Vote

router = APIRouter(prefix="/v1")


@router.post("/search", tags=["Retrieval"])
def search(body: SearchIn, user: User, rt: Services) -> SearchOut:
    return rt.rag.search(user, body)


@router.post("/answers", tags=["Retrieval"])
def answer(body: SearchIn, user: User, rt: Services) -> AnswerOut:
    return rt.rag.answer(user, body)


@router.post("/answers/stream", tags=["Retrieval"], response_class=StreamingResponse,
             responses={200: {"content": {"text/event-stream": {}}}})
def stream(body: SearchIn, user: User, rt: Services):
    """SSE progress and validated final result. No partial unverified generations."""
    def events():
        yield 'id: 1\nevent: progress\ndata: {"stage":"retrieving"}\n\n'
        try:
            result = rt.rag.answer(user, body)
            yield "id: 2\nevent: final\ndata: " + result.model_dump_json() + "\n\n"
        except Problem as exc:
            yield "id: 2\nevent: error\ndata: " + json.dumps({"error": exc.code}) + "\n\n"
        except Exception:
            yield 'id: 2\nevent: error\ndata: {"error":"internal_error"}\n\n'
    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"X-Accel-Buffering": "no"})


@router.put("/answers/{answer_id}/feedback", status_code=204, tags=["Retrieval"])
def feedback(answer_id: Slug, body: Vote, user: User, rt: Services):
    rt.rag.feedback(user, answer_id, body.rating)
    return Response(status_code=204)


@router.post("/chat", tags=["Conversation"])
def chat(body: TurnIn, user: User, rt: Services) -> TurnOut:
    return rt.chat.reply(user, body)


@router.put("/memory", tags=["Conversation"], status_code=204)
def preference(body: Preference, user: User, rt: Services):
    rt.chat.remember(user, body)
    return Response(status_code=204)


@router.delete("/memory", tags=["Conversation"], status_code=204)
def forget(user: User, rt: Services, thread_id: Slug | None = None):
    """Without thread_id, forget all threads and preferences for the calling key."""
    rt.chat.forget(user, thread_id)
    return Response(status_code=204)
