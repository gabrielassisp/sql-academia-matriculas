"""Gera sql/postgres/carga_dbeaver.sql (schema + inserts + view) a partir de data/*.csv."""
import csv
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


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


def main() -> None:
    out = [
        "-- Carga completa para rodar no DBeaver (ou qualquer cliente): Alt+X executa o script inteiro.",
        '-- Cria o schema "academia", as tabelas, os dados e a view academia.classificacao.',
        "-- Gerado a partir de data/*.csv por scripts/gerar_carga_postgres.py.",
        "",
        "drop schema if exists academia cascade;",
        "create schema academia;",
        "set search_path to academia;",
        "",
        (RAIZ / "sql" / "01_schema.sql").read_text(encoding="utf-8"),
    ]
    for tabela in ["consultores", "alunos", "planos", "matriculas", "eventos"]:
        linhas = list(csv.reader(open(RAIZ / "data" / f"{tabela}.csv", encoding="utf-8")))
        colunas = ", ".join(linhas[0])
        for i in range(1, len(linhas), 200):
            valores = ",\n".join("(" + ", ".join(literal(v) for v in r) + ")" for r in linhas[i:i + 200])
            out.append(f"insert into {tabela} ({colunas}) values\n{valores};\n")
    # O DBeaver trata linha em branco como fim de comando: a view vai sem linhas vazias.
    view = (RAIZ / "sql" / "postgres" / "03_view.sql").read_text(encoding="utf-8")
    out.append("\n".join(linha for linha in view.splitlines() if linha.strip()) + "\n")
    (RAIZ / "sql" / "postgres" / "carga_dbeaver.sql").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
