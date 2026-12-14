-- 10. Campinas está à frente no Pix ou só acompanha as cidades do mesmo tamanho?
-- Último mês completo, cidades com 100 mil habitantes ou mais (Censo 2022).
-- Cada cidade entra numa faixa de porte e é comparada só com a própria faixa:
--   posicao_no_porte: 1 = maior parte de moradores pagando com Pix na faixa
--   percentil_no_porte: 0 = a menor da faixa, 100 = a maior
--   mediana_porte: mediana da faixa (SQLite não tem MEDIAN; sai da numeração
--                  das linhas: o valor do meio, ou a média dos dois do meio)
-- Ficam de fora as cidades acima de 100%, em que o denominador do Censo já não
-- representa quem usa a conta (ver Limitações no README).
-- A região sai do primeiro dígito do código do IBGE.
WITH ultimo AS (
    SELECT m.municipio_ibge, m.nome, m.uf, m.populacao,
           CASE m.municipio_ibge / 1000000
                WHEN 1 THEN 'Norte' WHEN 2 THEN 'Nordeste' WHEN 3 THEN 'Sudeste'
                WHEN 4 THEN 'Sul' ELSE 'Centro-Oeste' END AS regiao,
           CASE WHEN m.populacao >= 500000 THEN '500 mil ou mais'
                ELSE '100 a 500 mil' END AS porte,
           100.0 * p.qt_pes_pagador_pf / m.populacao AS pct_pagaram
    FROM pix p
    JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
    WHERE p.anomes = (SELECT MAX(anomes) FROM pix)
      AND m.populacao >= 100000
),
no_porte AS (
    SELECT u.*,
           ROW_NUMBER()   OVER (PARTITION BY porte ORDER BY pct_pagaram)      AS ordem_crescente,
           COUNT(*)       OVER (PARTITION BY porte)                           AS cidades_no_porte,
           RANK()         OVER (PARTITION BY porte ORDER BY pct_pagaram DESC) AS posicao_no_porte,
           PERCENT_RANK() OVER (PARTITION BY porte ORDER BY pct_pagaram)      AS percentil
    FROM ultimo u
    WHERE pct_pagaram <= 100
),
mediana AS (
    SELECT porte, AVG(pct_pagaram) AS mediana_porte
    FROM no_porte
    WHERE ordem_crescente IN ((cidades_no_porte + 1) / 2, (cidades_no_porte + 2) / 2)
    GROUP BY porte
)
SELECT n.porte, n.posicao_no_porte, n.cidades_no_porte,
       n.nome, n.uf, n.regiao, n.populacao,
       ROUND(n.pct_pagaram, 2) AS pct_pagaram,
       ROUND(md.mediana_porte, 2) AS mediana_porte,
       ROUND(n.pct_pagaram - md.mediana_porte, 2) AS dif_mediana_porte,
       ROUND(100 * n.percentil, 1) AS percentil_no_porte,
       n.municipio_ibge
FROM no_porte n
JOIN mediana md ON md.porte = n.porte
ORDER BY n.porte DESC, n.posicao_no_porte;
