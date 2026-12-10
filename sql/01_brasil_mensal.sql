-- 01. Pix no Brasil mês a mês
-- Pergunta: como o uso do Pix cresceu no país desde o lançamento?
-- Soma de todas as linhas do mês, inclusive a de município não informado.
-- "pagadores_pf" soma as pessoas físicas que pagaram com Pix no mês em cada
-- município (a parte dos moradores fica na consulta 08).
-- LAG(..., 12) traz o mesmo mês do ano anterior para calcular o crescimento anual.
WITH mensal AS (
    SELECT anomes,
           SUM(qt_pagador_pf)  AS transacoes_pf,
           SUM(qt_pagador_pj)  AS transacoes_pj,
           SUM(vl_pagador_pf + vl_pagador_pj) AS valor_total,
           SUM(qt_pes_pagador_pf) AS pagadores_pf,
           SUM(qt_recebedor_pj) AS recebidas_por_empresas,
           SUM(qt_recebedor_pf + qt_recebedor_pj) AS recebidas_total
    FROM pix
    GROUP BY anomes
)
SELECT anomes,
       transacoes_pf + transacoes_pj AS transacoes,
       valor_total,
       pagadores_pf,
       ROUND(100.0 * recebidas_por_empresas / recebidas_total, 1) AS pct_recebidas_por_empresas,
       ROUND(100.0 * ((transacoes_pf + transacoes_pj) * 1.0
             / LAG(transacoes_pf + transacoes_pj, 12) OVER (ORDER BY anomes) - 1), 1)
             AS crescimento_12m_pct
FROM mensal
ORDER BY anomes;
