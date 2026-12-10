-- 04. Pessoa física x empresa no Brasil: quem recebe os Pix?
-- Por ano: parte das transações e do valor que foi para empresas (PJ) e o valor
-- médio de cada Pix recebido por empresa e por pessoa física.
-- No total do país a sede das empresas não importa, então a conta é segura.
-- 2020 tem só nov e dez; 2026 vai de jan a nov (coluna meses).
WITH anual AS (
    SELECT anomes / 100 AS ano,
           COUNT(DISTINCT anomes) AS meses,
           SUM(qt_recebedor_pj) AS qt_pj, SUM(qt_recebedor_pf) AS qt_pf,
           SUM(vl_recebedor_pj) AS vl_pj, SUM(vl_recebedor_pf) AS vl_pf
    FROM pix
    GROUP BY anomes / 100
)
SELECT ano, meses,
       ROUND(100.0 * qt_pj / (qt_pj + qt_pf), 1) AS pct_transacoes_para_empresas,
       ROUND(100.0 * vl_pj / (vl_pj + vl_pf), 1) AS pct_valor_para_empresas,
       ROUND(vl_pj / qt_pj, 2) AS valor_medio_pix_empresa,
       ROUND(vl_pf / qt_pf, 2) AS valor_medio_pix_pessoa,
       qt_pj AS transacoes_para_empresas,
       qt_pf AS transacoes_para_pessoas
FROM anual
WHERE ano > 2020
ORDER BY ano;
