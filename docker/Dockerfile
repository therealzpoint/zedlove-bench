
```dockerfile
# FILE: docker/Dockerfile
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/zedlove

COPY bench/requirements.txt bench/requirements.txt
RUN pip install --no-cache-dir -r bench/requirements.txt

COPY bench bench
COPY data data

EXPOSE 8000

# Start rater UI, then run a single benchmark pass
CMD sh -c "python bench/rating_ui/app.py & sleep 1 && python bench/runner.py --suite mock --n-runs 1 --rater-host http://localhost:8000 --auto-rate --seed 42 && python bench/report.py"
