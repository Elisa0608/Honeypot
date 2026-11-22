FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

RUN useradd -m honeypot && mkdir -p /app/logs && chown -R honeypot /app
USER honeypot

CMD ["python", "-m", "src.honeypot", "--protocol", "both"]
