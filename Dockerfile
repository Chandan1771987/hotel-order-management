FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATA_DIR=/data
WORKDIR /app

COPY requirements.txt requirements-s3.txt ./
RUN pip install --no-cache-dir -r requirements-s3.txt

COPY . .
RUN useradd --uid 1000 --create-home hotel && install -d -o hotel -g hotel /data
USER hotel
VOLUME /data
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --start-interval=2s \
  CMD ["python", "-c", "import http.client as h; c = h.HTTPConnection('127.0.0.1', 8000, timeout=4); c.request('GET', '/users/sign_in'); raise SystemExit(c.getresponse().status >= 500)"]

CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn hotel.wsgi --bind 0.0.0.0:8000 --workers 2 --threads 4"]
