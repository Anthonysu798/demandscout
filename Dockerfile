FROM python:3.12-slim
RUN pip install --no-cache-dir uv
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY skills ./skills
RUN uv pip install --system --no-cache .
ENV DEMANDSCOUT_CACHE_DIR=/data
VOLUME /data
EXPOSE 8765
# Requires DEMANDSCOUT_HTTP_TOKEN; the server refuses to start without it.
CMD ["demandscout", "serve", "--http", "--host", "0.0.0.0", "--port", "8765"]
