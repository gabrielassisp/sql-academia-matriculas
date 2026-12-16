"""Carrega data/*.csv num DuckDB em memória, roda a classificação e grava docs/resultado.csv."""

from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parent.parent


def conectar() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute((RAIZ / "sql" / "01_schema.sql").read_text(encoding="utf-8"))
    for tabela in ["consultores", "alunos", "planos", "matriculas", "eventos"]:
        con.execute(f"insert into {tabela} select * from read_csv_auto('{RAIZ / 'data' / (tabela + '.csv')}', header=true)")
    return con


def classificar(con: duckdb.DuckDBPyConnection):
    sql = (RAIZ / "sql" / "02_classificacao.sql").read_text(encoding="utf-8").rstrip().rstrip(";")
    return con.sql(sql)


if __name__ == "__main__":
    con = conectar()
    resultado = classificar(con)
    resultado.write_csv(str(RAIZ / "docs" / "resultado.csv"))
    con.sql("select classificacao, count(*) as matriculas, sum(valor) as receita_mensal from resultado group by 1 order by 2 desc").show()
