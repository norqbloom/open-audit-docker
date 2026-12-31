FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.main:app --host \"${CMDB_BIND:-0.0.0.0}\" --port \"${CMDB_PORT:-8000}\" --proxy-headers --forwarded-allow-ips 127.0.0.1"]
