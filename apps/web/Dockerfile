ARG NODE_DIGEST=57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202
FROM node:24-bookworm-slim@sha256:${NODE_DIGEST} AS base
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /srv
COPY package*.json ./
FROM base AS build
RUN npm ci --no-audit --no-fund
COPY . .
ARG RELEASE
RUN test -n "$RELEASE" && echo "export default { generateBuildId: async () => '$RELEASE' }" > next.config.mjs && npm run build && rm -rf .next/cache

FROM base
ENV NODE_ENV=production
RUN npm ci --omit=dev --no-audit --no-fund && npm cache clean --force && \
    rm -rf /usr/local/lib/node_modules/npm /usr/local/bin/npm /usr/local/bin/npx
COPY --from=build /srv/.next .next
ARG RELEASE
LABEL org.opencontainers.image.revision="$RELEASE"
USER node
CMD ["node","node_modules/next/dist/bin/next","start","-H","172.29.2.3"]
