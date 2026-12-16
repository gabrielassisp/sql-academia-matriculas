-- Rede de academias fictícia "Academia Ritmo".
-- As matrículas guardam o estado atual; o log de eventos guarda o que aconteceu
-- em texto livre, do jeito que muitos sistemas de gestão gravam (por isso o regex mais adiante).

create table consultores (
    consultor_id  integer primary key,
    nome          varchar not null,
    conta_sistema boolean not null default false   -- app e totem de autoatendimento, não contam como consultor
);

create table alunos (
    aluno_id integer primary key,
    nome     varchar not null,
    unidade  varchar not null
);

create table planos (
    plano_id integer primary key,
    nome     varchar not null,
    valor    decimal(10, 2) not null
);

create table matriculas (
    matricula_id          integer primary key,
    aluno_id              integer not null references alunos,
    plano_id              integer not null references planos,
    matricula_anterior_id integer,                 -- preenchido em troca de plano
    consultor_id          integer references consultores,
    origem                varchar not null,        -- 'nova' | 'troca_plano'
    status                varchar not null,        -- 'ativa' | 'aguardando_pagamento' | 'cancelada'
    motivo_cancelamento   varchar,                 -- 'inadimplencia' | 'desistencia' | 'erro_cadastro' | 'mudanca_cidade'
    data_matricula        date not null,
    data_inicio           date,
    data_cancelamento     date
);

create table eventos (
    evento_id   integer primary key,               -- crescente na ordem em que foi gravado
    aluno_id    integer not null references alunos,
    usuario_id  integer references consultores,
    ocorrido_em timestamp not null,
    descricao   varchar not null                   -- texto livre gerado pelo sistema
);
