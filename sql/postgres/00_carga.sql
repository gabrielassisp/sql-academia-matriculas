-- Cria o schema "academia" e carrega os CSVs de data/.
-- Rode com psql a partir da raiz do repositório:
--   psql -U postgres -f sql/postgres/00_carga.sql

drop schema if exists academia cascade;
create schema academia;
set search_path to academia;

\i sql/01_schema.sql

\copy consultores from 'data/consultores.csv' with (format csv, header true)
\copy alunos      from 'data/alunos.csv'      with (format csv, header true)
\copy planos      from 'data/planos.csv'      with (format csv, header true)
\copy matriculas  from 'data/matriculas.csv'  with (format csv, header true)
\copy eventos     from 'data/eventos.csv'     with (format csv, header true)

-- A consulta vira uma view, para abrir direto no DBeaver ou no pgAdmin.
\i sql/postgres/03_view.sql
