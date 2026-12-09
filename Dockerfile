FROM node:24-trixie-slim AS builder

WORKDIR /src

COPY ./src ./src
COPY ./public ./public
COPY package.json package-lock.json vite.config.ts tsconfig.json tsconfig.node.json tsconfig.app.json index.html ./

RUN npm ci
RUN npm run build


FROM python:3.14-slim-trixie

EXPOSE 8000
WORKDIR /movera

# 安裝 gosu，它是 Debian/Ubuntu 上安全的權限切換工具
# 並清理 apt 快取以保持鏡像大小
# 移除基底 image 內建的 pip：執行期只用 uv，pip 也會被弱點掃描誤報其 vendored 套件
RUN apt-get update && \
    apt-get install -y --no-install-recommends gosu && \
    rm -rf /var/lib/apt/lists/* && \
    python -m pip uninstall -y pip

# 複製 entrypoint 腳本到鏡像中
COPY ./entrypoint.sh /usr/local/bin/
# 賦予它執行權限
RUN chmod +x /usr/local/bin/entrypoint.sh

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# 只複製執行期需要的檔案，前端原始碼僅在 builder stage 使用
COPY pyproject.toml uv.lock package.json alembic.ini main.py README.md LICENSE ./
COPY ./backend ./backend
COPY ./migration ./migration
COPY ./scripts ./scripts
COPY ./database ./database
COPY --from=builder /src/dist /movera/dist

RUN uv sync --locked

# 設定 entrypoint，容器啟動時會先執行此腳本
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]

# CMD 會作為參數傳遞給 ENTRYPOINT
CMD ["uv", "run", "main.py"]
