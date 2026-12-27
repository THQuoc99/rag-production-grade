from pathlib import Path
from app.connectors.sync import JsonlLog, sync
from app.core.config import Settings
from app.db.access import authenticate
from app.db.database import Database

if __name__ == "__main__":
    db = Database(Settings())
    admin = authenticate(db, Path(".local/admin.key").read_text().strip())
    print("Accepted events:",sync(db,admin,JsonlLog("catalog",Path("examples/events.jsonl"))))
