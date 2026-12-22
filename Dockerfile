# Dockerfile для бэкенда Component Hunter (FastAPI)
FROM python:3.13-slim

WORKDIR /app

# Установка системных зависимостей для Chrome/undetected-chromedriver
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    curl \
    unzip \
    fonts-liberation \
    libasound2 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libcups2 \
    libdbus-1-3 \
    libdrm2 \
    libgbm1 \
    libgtk-3-0 \
    libnspr4 \
    libnss3 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    xdg-utils \
    && rm -rf /var/lib/apt/lists/*

# Установка Google Chrome
RUN wget -q -O - https://dl-ssl.google.com/linux/linux_signing_key.pub | apt-key add - \
    && echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" > /etc/apt/sources.list.d/google-chrome.list \
    && apt-get update \
    && apt-get install -y google-chrome-stable \
    && rm -rf /var/lib/apt/lists/*

# Копирование зависимостей
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование кода приложения
COPY dnsight/ ./dnsight/
COPY app/ ./app/
COPY migrations/ ./migrations/
COPY alembic.ini ./
COPY .env.example ./

# Создание директорий для логов и бэкапов
RUN mkdir -p logs backups

# Переменные окружения
ENV DATABASE_URL=sqlite:////data/dnsight.db
ENV ALLOWED_ORIGINS="*"
ENV PYTHONUNBUFFERED=1

# Точка монтирования для данных
VOLUME ["/data", "/logs", "/backups"]

# Открытый порт
EXPOSE 8000

# Команда запуска
CMD ["uvicorn", "app.main:app", "host", "0.0.0.0", "port", "8000"]