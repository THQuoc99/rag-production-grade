"""Add random alphanumeric Compose credentials without printing or overwriting them."""
from pathlib import Path
import secrets
import os

path = Path(".env")
if not path.exists():
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as out:
        out.write(Path(".env.example").read_text(encoding="utf-8"))
existing = path.read_text(encoding="utf-8").splitlines()
env = {line.split("=",1)[0].strip():line.split("=",1)[1].strip()
       for line in existing if "=" in line and not line.lstrip().startswith("#")}
with path.open("a",encoding="utf-8") as f:
    for name in ("RAG_SERVICE_PASSWORD","POSTGRES_PASSWORD"):
        if name not in env:
            f.write("\n"+name+"="+secrets.token_hex(24)+"\n")
        elif not env[name].isalnum() or len(env[name]) < 24:
            raise SystemExit("Set "+name+" to a long random alphanumeric value for this local Compose template.")
print("Compose configuration ready. Keep .env private.")
