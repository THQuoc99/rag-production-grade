"""Owner-only setup for the enterprise IT administrator.

Set DOCUMENTS_DATABASE, DOCUMENTS_ACCESS_TENANT and DOCUMENTS_ACCESS_USER.
This command is never run by the web application.
"""
import os
from pydantic import TypeAdapter
from app.core.types import Slug
from app.db.knowledge import database, migrate as base_migrate
from app.db.knowledge_membership import migrate, provision_manager

def main():
    tenant=TypeAdapter(Slug).validate_python(os.environ["DOCUMENTS_ACCESS_TENANT"])
    user=TypeAdapter(Slug).validate_python(os.environ["DOCUMENTS_ACCESS_USER"])
    db=database(os.environ["DOCUMENTS_DATABASE"])
    base_migrate(db)
    migrate(db)
    with db.session(write=True) as s:
        if not s.one("SELECT 1 FROM members WHERE tenant=? AND user_id=? AND enabled=1",(tenant,user)):
            raise ValueError("Provision an enabled member first")
        provision_manager(s,tenant,user)
    print("Enterprise IT administrator configured for document and membership setup.")

if __name__=="__main__":
    main()
