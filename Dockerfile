FROM python:3.12-alpine
RUN apk add --no-cache nodejs npm git
RUN git clone --depth 1 -b master https://github.com/iptv-org/epg.git /opt/epg && cd /opt/epg && npm ci
WORKDIR /app
COPY app.py /app/app.py
EXPOSE 8080
ENV PYTHONUNBUFFERED=1
CMD ["python", "/app/app.py"]
