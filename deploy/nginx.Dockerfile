FROM nginx:alpine@sha256:25a0ee122bb000ec1286aa01f6dd34c8e01fb1a2c730e723398c513093cdc2c8
RUN apk add --no-cache busybox=1.37.0-r35 zlib=1.4-r0
USER 101:101
