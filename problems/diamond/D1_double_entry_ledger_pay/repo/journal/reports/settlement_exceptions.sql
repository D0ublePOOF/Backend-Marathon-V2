SELECT ref, SUM(delta) AS residual FROM legs GROUP BY ref HAVING SUM(delta) <> 0 ORDER BY ref
