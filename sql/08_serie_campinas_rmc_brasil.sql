-- 08. Parte dos moradores que pagou com Pix, mês a mês: Campinas, RMC e Brasil.
-- Soma das pessoas físicas que pagaram com Pix no mês / moradores (Censo 2022).
-- No Brasil entram só os municípios com população no Censo (fica de fora a
-- linha sem município informado e o município criado depois de 2022).
WITH base AS (
    SELECT p.anomes, 'Campinas' AS recorte, p.qt_pes_pagador_pf, m.populacao
    FROM pix p JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
    WHERE m.municipio_ibge = 3509502
    UNION ALL
    SELECT p.anomes, 'RMC', p.qt_pes_pagador_pf, m.populacao
    FROM pix p JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
    WHERE m.rmc = 1
    UNION ALL
    SELECT p.anomes, 'Brasil', p.qt_pes_pagador_pf, m.populacao
    FROM pix p JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
)
SELECT anomes,
       ROUND(100.0 * SUM(CASE WHEN recorte = 'Campinas' THEN qt_pes_pagador_pf END)
             / SUM(CASE WHEN recorte = 'Campinas' THEN populacao END), 1) AS campinas,
       ROUND(100.0 * SUM(CASE WHEN recorte = 'RMC' THEN qt_pes_pagador_pf END)
             / SUM(CASE WHEN recorte = 'RMC' THEN populacao END), 1) AS rmc,
       ROUND(100.0 * SUM(CASE WHEN recorte = 'Brasil' THEN qt_pes_pagador_pf END)
             / SUM(CASE WHEN recorte = 'Brasil' THEN populacao END), 1) AS brasil
FROM base
GROUP BY anomes
ORDER BY anomes;
