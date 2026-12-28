# Use separate environments so Airflow's dependency constraints cannot change dbt.
FROM python:3.12-slim AS pipeline
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    WATTFLOW_BIN=/opt/data/bin PYTHONPATH=/opt/wattflow \
    DBT_SEND_ANONYMOUS_USAGE_STATS=false
WORKDIR /opt/wattflow
COPY requirements.txt requirements-dbt.txt ./
RUN python -m venv /opt/data && /opt/data/bin/pip install --no-cache-dir \
    -r requirements.txt -r requirements-dbt.txt && /opt/data/bin/pip check
RUN useradd --uid 50000 --create-home --shell /bin/bash wattflow \
    && mkdir -p /opt/airflow && chown wattflow /opt/airflow /opt/wattflow
COPY --chown=wattflow wattflow/ wattflow/
COPY --chown=wattflow sql/ sql/
COPY --chown=wattflow dbt/ dbt/
COPY --chown=wattflow dags/ dags/
USER wattflow
CMD ["/opt/data/bin/python", "-m", "wattflow.bootstrap"]

# The scheduler and its local tasks share the application files and the data venv.
FROM pipeline AS scheduler
USER root
COPY requirements-airflow.txt ./
RUN python -m venv /opt/scheduler && /opt/scheduler/bin/pip install --no-cache-dir \
    -r requirements-airflow.txt \
    --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.12.txt
ENV PATH="/opt/scheduler/bin:${PATH}" AIRFLOW_HOME=/opt/airflow \
    AIRFLOW__CORE__DAGS_FOLDER=/opt/wattflow/dags \
    AIRFLOW__CORE__LOAD_EXAMPLES=False AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=False
USER wattflow
CMD ["airflow", "standalone"]
