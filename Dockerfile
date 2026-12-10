FROM python:3.13-alpine@sha256:758d04216452bb905dc25d2c34792b88c111eb4306b754a4cabb655293fca8a5
ARG VERSION=dev
ARG REVISION=unknown
LABEL org.opencontainers.image.title="Maison Orders" \
      org.opencontainers.image.source="https://github.com/wia09/DevOps" \
      org.opencontainers.image.version=$VERSION \
      org.opencontainers.image.revision=$REVISION
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 APP_VERSION=$VERSION
RUN python -m pip uninstall -y pip setuptools \
    && addgroup -g 10001 maison && adduser -D -u 10001 -G maison maison \
    && mkdir /data /shipping && chown maison:maison /data /shipping
WORKDIR /app
COPY --chown=10001:10001 maison ./maison
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=5s --timeout=4s --start-period=10s --retries=12 \
  CMD ["python", "-m", "maison.health", "api"]
CMD ["python", "-m", "maison.api"]
