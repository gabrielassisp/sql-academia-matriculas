-- Classifica cada matrícula como nova ou como recuperação de aluno, uma linha por matrícula.
--
-- Regras (detalhes no README):
--   matricula_nova            matrícula nova ativa, aguardando o 1º pagamento, ou cancelada
--                             depois de 15 dias por motivo que não anula a venda
--   retorno_aluno             aluno inativo volta: "cadastro reativado" logo antes de
--                             "nova matrícula #N registrada", no mesmo dia, sem transferência
--                             de unidade logo antes
--   recuperacao_troca_plano   cancelamento revertido e, em até 10 dias, troca de plano
--   recuperacao_renovacao     cancelamento revertido e renovação antecipada em até 2 dias
--
-- Quando uma matrícula cai em mais de uma regra, vale a de menor prioridade
-- (matrícula nova primeiro). Isso substitui uma cadeia de NOT IN entre as regras.

with

consultor_valido as (
    select consultor_id, nome
    from consultores
    where not conta_sistema
),

-- O log é texto livre: extrai o tipo do evento e os números de matrícula citados.
evento as (
    select
        e.*,
        case
            when regexp_matches(descricao, '(?i)^nova matrícula #\d+ registrada')            then 'matricula_adicionada'
            when regexp_matches(descricao, '(?i)^cadastro reativado')                       then 'cadastro_reativado'
            when regexp_matches(descricao, '(?i)^transferência de unidade')                    then 'transferencia_unidade'
            when regexp_matches(descricao, '(?i)^cancelamento da matrícula #\d+ revertido')  then 'cancelamento_revertido'
            when regexp_matches(descricao, '(?i)^matrícula #\d+ trocada pela matrícula #\d+') then 'troca_plano'
            when regexp_matches(descricao, '(?i)^matrícula #\d+ renovada antes do vencimento')        then 'renovacao_antecipada'
        end                                                          as tipo,
        try_cast(regexp_extract(descricao, '#(\d+)', 1) as integer)  as matricula_citada,
        try_cast(regexp_extract(descricao, 'pela matrícula #(\d+)', 1) as integer) as matricula_destino
    from eventos e
),

-- Eventos anteriores do mesmo aluno, na ordem em que o sistema gravou.
evento_seq as (
    select
        *,
        lag(tipo, 1) over w     as tipo_anterior,
        lag(tipo, 2) over w     as tipo_antes_do_anterior,
        lag(ocorrido_em, 1) over w as ocorrido_anterior
    from evento
    window w as (partition by aluno_id order by evento_id)
),

matricula_nova as (
    select
        c.matricula_id,
        'matricula_nova'                                      as classificacao,
        1                                                 as prioridade,
        coalesce(c.data_inicio, c.data_matricula)           as data_referencia,
        c.consultor_id
    from matriculas c
    join consultor_valido v using (consultor_id)
    where c.origem = 'nova'
      and (
            c.status in ('ativa', 'aguardando_pagamento')
         or (c.status = 'cancelada'
             and c.data_cancelamento - c.data_inicio > 15
             and c.motivo_cancelamento not in ('desistencia', 'erro_cadastro'))
      )
),

retorno_aluno as (
    select
        s.matricula_citada                                 as matricula_id,
        'retorno_aluno'                               as classificacao,
        2                                                 as prioridade,
        cast(s.ocorrido_em as date)                       as data_referencia,
        s.usuario_id                                      as consultor_id
    from evento_seq s
    join matriculas c on c.matricula_id = s.matricula_citada
    join consultor_valido v on v.consultor_id = s.usuario_id
    where s.tipo = 'matricula_adicionada'
      and s.tipo_anterior = 'cadastro_reativado'
      and cast(s.ocorrido_anterior as date) = cast(s.ocorrido_em as date)
      and coalesce(s.tipo_antes_do_anterior, '') <> 'transferencia_unidade'
      and c.status = 'ativa'
),

recuperacao_troca_plano as (
    select
        m.matricula_destino                                as matricula_id,
        'recuperacao_troca_plano'                              as classificacao,
        3                                                 as prioridade,
        cast(m.ocorrido_em as date)                       as data_referencia,
        m.usuario_id                                      as consultor_id
    from evento r
    join evento m
      on  m.aluno_id      = r.aluno_id
      and m.tipo            = 'troca_plano'
      and m.matricula_citada = r.matricula_citada
      and m.ocorrido_em     > r.ocorrido_em
      and m.ocorrido_em    <= r.ocorrido_em + interval 10 day
    join matriculas c on c.matricula_id = m.matricula_destino
    join consultor_valido v on v.consultor_id = m.usuario_id
    where r.tipo = 'cancelamento_revertido'
      and c.status = 'ativa'
),

recuperacao_renovacao as (
    select
        n.matricula_citada                                 as matricula_id,
        'recuperacao_renovacao'                             as classificacao,
        4                                                 as prioridade,
        cast(n.ocorrido_em as date)                       as data_referencia,
        n.usuario_id                                      as consultor_id
    from evento r
    join evento n
      on  n.aluno_id      = r.aluno_id
      and n.tipo            = 'renovacao_antecipada'
      and n.matricula_citada = r.matricula_citada
      and n.ocorrido_em     > r.ocorrido_em
      and n.ocorrido_em    <= r.ocorrido_em + interval 2 day
    join matriculas c on c.matricula_id = n.matricula_citada
    join consultor_valido v on v.consultor_id = n.usuario_id
    where r.tipo = 'cancelamento_revertido'
      and c.status = 'ativa'
),

candidatos as (
    select * from matricula_nova
    union all select * from retorno_aluno
    union all select * from recuperacao_troca_plano
    union all select * from recuperacao_renovacao
),

-- Uma linha por matrícula: fica a regra de maior prioridade.
classificado as (
    select
        *,
        row_number() over (partition by matricula_id order by prioridade, data_referencia) as ordem
    from candidatos
)

select
    k.matricula_id,
    k.classificacao,
    k.data_referencia,
    c.aluno_id,
    p.nome   as plano,
    p.valor,
    v.nome   as consultor
from classificado k
join matriculas c using (matricula_id)
join planos p using (plano_id)
join consultores v on v.consultor_id = k.consultor_id
where k.ordem = 1
order by k.data_referencia, k.matricula_id;
