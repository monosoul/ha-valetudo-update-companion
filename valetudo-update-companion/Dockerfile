# https://developers.home-assistant.io/docs/apps/configuration#app-dockerfile
ARG BUILD_FROM=ghcr.io/home-assistant/base:3.23
FROM ${BUILD_FROM}

# Install runtime dependencies (the service is a single stdlib-only Python script)
RUN apk add --no-cache python3

# Copy root filesystem
COPY rootfs /

LABEL \
    org.opencontainers.image.title="Home Assistant App: Valetudo Update Companion" \
    org.opencontainers.image.description="Mirrors a Valetudo fork's GitHub releases onto an isolated network." \
    org.opencontainers.image.source="https://github.com/monosoul/ha-valetudo-update-companion" \
    org.opencontainers.image.licenses="Apache License 2.0"
