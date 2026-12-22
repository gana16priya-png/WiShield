FROM node:24-bookworm-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci --ignore-scripts --no-audit
COPY frontend/index.html frontend/main.tsx frontend/chart.tsx frontend/edge.tsx frontend/style.css frontend/vite.config.mjs ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY wishield wishield
COPY --from=web /web/dist frontend/dist
RUN mkdir /data && chown 10001 /data
USER 10001
ENV WISHIELD_DATA=/data
CMD ["python","-B","-m","uvicorn","backend.app:create","--factory","--host","0.0.0.0","--port","8000","--no-access-log"]
