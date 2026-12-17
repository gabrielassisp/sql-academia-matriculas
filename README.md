# Classificação de matrículas e recuperação de alunos em SQL

Numa rede de academias, "quantas matrículas cada consultor fez no mês" parece uma contagem simples. Não é: parte das matrículas é cancelada em poucos dias, parte dos alunos volta depois de sair, e a equipe de retenção recupera quem pediu cancelamento. O sistema de gestão registra cada uma dessas situações de um jeito, quase sempre em texto livre. Se a consulta só conta matrículas novas, ela erra a comissão e esconde o trabalho da retenção.

Este repositório resolve esse problema com uma consulta SQL que lê as matrículas e o log de eventos e devolve **uma linha por matrícula**, classificada como matrícula nova, retorno de aluno ou um dos dois tipos de recuperação.

O cenário é fictício (a rede "Academia Ritmo"), e os dados são gerados por script com semente fixa.

## Regras

| Classificação | Quando | Data que vale |
|---|---|---|
| `matricula_nova` | Matrícula nova ativa ou aguardando o primeiro pagamento. Se foi cancelada, só conta quando durou mais de 15 dias e o motivo não anula a venda (desistência ou erro de cadastro). | Início das aulas (ou data da matrícula, se ainda não pagou) |
| `retorno_aluno` | No log, "cadastro reativado" aparece **imediatamente antes** de "nova matrícula #N registrada", no mesmo dia. Não vale se o evento anterior a esses dois foi uma transferência de unidade. | Dia do evento |
| `recuperacao_troca_plano` | Cancelamento revertido e, **em até 10 dias**, troca dessa matrícula por outro plano. | Dia da troca |
| `recuperacao_renovacao` | Cancelamento revertido e renovação antecipada da mesma matrícula **em até 2 dias**. | Dia da renovação |

Matrículas feitas pelo app ou pelo totem não contam para nenhum consultor. No retorno e nas recuperações, o crédito vai para quem registrou o evento, não para quem fez a matrícula original.

## Como a consulta resolve

O arquivo [`sql/02_classificacao.sql`](sql/02_classificacao.sql) é uma sequência de CTEs:

1. **`evento`**: o log é texto livre. Um `case` com regex dá um tipo a cada linha, e `regexp_extract` tira os números de matrícula citados (`#111`, `pela matrícula #112`).
2. **`evento_seq`**: `lag()` sobre os eventos de cada aluno, na ordem em que foram gravados. É o que permite dizer "imediatamente antes" e olhar dois eventos para trás para achar a transferência de unidade.
3. **Uma CTE por regra**, cada uma com a sua janela de tempo (`interval 10 day`, `interval 2 day`) e uma prioridade.
4. **`classificado`**: junta todas e usa `row_number()` por matrícula, ordenado pela prioridade. Uma matrícula que cai em duas regras fica com uma linha só.

O passo 4 troca a forma mais comum de fazer isso, que é encadear `not in (select ... from regra_anterior)` em cada regra. Com a prioridade explícita, adicionar uma regra nova é escrever uma CTE e um número, sem mexer nas outras.

## Antes e depois

Rodando no PostgreSQL pelo DBeaver: à esquerda, o log como o sistema grava; à direita, o que a consulta decide para cada troca de plano.

![Antes e depois da consulta no DBeaver](docs/antes-depois.png)

Aluno 9, como está no log:

| evento | ocorrido em | descrição |
|---|---|---|
| 7 | 2025-06-09 16:00 | Cancelamento da matrícula #111 revertido pela retenção |
| 8 | 2025-06-10 11:00 | Matrícula #111 trocada pela matrícula #112 |

Saída da consulta:

| matrícula | classificação | data | plano | consultor |
|---|---|---|---|---|
| 112 | recuperacao_troca_plano | 2025-06-10 | Anual | Carla Mendes |

O aluno 10 tem os mesmos dois eventos, mas com 14 dias entre eles, e por isso não entra como recuperação.

Resultado no conjunto completo (629 matrículas, 40 eventos):

| classificação | matrículas |
|---|---|
| matricula_nova | 447 |
| recuperacao_troca_plano | 11 |
| retorno_aluno | 1 |
| recuperacao_renovacao | 1 |

A saída inteira está em [`docs/resultado.csv`](docs/resultado.csv).

## Testes

[`tests/test_classificacao.py`](tests/test_classificacao.py) tem um cenário escrito à mão para cada regra e para cada exceção (cancelamento em 5 dias, erro de cadastro, matrícula pelo app, transferência de unidade, troca de plano fora da janela, matrícula em duas regras), além de checar que sai uma linha por matrícula. A CI do GitHub Actions gera os dados, confere que eles são reproduzíveis e roda os testes a cada push.

## Rodar

```bash
pip install -r requirements.txt
python scripts/gerar_dados.py   # data/*.csv
python scripts/rodar.py         # resumo no terminal e docs/resultado.csv
python -m pytest -q
```

A consulta roda no DuckDB.

### No PostgreSQL

A pasta [`sql/postgres/`](sql/postgres/) tem a mesma consulta na sintaxe do Postgres. O script de carga cria o schema `academia`, carrega os CSVs e publica a consulta como a view `academia.classificacao`:

```bash
psql -U postgres -f sql/postgres/00_carga.sql
psql -U postgres -f sql/postgres/04_antes_depois.sql
```

Sem acesso ao `psql`, abra [`sql/postgres/carga_dbeaver.sql`](sql/postgres/carga_dbeaver.sql) no DBeaver (ou em outro cliente) e execute o script inteiro. Ele traz o schema, os dados em `insert` e a view.

O resultado é o mesmo do DuckDB, linha por linha.
