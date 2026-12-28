FROM python:3.12-slim-bookworm
RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates jq \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir platformio esptool
COPY run.sh /run.sh
RUN chmod +x /run.sh
CMD ["/run.sh"]
