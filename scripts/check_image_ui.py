"""Verified HTTPS API + production Next build + installed Edge, synthetic data only."""

import json
import os
import ssl
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import httpx
import uvicorn

from app.db.knowledge import database, provision
from app.db.review import enable, migrate
from app.ingest.txt_worker import TxtWorker
from app.knowledge import create_app
from scripts.check_txt import await_ready, port
from tests.integration.test_txt import Store

PDF = os.environ.get("RAG_TEST_REVIEW_PDF") == "1"
DOCX = os.environ.get("RAG_TEST_REVIEW_DOCX") == "1"
VISUAL = os.environ.get("RAG_TEST_REVIEW_VISUAL") == "1"
OUT = (
    Path("artifacts/T-014/gemini-ui")
    if VISUAL
    else (
        Path("artifacts/T-012/docx-pictures/ui-v2")
        if DOCX
        else Path("artifacts/T-013/image-workflow") / ("pdf-ui" if PDF else "image-ui")
    )
)


def main():
    if PDF and DOCX:
        raise SystemExit("Choose one document type per browser run")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        temp = Path(tmp)
        cert = temp / "cert.pem"
        key = temp / "key.pem"
        conf = temp / "openssl.cnf"
        conf.write_text("[req]\ndistinguished_name=dn\n[dn]\n")
        subprocess.run(
            [
                os.environ["TEST_OPENSSL"],
                "req",
                "-config",
                str(conf),
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-x509",
                "-days",
                "1",
                "-subj",
                "/CN=localhost",
                "-addext",
                "subjectAltName=IP:127.0.0.1",
                "-keyout",
                str(key),
                "-out",
                str(cert),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        db = database("sqlite:///" + str(temp / "review.db"))
        migrate(db)
        with db.session(write=True) as s:
            credential = provision(s, "ui-test", "it")
            s.execute("INSERT INTO kbs VALUES ('ui-test','shared','Enterprise review')")
            s.execute(
                "INSERT INTO domains VALUES ('ui-test','shared','policy','Policy')"
            )
            s.execute("INSERT INTO kb_grants VALUES ('ui-test','it','shared',1,1,0)")
        enable(db, "ui-test")
        store = Store()
        api_port = port()
        base = "https://127.0.0.1:" + api_port
        server = uvicorn.Server(
            uvicorn.Config(
                create_app(db, store=store, ocr_development=True),
                host="127.0.0.1",
                port=int(api_port),
                ssl_certfile=str(cert),
                ssl_keyfile=str(key),
                log_level="error",
                access_log=False,
            )
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        stop = threading.Event()
        worker = TxtWorker(db, store, ocr_development=True)
        if VISUAL:
            if PDF or DOCX:
                raise ValueError("Select only the image VLM trial")
            from app.core.config import Settings
            from app.providers.gemini_vision import GeminiVision

            settings = Settings()
            worker.visual_provider = GeminiVision(
                settings.vlm_model,
                settings.gemini_api_key,
                keys=settings.gemini_api_keys,
            )
            worker.visual_tenants = frozenset(("ui-test",))
        worker_thread = threading.Thread(target=worker.run, args=(stop,), daemon=True)
        next_process = None
        try:
            with httpx.Client(
                base_url=base,
                verify=ssl.create_default_context(cafile=str(cert)),
                trust_env=False,
            ) as c:
                await_ready(c, "/ready")
                session = c.post(
                    "/v1/session",
                    headers={"X-Requested-With": "documents"},
                    json={"credential": credential},
                ).json()
                image = Path("artifacts/T-013/runtime/synthetic-ocr.png").read_bytes()
                if VISUAL:
                    from io import BytesIO

                    from PIL import Image, ImageDraw

                    with Image.new("RGB", (240, 180), "white") as synthetic:
                        ImageDraw.Draw(synthetic).ellipse(
                            (50, 20, 190, 160), fill="blue"
                        )
                        content = BytesIO()
                        synthetic.save(content, format="PNG")
                        image = content.getvalue()
                from tests.document_fixtures import image_pdf, picture_docx

                source = (
                    (
                        "mixed.pdf",
                        image_pdf(image, "NATIVE-777 retained text."),
                        "application/pdf",
                    )
                    if PDF
                    else ("invoice.png", image, "image/png")
                )
                if DOCX:
                    source = (
                        "picture.docx",
                        picture_docx(image),
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )
                result = c.post(
                    "/v1/kbs/shared/documents",
                    headers={
                        "X-CSRF-Token": session["csrf_token"],
                        "Idempotency-Key": "ui-upload",
                    },
                    files={"file": source},
                    data={
                        "metadata": json.dumps(
                            {
                                "title": "Enterprise policy",
                                "domain_id": "policy",
                                "kind": "guide",
                                "valid_from": "2026-01-01",
                            }
                        )
                    },
                )
                assert result.status_code == 202, result.text
                doc = result.json()["document_id"]
                worker.once()
                worker_thread.start()
            env = {
                **os.environ,
                "DOCUMENTS_API_URL": base,
                "NODE_EXTRA_CA_CERTS": str(cert),
                "NEXT_TELEMETRY_DISABLED": "1",
            }
            with (OUT / "web-build.log").open("w", encoding="utf-8") as log:
                result = subprocess.run(
                    ["node", "node_modules/next/dist/bin/next", "build"],
                    cwd="web",
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    check=False,  # Assert below with the retained build log path.
                )
            assert result.returncode == 0, "See web-build.log"
            web_port = port()
            with (OUT / "web-server.log").open("w", encoding="utf-8") as log:
                next_process = subprocess.Popen(
                    [
                        "node",
                        "node_modules/next/dist/bin/next",
                        "start",
                        "-p",
                        web_port,
                    ],
                    cwd="web",
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                with httpx.Client(trust_env=False) as c:
                    await_ready(c, "http://127.0.0.1:" + web_port)
                info = temp / "browser.json"
                upload_path = temp / source[0]
                upload_path.write_bytes(source[1])
                info.write_text(
                    json.dumps(
                        {
                            "doc": doc,
                            "credential": credential,
                            "pdf": PDF,
                            "docx": DOCX,
                            "visual": VISUAL,
                            "out": str(OUT),
                            "upload": str(upload_path),
                        }
                    ),
                    encoding="utf-8",
                )
                subprocess.run(
                    [
                        sys._base_executable,
                        "scripts/check_image_browser.py",
                        str(info),
                        web_port,
                        str(temp),
                    ],
                    check=True,
                )
        finally:
            if next_process:
                next_process.terminate()
                next_process.wait(10)
            stop.set()
            if worker_thread.is_alive():
                worker_thread.join(10)
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    main()
