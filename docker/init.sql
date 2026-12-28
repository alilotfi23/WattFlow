-- Executed once by the PostgreSQL image on an empty data volume.
-- psql quotes these variables as SQL literals, including any embedded quotes.
\getenv loader_password WATTFLOW_PASSWORD
\getenv reader_password READER_PASSWORD
create role wattflow login password :'loader_password';
create role grafana_reader login password :'reader_password';
grant create on database wattflow to wattflow;
create schema raw authorization wattflow;
create schema analytics authorization wattflow;

-- dbt replaces tables on rebuild. Keep SELECT grants on their replacements.
grant usage on schema analytics to grafana_reader;
alter default privileges for role wattflow in schema analytics
    grant select on tables to grafana_reader;
alter role grafana_reader set default_transaction_read_only = on;
