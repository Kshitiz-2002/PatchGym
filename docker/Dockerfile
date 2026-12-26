# The sandbox image. It holds Python, pytest and patch, and nothing from this repository's
# tasks: hidden tests are only ever sent to a scoring container.
FROM python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d

RUN apt-get update \
    && apt-get install -y --no-install-recommends patch \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir pytest==9.2.0

# Owned by root, so code under test cannot change how it is judged.
COPY pg_report.py pytest.ini run_tests.sh /opt/patchgym/
RUN chmod -R a+rX /opt/patchgym && useradd --uid 10001 --no-create-home agent

ENV PYTHONPATH=/opt/patchgym \
    PYTHONSAFEPATH=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONHASHSEED=0

USER 10001
WORKDIR /work
