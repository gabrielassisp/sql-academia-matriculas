-- Antes: o log como o sistema grava (alunos 9 e 10)
select evento_id, aluno_id, ocorrido_em, descricao
from academia.eventos
where aluno_id in (9, 10)
order by evento_id;

-- Depois: o que a consulta devolve para as matrículas desses alunos
-- (a 114 não aparece: a troca de plano veio 14 dias depois da reversão, fora da janela de 10)
select *
from academia.classificacao
where aluno_id in (9, 10);

-- Resumo
select classificacao, count(*) as matriculas, sum(valor) as receita_mensal
from academia.classificacao
group by 1
order by 2 desc;
