FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY DAVAI /app/DAVAI

WORKDIR /app/DAVAI

# database and collected static files live outside the app directory
ENV DJANGO_DB=/data/davaiprod.db.sqlite3 \
    DJANGO_OLD_DB=/data/davaiprod.db.sqlite3 \
    DJANGO_STATIC_ROOT=/app/staticroot

VOLUME /data
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py collectstatic --noinput && exec gunicorn DAVAI.wsgi:application --bind 0.0.0.0:8000 --workers 2 --timeout 120"]

