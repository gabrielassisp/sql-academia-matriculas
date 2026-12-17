"""Gera sql/postgres/carga_dbeaver.sql (schema + inserts + view) a partir de data/*.csv.

O arquivo roda em qualquer cliente, comando por comando ou de uma vez:
  - todas as tabelas vão qualificadas com academia., sem depender do search_path;
  - a view não tem linha em branco, porque o DBeaver trata linha vazia como fim de comando.
"""

import csv
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TABELAS = ["consultores", "alunos", "planos", "matriculas", "eventos"]


def literal(v: str) -> str:
    if v == "":
        return "null"
    if v in ("True", "False"):
        return v.lower()
    try:
        float(v)
        return v
    except ValueError:
        return "'" + v.replace("'", "''") + "'"


def qualificar(sql: str) -> str:
    nomes = "|".join(TABELAS)
    return re.sub(rf"\b(create table|references|from|join)\s+({nomes})\b", r"\1 academia.\2", sql)


def sem_linhas_vazias(sql: str) -> str:
    return "\n".join(linha for linha in sql.splitlines() if linha.strip()) + "\n"


def main() -> None:
    out = [
        "-- Carga completa para rodar no DBeaver (ou qualquer cliente): Alt+X executa o script inteiro.",
        '-- Cria o schema "academia", as tabelas, os dados e a view academia.classificacao.',
        "-- Gerado a partir de data/*.csv por scripts/gerar_carga_postgres.py.",
        "",
        "drop schema if exists academia cascade;",
        "create schema academia;",
        "",
        qualificar((RAIZ / "sql" / "01_schema.sql").read_text(encoding="utf-8")),
    ]
    for tabela in TABELAS:
        linhas = list(csv.reader(open(RAIZ / "data" / f"{tabela}.csv", encoding="utf-8")))
        colunas = ", ".join(linhas[0])
        for i in range(1, len(linhas), 200):
            valores = ",\n".join("(" + ", ".join(literal(v) for v in r) + ")" for r in linhas[i:i + 200])
            out.append(f"insert into academia.{tabela} ({colunas}) values\n{valores};\n")
    view = (RAIZ / "sql" / "postgres" / "03_view.sql").read_text(encoding="utf-8")
    out.append(sem_linhas_vazias(qualificar(view)))
    (RAIZ / "sql" / "postgres" / "carga_dbeaver.sql").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
