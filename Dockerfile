FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci
COPY frontend ./frontend
RUN npm run build

FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY manage.py ./
COPY config ./config
COPY events ./events
COPY --from=frontend /build/events/static/events/react ./events/static/events/react
RUN DJANGO_SECRET_KEY=collectstatic-build-only python manage.py collectstatic --noinput     && useradd --uid 10001 --create-home eventora     && mkdir /app/media     && chown eventora /app/media
USER eventora
EXPOSE 10000
CMD ["sh", "-c", "exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-10000} --workers 2 --access-logfile -"]
