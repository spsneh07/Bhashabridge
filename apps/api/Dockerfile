ARG PYTHON_DIGEST=632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
FROM python:3.12.16-slim-bookworm@sha256:${PYTHON_DIGEST}
WORKDIR /srv
COPY runtime.lock .
RUN pip install --require-hashes --no-cache-dir --only-binary=:all: --no-deps -r runtime.lock && pip check
COPY app app
ARG RELEASE
LABEL org.opencontainers.image.revision="$RELEASE"
USER 10001:10001
CMD ["python","-B","-m","uvicorn","app.main:app","--host","172.29.3.3","--port","8443","--ssl-certfile","/run/secrets/api.crt","--ssl-keyfile","/run/secrets/api.key","--no-access-log","--no-proxy-headers"]
