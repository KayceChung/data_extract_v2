FROM python:3.11-slim

WORKDIR /app

COPY scraper_nha_xe/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY scraper_nha_xe/ ./scraper_nha_xe/

ENV PORT=8080

EXPOSE 8080

CMD ["sh", "-c", "uvicorn scraper_nha_xe.server:app --host 0.0.0.0 --port ${PORT:-8080}"]
