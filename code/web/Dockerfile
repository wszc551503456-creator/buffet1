# syntax = docker/dockerfile:1

# === 构建阶段 ===
FROM node:22-slim AS build

WORKDIR /app

# 安装 Python（运行 build-data.py 用）
RUN apt-get update && apt-get install -y python3 && \
    rm -rf /var/lib/apt/lists/*

# 复制前端依赖并安装
COPY code/web/package.json code/web/package-lock.json* code/web/
WORKDIR /app/code/web
RUN npm ci

# 按原目录结构复制文件
COPY code/ /app/code/
COPY wiki/ /app/wiki/
COPY raw/ /app/raw/

# 构建前端数据（从 wiki/ 生成 public/data/）
WORKDIR /app
RUN python3 code/web/scripts/build-data.py

# 构建 Vue 前端（生成 dist/）
WORKDIR /app/code/web
RUN npx vite build

# === 生产阶段 ===
FROM node:22-slim AS production

WORKDIR /app

# 只复制运行时需要的文件
COPY --from=build /app/code/web/dist ./dist
COPY --from=build /app/code/web/public/data ./public/data
COPY --from=build /app/code/web/package.json ./
COPY --from=build /app/code/web/server.js ./

# 安装生产依赖
RUN npm ci --omit=dev

ENV NODE_ENV=production
ENV PORT=3000

EXPOSE 3000

CMD ["node", "server.js"]
