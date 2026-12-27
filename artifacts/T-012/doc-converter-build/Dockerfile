FROM docker.io/library/debian@sha256:110eb7328fd5fe79e6ffe98b9049db1d444f645f6978f5b3575aefdf998d4dea
LABEL org.rag.task="T-012" org.rag.scope="synthetic-sandbox-only"
# All archives are verified on the host against the reviewed SHA256 inventory.
# BuildKit mounts only this build context's public packages; no host data or secrets.
RUN --mount=type=bind,source=debs,target=/debs,readonly \
    DEBIAN_FRONTEND=noninteractive apt-get --yes --no-remove \
      --no-install-recommends install /debs/*.deb \
    && mkdir -p /work && chown 65532:65532 /work
COPY bridge.py /opt/doc-converter/bridge.py
ENV LANG=C.UTF-8 HOME=/work PYTHONDONTWRITEBYTECODE=1 \
    SAL_USE_VCLPLUGIN=svp SAL_DISABLE_OPENCL=1
USER 65532:65532
WORKDIR /work
ENTRYPOINT ["/usr/bin/python3", "-I", "/opt/doc-converter/bridge.py"]
