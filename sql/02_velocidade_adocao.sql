-- 02. Quais cidades adotaram o Pix mais rápido?
-- Régua: quantos meses, contados a partir de nov/2020, até a parte dos moradores
-- que pagou com Pix no mês chegar a 50% pela primeira vez.
-- Só cidades com 100 mil habitantes ou mais (Censo 2022), para evitar o vaivém
-- de cidades muito pequenas. Desempate: quem tinha a maior parte em nov/2021.
-- Cidades que nunca chegaram a 50% ficam no fim.
WITH taxa AS (
    SELECT p.anomes, p.municipio_ibge, m.nome, m.uf, m.populacao,
           100.0 * p.qt_pes_pagador_pf / m.populacao AS pct_pagaram,
           -- meses desde nov/2020 (nov/2020 = 0)
           (p.anomes / 100 - 2020) * 12 + (p.anomes % 100) - 11 AS meses_desde_lancamento
    FROM pix p
    JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
    WHERE m.populacao >= 100000
),
primeira_vez AS (            -- primeiro mês com 50% ou mais
    SELECT municipio_ibge, anomes, meses_desde_lancamento,
           ROW_NUMBER() OVER (PARTITION BY municipio_ibge ORDER BY anomes) AS ordem
    FROM taxa
    WHERE pct_pagaram >= 50
),
um_ano AS (                   -- foto de nov/2021, um ano de Pix
    SELECT municipio_ibge, pct_pagaram FROM taxa WHERE anomes = 202111
),
ultimo AS (
    SELECT municipio_ibge, pct_pagaram FROM taxa WHERE anomes = (SELECT MAX(anomes) FROM pix)
)
SELECT RANK() OVER (ORDER BY f.meses_desde_lancamento IS NULL, f.meses_desde_lancamento, ROUND(u.pct_pagaram, 1) DESC) AS posicao,
       t.nome, t.uf, t.populacao,
       f.anomes AS mes_chegou_50,
       f.meses_desde_lancamento AS meses_ate_50,
       ROUND(u.pct_pagaram, 1) AS pct_pagaram_nov2021,
       ROUND(l.pct_pagaram, 1) AS pct_pagaram_ultimo_mes,
       t.municipio_ibge
FROM (SELECT DISTINCT municipio_ibge, nome, uf, populacao FROM taxa) t
LEFT JOIN primeira_vez f ON f.municipio_ibge = t.municipio_ibge AND f.ordem = 1
LEFT JOIN um_ano u ON u.municipio_ibge = t.municipio_ibge
LEFT JOIN ultimo l ON l.municipio_ibge = t.municipio_ibge
ORDER BY posicao;
