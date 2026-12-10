-- 06. Todas as cidades, para a busca do painel.
-- Uma linha por município com a foto do último mês completo, a parte dos
-- moradores que pagou com Pix em novembro de cada ano e a posição nacional
-- entre as cidades com 100 mil habitantes ou mais (só as que ficam até 100%).
WITH taxa AS (
    SELECT p.anomes, m.municipio_ibge,
           100.0 * p.qt_pes_pagador_pf / m.populacao AS pct_pagaram,
           1.0 * p.qt_pagador_pf / m.populacao AS pix_hab,
           1000.0 * p.qt_pes_recebedor_pj / m.populacao AS empresas_mil_hab
    FROM pix p JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
),
ultimo AS (
    SELECT * FROM taxa WHERE anomes = (SELECT MAX(anomes) FROM pix)
),
grandes AS (
    SELECT u.municipio_ibge,
           RANK() OVER (ORDER BY u.pct_pagaram DESC) AS posicao_100mil
    FROM ultimo u JOIN municipios m ON m.municipio_ibge = u.municipio_ibge
    WHERE m.populacao >= 100000 AND u.pct_pagaram <= 100
)
SELECT m.municipio_ibge, m.nome, m.uf, m.populacao, m.rmc,
       ROUND(u.pct_pagaram, 1) AS pct_pagaram,
       ROUND(u.pix_hab, 1) AS pix_por_habitante,
       ROUND(u.empresas_mil_hab, 1) AS empresas_recebendo_por_mil_hab,
       g.posicao_100mil,
       ROUND(MAX(CASE WHEN t.anomes = 202111 THEN t.pct_pagaram END), 1) AS nov2021,
       ROUND(MAX(CASE WHEN t.anomes = 202211 THEN t.pct_pagaram END), 1) AS nov2022,
       ROUND(MAX(CASE WHEN t.anomes = 202311 THEN t.pct_pagaram END), 1) AS nov2023,
       ROUND(MAX(CASE WHEN t.anomes = 202411 THEN t.pct_pagaram END), 1) AS nov2024,
       ROUND(MAX(CASE WHEN t.anomes = 202511 THEN t.pct_pagaram END), 1) AS nov2025
FROM municipios m
JOIN ultimo u ON u.municipio_ibge = m.municipio_ibge
LEFT JOIN grandes g ON g.municipio_ibge = m.municipio_ibge
LEFT JOIN taxa t ON t.municipio_ibge = m.municipio_ibge
GROUP BY m.municipio_ibge
ORDER BY m.nome;
