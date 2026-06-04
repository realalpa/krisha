FROM python:3.11

WORKDIR /app
ENV PYTHONPATH=/app

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
RUN playwright install chromium --with-deps

COPY . .
