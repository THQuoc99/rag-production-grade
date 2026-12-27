from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api import answers, documents
from app.api.deps import Admin, Services
from app.bootstrap import resources
from app.core.config import Settings
from app.core.errors import Problem
from app.observability.runtime import TraceMiddleware
from app.plugins.ports import Plugins
from app.security.limits import LimitBody


def create_app(settings: Settings | None = None, *, transport=None, plugins=Plugins()) -> FastAPI:
    cfg = settings or Settings()

    @asynccontextmanager
    async def lifespan(api: FastAPI):
        logging.basicConfig(level=cfg.log_level, format="%(message)s")
        logging.getLogger("httpx").setLevel(logging.WARNING)
        with resources(cfg, start_worker=cfg.inline_worker, transport=transport, plugins=plugins) as runtime:
            api.state.runtime = runtime
            yield

    app = FastAPI(title="RAG service", version="1.0.0", lifespan=lifespan,
                  docs_url="/docs" if cfg.docs else None, redoc_url=None,
                  openapi_url="/openapi.json" if cfg.docs else None)
    app.add_middleware(LimitBody)
    app.add_middleware(TraceMiddleware)
    app.include_router(documents.router)
    app.include_router(answers.router)

    @app.exception_handler(Problem)
    async def problem(request: Request, error: Problem):
        headers = {"WWW-Authenticate": "Bearer"} if error.status == 401 else {}
        if error.status == 429:
            headers["Retry-After"] = "60"
        return JSONResponse({"error": error.code}, status_code=error.status, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, error: RequestValidationError):
        return JSONResponse({"error": "invalid_request", "issues": [
            {"location": e["loc"], "type": e["type"]} for e in error.errors()[:8]]}, status_code=422)

    @app.get("/live", tags=["Operations"])
    def live():
        return {"live": True}

    @app.get("/ready", tags=["Operations"])
    def ready(rt: Services):
        try:
            rt.db.check()
        except Exception as exc:
            raise Problem(503, "database_unavailable") from exc
        return {"database": "ready"}

    @app.get("/v1/stats", tags=["Operations"])
    def stats(user: Admin, rt: Services):
        with rt.db.session() as s:
            jobs = s.all("SELECT state,count(*) AS n FROM jobs WHERE tenant=? GROUP BY state",
                         (user.tenant,))
            totals = s.all("""SELECT r.status,count(*) AS n FROM responses r JOIN api_keys k
                           ON r.key_id=k.key_id WHERE k.tenant=? GROUP BY r.status""", (user.tenant,))
        return {"jobs": {r["state"]: r["n"] for r in jobs},
                "answers": {r["status"]: r["n"] for r in totals}}

    return app
