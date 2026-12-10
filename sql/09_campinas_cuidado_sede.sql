-- 09. Por que não comparar cidades pelas transações recebidas por empresas?
-- Em Campinas, mês a mês: transações recebidas por empresas (sobem e caem com
-- empresas de pagamento que têm sede na cidade) ao lado do número de empresas
-- que receberam Pix (sobe de forma regular). A segunda medida é a usada no painel.
SELECT anomes,
       qt_recebedor_pj AS transacoes_recebidas_por_empresas,
       qt_pes_recebedor_pj AS empresas_que_receberam,
       ROUND(1.0 * qt_recebedor_pj / qt_pes_recebedor_pj, 1) AS transacoes_por_empresa
FROM pix
WHERE municipio_ibge = 3509502
ORDER BY anomes;
