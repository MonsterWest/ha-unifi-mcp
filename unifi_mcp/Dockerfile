FROM python:3.13-slim-bookworm
WORKDIR /opt/unifi
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt install.sh prepare_wheels.py ./
RUN sh install.sh
COPY run.py tool_catalog.py ./
CMD ["python", "/opt/unifi/run.py"]
