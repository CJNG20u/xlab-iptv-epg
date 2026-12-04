FROM python:3.12-alpine
RUN apk add --no-cache nodejs npm git tzdata
ARG EPG_REV=d551d6552680b080c063de573ce61c056001f17c
RUN git init /opt/epg \
    && git -C /opt/epg fetch --depth 1 https://github.com/iptv-org/epg.git "$EPG_REV" \
    && git -C /opt/epg checkout --detach FETCH_HEAD \
    && cd /opt/epg \
    && HUSKY=0 npm ci --no-audit --no-fund \
    && node -r @swc-node/register scripts/commands/epg/grab.ts --help
WORKDIR /app
COPY app.py regional_epg.py epg-mappings.json XLab-USA-Mexico-Tampa.m3u ./
EXPOSE 8080
ENV PYTHONUNBUFFERED=1
CMD ["python", "/app/app.py"]
