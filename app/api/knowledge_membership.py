"""Membership routes for an explicitly provisioned access administrator."""
from fastapi import APIRouter, Request
from pydantic import Field, StrictBool
from app.core.types import Schema, Slug
from app.db import knowledge_membership as access

class Grant(Schema):
    can_manage: StrictBool = False

def router(session):
    routes=APIRouter(prefix="/v1")
    @routes.get("/access")
    def inventory(request:Request):
        with session(request) as (s,member):
            return access.inventory(s,member)

    @routes.get("/kbs/{kb}/members")
    def members(kb:Slug,request:Request):
        with session(request) as (s,member):
            return access.listing(s,member,kb)

    @routes.put("/kbs/{kb}/members/{user}")
    def update(kb:Slug,user:Slug,body:Grant,request:Request):
        with session(request) as (s,member):
            return access.change(s,member,kb,user,body.model_dump())

    @routes.delete("/kbs/{kb}/members/{user}",status_code=204)
    def remove(kb:Slug,user:Slug,request:Request):
        with session(request) as (s,member):
            access.change(s,member,kb,user,None)
    return routes
