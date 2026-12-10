-- 07. Quantas empresas recebem Pix? Campinas, resto da RMC e Brasil, mês a mês.
-- QT_PES_RecebedorPJ conta as empresas (CNPJ) que receberam ao menos um Pix no
-- mês. Contar empresas, e não transações, evita o efeito das grandes empresas
-- de pagamento que recebem milhões de Pix na cidade da sede.
-- Por 1.000 moradores para comparar lugares de tamanhos diferentes.
-- LAG(..., 12) compara com o mesmo mês do ano anterior.
WITH recorte AS (
    SELECT p.anomes,
           CASE WHEN m.municipio_ibge = 3509502 THEN 'Campinas'
                WHEN m.rmc = 1 THEN 'Resto da RMC'
           END AS recorte,
           p.qt_pes_recebedor_pj, m.populacao
    FROM pix p JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
    WHERE m.rmc = 1
    UNION ALL
    SELECT p.anomes, 'Brasil', p.qt_pes_recebedor_pj, m.populacao
    FROM pix p JOIN municipios m ON m.municipio_ibge = p.municipio_ibge
),
mensal AS (
    SELECT recorte, anomes,
           SUM(qt_pes_recebedor_pj) AS empresas,
           SUM(populacao) AS populacao
    FROM recorte
    GROUP BY recorte, anomes
)
SELECT recorte, anomes, empresas,
       ROUND(1000.0 * empresas / populacao, 1) AS empresas_por_mil_hab,
       ROUND(100.0 * (1.0 * empresas / LAG(empresas, 12)
             OVER (PARTITION BY recorte ORDER BY anomes) - 1), 1) AS crescimento_12m_pct
FROM mensal
ORDER BY recorte, anomes;
