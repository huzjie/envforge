# envforge 运行镜像 —— 零第三方依赖，所以镜像可以很小
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ENVFORGE_LOG=info

WORKDIR /app

# 先只拷依赖描述，利用层缓存（本项目无依赖，此步几乎瞬时）
COPY pyproject.toml README.md ./
COPY envforge ./envforge

RUN pip install --no-cache-dir -e .

COPY configs ./configs
COPY data ./data
COPY scripts ./scripts
COPY docs ./docs

# 非 root 运行
RUN useradd -m -u 10001 envforge && chown -R envforge:envforge /app
USER envforge

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=3).status==200 else 1)"

CMD ["python", "-m", "envforge", "--config", "configs/default.yaml", "serve", "--host", "0.0.0.0", "--port", "8080"]
