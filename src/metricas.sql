-- Resultados SIMULADOS. Una fila por versión (A, B) y una por el total.
WITH grupos AS (
  SELECT version AS grupo, * FROM diario
  UNION ALL
  SELECT 'T' AS grupo, * FROM diario
)
SELECT grupo,
       SUM(impresiones) AS impresiones,
       SUM(vistas_3s)   AS vistas_3s,
       SUM(clics)       AS clics,
       SUM(pedidos)     AS pedidos,
       SUM(gasto_soles) AS gasto,
       SUM(ventas_soles) AS ventas,
       1.0 * SUM(vistas_3s) / SUM(impresiones)       AS tasa_gancho,
       1.0 * SUM(clics) / SUM(impresiones)           AS ctr,
       1.0 * SUM(pedidos) / NULLIF(SUM(clics), 0)    AS tasa_pedido,
       SUM(gasto_soles) / NULLIF(SUM(pedidos), 0)    AS costo_por_pedido,
       SUM(ventas_soles) / SUM(gasto_soles)          AS roas
FROM grupos GROUP BY grupo ORDER BY grupo;
