"""Gera os dados fictícios da Academia Ritmo em data/*.csv.

Dois blocos:
  - cenários escritos à mão (matrículas 101 a 199), um para cada regra e para cada
    exceção. Os testes conferem a classificação de cada um.
  - volume aleatório com semente fixa (matrículas 1000+), para a consulta ter
    o que agregar.
"""

from __future__ import annotations

import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

CONSULTORES = [
    (1, "App / totem", True),
    (2, "Ana Ribeiro", False),
    (3, "Bruno Costa", False),
    (4, "Carla Mendes", False),
    (5, "Diego Alves", False),
]
PLANOS = [(1, "Mensal", 119.90), (2, "Trimestral", 99.90), (3, "Anual", 79.90)]
UNIDADES = ["Centro", "Zona Sul", "Zona Norte", "Shopping", "Universitária"]

alunos: list[tuple] = []
matriculas: list[dict] = []
eventos: list[tuple] = []


def aluno(aluno_id: int, nome: str, unidade: str = "Centro") -> None:
    alunos.append((aluno_id, nome, unidade))


def matricula(matricula_id, aluno_id, plano_id, consultor_id, origem, status, data_matricula,
              data_inicio=None, data_cancelamento=None, motivo=None, anterior=None) -> None:
    matriculas.append(dict(
        matricula_id=matricula_id, aluno_id=aluno_id, plano_id=plano_id,
        matricula_anterior_id=anterior, consultor_id=consultor_id, origem=origem, status=status,
        motivo_cancelamento=motivo, data_matricula=data_matricula, data_inicio=data_inicio,
        data_cancelamento=data_cancelamento,
    ))


def evento(aluno_id: int, usuario_id: int, quando: datetime, descricao: str) -> None:
    eventos.append((len(eventos) + 1, aluno_id, usuario_id, quando, descricao))


def d(texto: str) -> date:
    return date.fromisoformat(texto)


def t(texto: str) -> datetime:
    return datetime.fromisoformat(texto)


def cenarios() -> None:
    # 101: matrícula nova ativa
    aluno(1, "Aluno 01")
    matricula(101, 1, 2, 2, "nova", "ativa", d("2025-03-01"), d("2025-03-03"))

    # 102: aguardando o primeiro pagamento (conta pela data da matrícula)
    aluno(2, "Aluno 02")
    matricula(102, 2, 1, 3, "nova", "aguardando_pagamento", d("2025-03-10"))

    # 103: cancelou em 5 dias, não conta
    aluno(3, "Aluno 03")
    matricula(103, 3, 1, 2, "nova", "cancelada", d("2025-03-01"), d("2025-03-01"), d("2025-03-06"), "inadimplencia")

    # 104: cancelou depois de 30 dias por inadimplência, a venda continua valendo
    aluno(4, "Aluno 04")
    matricula(104, 4, 3, 4, "nova", "cancelada", d("2025-03-01"), d("2025-03-01"), d("2025-03-31"), "inadimplencia")

    # 105: cancelou depois de 30 dias por erro de cadastro, a venda é anulada
    aluno(5, "Aluno 05")
    matricula(105, 5, 2, 4, "nova", "cancelada", d("2025-03-01"), d("2025-03-01"), d("2025-03-31"), "erro_cadastro")

    # 106: feita pelo app, sem consultor
    aluno(6, "Aluno 06")
    matricula(106, 6, 1, 1, "nova", "ativa", d("2025-03-01"), d("2025-03-01"))

    # 108: aluno inativo volta com matrícula nova (retorno)
    aluno(7, "Aluno 07")
    matricula(107, 7, 1, 3, "nova", "cancelada", d("2024-02-01"), d("2024-02-01"), d("2024-11-30"), "inadimplencia")
    matricula(108, 7, 2, 3, "troca_plano", "ativa", d("2025-04-08"), d("2025-04-08"), anterior=107)
    evento(7, 1, t("2024-11-30 10:00"), "Matrícula #107 cancelada por inadimplência")
    evento(7, 1, t("2025-04-08 14:02:00"), "Cadastro reativado automaticamente: nova matrícula registrada")
    evento(7, 5, t("2025-04-08 14:02:01"), "Nova matrícula #108 registrada na recepção")

    # 110: mesmo padrão, mas logo depois de uma transferência de unidade (não é retorno)
    aluno(8, "Aluno 08")
    matricula(109, 8, 1, 2, "nova", "cancelada", d("2023-01-10"), d("2023-01-10"), d("2025-01-20"), "mudanca_cidade")
    matricula(110, 8, 1, 2, "troca_plano", "ativa", d("2025-05-02"), d("2025-05-02"), anterior=109)
    evento(8, 2, t("2025-05-02 08:00:00"), "Transferência de unidade: Centro para Zona Sul")
    evento(8, 1, t("2025-05-02 08:01:00"), "Cadastro reativado automaticamente: nova matrícula registrada")
    evento(8, 2, t("2025-05-02 08:01:01"), "Nova matrícula #110 registrada na recepção")

    # 112: cancelamento revertido e troca de plano 1 dia depois
    aluno(9, "Aluno 09")
    matricula(111, 9, 1, 3, "nova", "cancelada", d("2024-06-01"), d("2024-06-01"), d("2025-06-09"), "inadimplencia")
    matricula(112, 9, 3, 3, "troca_plano", "ativa", d("2025-06-10"), d("2025-06-10"), anterior=111)
    evento(9, 4, t("2025-06-09 16:00"), "Cancelamento da matrícula #111 revertido pela retenção")
    evento(9, 4, t("2025-06-10 11:00"), "Matrícula #111 trocada pela matrícula #112")

    # 114: troca de plano 14 dias depois da reversão, fora da janela
    aluno(10, "Aluno 10")
    matricula(113, 10, 1, 3, "nova", "cancelada", d("2024-06-01"), d("2024-06-01"), d("2025-06-01"), "inadimplencia")
    matricula(114, 10, 2, 3, "troca_plano", "ativa", d("2025-06-15"), d("2025-06-15"), anterior=113)
    evento(10, 4, t("2025-06-01 09:00"), "Cancelamento da matrícula #113 revertido pela retenção")
    evento(10, 4, t("2025-06-15 09:00"), "Matrícula #113 trocada pela matrícula #114")

    # 115: cancelamento revertido e renovação antecipada no dia seguinte
    aluno(11, "Aluno 11")
    matricula(115, 11, 2, 2, "troca_plano", "ativa", d("2024-07-01"), d("2024-07-01"))
    evento(11, 5, t("2025-07-03 18:00"), "Cancelamento da matrícula #115 revertido pela retenção")
    evento(11, 5, t("2025-07-04 10:20"), "Matrícula #115 renovada antes do vencimento por 12 meses")

    # 116: matrícula nova que 3 dias depois também tem reversão + renovação.
    # Cai em duas regras; fica uma linha só, como matrícula nova.
    aluno(12, "Aluno 12")
    matricula(116, 12, 2, 4, "nova", "ativa", d("2025-08-01"), d("2025-08-02"))
    evento(12, 2, t("2025-08-05 09:00"), "Cancelamento da matrícula #116 revertido pela retenção")
    evento(12, 2, t("2025-08-05 09:10"), "Matrícula #116 renovada antes do vencimento por 12 meses")


def volume(semente: int = 42, quantidade: int = 600) -> None:
    rnd = random.Random(semente)
    inicio = d("2025-01-01")
    for i in range(quantidade):
        aid, mid = 1000 + i, 1000 + i
        aluno(aid, f"Aluno {aid}", rnd.choice(UNIDADES))
        data = inicio + timedelta(days=rnd.randrange(0, 365))
        consultor = rnd.choices([1, 2, 3, 4, 5], weights=[2, 6, 5, 4, 4])[0]
        plano = rnd.choices([1, 2, 3], weights=[5, 3, 2])[0]
        sorte = rnd.random()
        if sorte < 0.08:
            matricula(mid, aid, plano, consultor, "nova", "aguardando_pagamento", data)
            continue
        inicio_aulas = data + timedelta(days=rnd.randrange(0, 4))
        if sorte < 0.78:
            matricula(mid, aid, plano, consultor, "nova", "ativa", data, inicio_aulas)
        else:
            dias = rnd.choice([3, 6, 10, 20, 45, 120])
            motivo = rnd.choice(["inadimplencia", "desistencia", "erro_cadastro", "mudanca_cidade"])
            matricula(mid, aid, plano, consultor, "nova", "cancelada", data, inicio_aulas,
                      inicio_aulas + timedelta(days=dias), motivo)
            # parte das canceladas por inadimplência é recuperada pela retenção
            if motivo == "inadimplencia" and rnd.random() < 0.5:
                quando = datetime.combine(inicio_aulas + timedelta(days=dias), datetime.min.time()) + timedelta(hours=10)
                nova = 5000 + i
                usuario = rnd.choice([2, 3, 4, 5])
                matricula(nova, aid, min(plano + 1, 3), usuario, "troca_plano", "ativa",
                          (quando + timedelta(days=1)).date(), (quando + timedelta(days=1)).date(), anterior=mid)
                evento(aid, usuario, quando, f"Cancelamento da matrícula #{mid} revertido pela retenção")
                evento(aid, usuario, quando + timedelta(days=rnd.choice([1, 3, 14])),
                       f"Matrícula #{mid} trocada pela matrícula #{nova}")


def gravar() -> None:
    DATA.mkdir(exist_ok=True)
    for f in DATA.glob("*.csv"):
        f.unlink()
    with open(DATA / "consultores.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["consultor_id", "nome", "conta_sistema"]); w.writerows(CONSULTORES)
    with open(DATA / "planos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["plano_id", "nome", "valor"]); w.writerows(PLANOS)
    with open(DATA / "alunos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["aluno_id", "nome", "unidade"]); w.writerows(alunos)
    with open(DATA / "matriculas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(matriculas[0])); w.writeheader(); w.writerows(matriculas)
    with open(DATA / "eventos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["evento_id", "aluno_id", "usuario_id", "ocorrido_em", "descricao"]); w.writerows(eventos)


if __name__ == "__main__":
    cenarios()
    volume()
    gravar()
    print(f"{len(alunos)} alunos, {len(matriculas)} matrículas, {len(eventos)} eventos em {DATA}")
