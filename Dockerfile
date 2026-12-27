FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements*.txt ./
COPY extras ./extras
RUN pip install --no-cache-dir -r requirements-postgres.txt \
    && groupadd -g 10001 rag && useradd -u 10001 -g rag -m rag
COPY --chown=rag:rag app ./app
USER rag
EXPOSE 8000
CMD ["python","-m","uvicorn","app.main:create_app","--factory","--host","0.0.0.0","--port","8000","--no-access-log"]
