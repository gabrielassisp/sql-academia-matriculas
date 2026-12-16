import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from rodar import classificar, conectar  # noqa: E402

ESPERADO = {
    101: "matricula_nova",           # ativa
    102: "matricula_nova",           # aguardando o primeiro pagamento
    103: None,                       # cancelou em 5 dias
    104: "matricula_nova",           # cancelou depois de 15 dias por inadimplência
    105: None,                       # cancelou por erro de cadastro
    106: None,                       # feita pelo app, sem consultor
    108: "retorno_aluno",            # cadastro reativado + matrícula nova no mesmo dia
    110: None,                       # mesmo padrão, mas após transferência de unidade
    112: "recuperacao_troca_plano",  # reversão + troca de plano em 1 dia
    114: None,                       # troca de plano 14 dias depois da reversão
    115: "recuperacao_renovacao",    # reversão + renovação antecipada no dia seguinte
    116: "matricula_nova",           # cai em duas regras, vale a matrícula nova
}


@pytest.fixture(scope="module")
def resultado():
    con = conectar()
    return {r[0]: r for r in classificar(con).fetchall()}


@pytest.mark.parametrize("matricula, classe", ESPERADO.items())
def test_cenario(resultado, matricula, classe):
    obtido = resultado.get(matricula)
    assert (obtido[1] if obtido else None) == classe


def test_uma_linha_por_matricula():
    ids = [r[0] for r in classificar(conectar()).fetchall()]
    assert len(ids) == len(set(ids))


def test_data_da_matricula_aguardando_pagamento(resultado):
    assert str(resultado[102][2]) == "2025-03-10"


def test_consultor_do_retorno_vem_do_evento(resultado):
    assert resultado[108][6] == "Diego Alves"
