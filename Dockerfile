FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ASMIN_HOST=0.0.0.0 \
    ASMIN_PORT=8000

WORKDIR /app
RUN groupadd --system asmin && useradd --system --gid asmin --home-dir /app asmin
COPY asmin ./asmin
COPY main.py ./main.py
COPY data ./data
USER asmin
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2).read()" || exit 1
CMD ["python", "main.py", "serve", "--host", "0.0.0.0", "--port", "8000"]
