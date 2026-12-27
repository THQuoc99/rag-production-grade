from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.bootstrap import Runtime
from app.core.errors import Problem
from app.core.types import Principal
from app.db.access import authenticate


def container(request: Request) -> Runtime:
    return request.app.state.runtime


Services = Annotated[Runtime, Depends(container)]
bearer = HTTPBearer(auto_error=False)


def identity(rt: Services, auth: HTTPAuthorizationCredentials | None = Depends(bearer)) -> Principal:
    user = authenticate(rt.db, auth.credentials if auth else "")
    rt.quota.take(user.key_id)
    return user


User = Annotated[Principal, Depends(identity)]


def admin(user: User) -> Principal:
    if user.role != "admin":
        raise Problem(403, "admin_required")
    return user


Admin = Annotated[Principal, Depends(admin)]
