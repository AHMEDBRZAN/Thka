FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg nodejs fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && playwright install --with-deps chromium
COPY . .
ENV ALF_DATA=/data
VOLUME /data
EXPOSE 7860
# كلمة الدخول تظهر في السجل، أو حددها بنفسك: -e ALF_PASSWORD=...
CMD ["sh","-c","python -m studio setup; exec python -m studio serve --host 0.0.0.0 --no-browser"]
