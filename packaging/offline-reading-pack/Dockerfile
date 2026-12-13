# Offline reading-pack application image (A03/C06).
# Build (maintainer step, never the executor):
#   docker build -t ucore-offline-reading-pack:1.0.0 packaging/offline-reading-pack
#   docker image inspect --format '{{.Id}}' ucore-offline-reading-pack:1.0.0
# then pin the printed sha256 digest in config/app-catalogue.json.
# The executor never pulls and never builds; it refuses an absent pinned image.
FROM python:3.12-alpine
COPY app/reading_pack.py /usr/local/bin/offline-reading-pack
RUN chmod +x /usr/local/bin/offline-reading-pack
# No ENTRYPOINT: the catalogue entrypoint argv IS the container command.
