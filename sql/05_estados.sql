-- 05. Estados no último mês completo: parte dos moradores que pagou com Pix
-- e Pix pagos por pessoa física por habitante.
-- RANK só entre os estados com até 100%: acima disso a população do Censo 2022
-- já não descreve quem usa conta com endereço no estado (ver README).
WITH uf AS (
    SELECT m.uf,
           SUM(p.qt_pes_pagador_pf) AS pagadores,
           SUM(p.qt_pagador_pf) AS pix_pf,
           SUM(m.populacao) AS populacao
    FROM pix p
    JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
    WHERE p.anomes = (SELECT MAX(anomes) FROM pix)
    GROUP BY m.uf
)
SELECT CASE WHEN pagadores <= populacao
            THEN RANK() OVER (ORDER BY pagadores > populacao, 1.0 * pagadores / populacao DESC)
       END AS posicao,
       uf, populacao,
       ROUND(100.0 * pagadores / populacao, 1) AS pct_pagaram,
       ROUND(1.0 * pix_pf / populacao, 1) AS pix_por_habitante
FROM uf
ORDER BY pagadores > populacao, pct_pagaram DESC;
