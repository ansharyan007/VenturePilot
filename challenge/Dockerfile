FROM python:3.12.11-slim-bookworm
WORKDIR /app
COPY pyproject.toml requirements.txt ./
COPY src ./src
COPY data ./data
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir .
ENTRYPOINT ["python", "-m", "portfolio_sim.cli", "--days", "504", "--clients", "50"]
