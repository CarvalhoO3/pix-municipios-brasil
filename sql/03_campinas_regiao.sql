-- 03. Como Campinas e a Região Metropolitana de Campinas (RMC) se comparam?
-- Último mês completo, por cidade da RMC:
--   pct_pagaram: pessoas físicas que pagaram com Pix no mês / moradores (Censo 2022)
--   pix_por_habitante: Pix pagos por pessoas físicas no mês / moradores
--   crescimento_12m_pct: Pix pagos por pessoas físicas contra o mesmo mês do ano
--   anterior (LAG de 12 meses dentro de cada cidade)
-- Só pagamentos de pessoa física: eles ficam na cidade de quem paga. Os Pix
-- recebidos por empresas ficam na cidade da sede e distorcem a conta.
WITH serie AS (
    SELECT p.anomes, m.municipio_ibge, m.nome, m.populacao,
           p.qt_pes_pagador_pf, p.qt_pagador_pf,
           LAG(p.qt_pagador_pf, 12)
               OVER (PARTITION BY m.municipio_ibge ORDER BY p.anomes) AS pix_12m_antes
    FROM pix p
    JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
    WHERE m.rmc = 1
)
SELECT ROW_NUMBER() OVER (ORDER BY 1.0 * qt_pes_pagador_pf / populacao DESC) AS posicao,
       nome, populacao,
       ROUND(100.0 * qt_pes_pagador_pf / populacao, 1) AS pct_pagaram,
       ROUND(1.0 * qt_pagador_pf / populacao, 1) AS pix_por_habitante,
       ROUND(100.0 * (1.0 * qt_pagador_pf / pix_12m_antes - 1), 1) AS crescimento_12m_pct,
       municipio_ibge
FROM serie
WHERE anomes = (SELECT MAX(anomes) FROM pix)
ORDER BY posicao;
