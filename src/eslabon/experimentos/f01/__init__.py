"""F01: sorpresa del ingreso mensual de TSMC contra su guía trimestral (pre-registro
docs/hipotesis/pre-registros/F01-tsmc-sorpresa-mensual.md, D-025).

Este paquete SOLO construye el conjunto de eventos (fechas, guía, sorpresa). No lee ni calcula precios.

Fuente vigente: 6-K de TSMC en SEC EDGAR (enmienda 1, D-026); tsmc.com bloqueó la IP de Kike y no se toca.

Módulos:
- `edgar`: cliente EDGAR (UA de config/sec.json, <= 2 pet./s, reintentos, caché) y hora de aceptación del encabezado.
- `catalogo`: clasifica cada 6-K (comunicado mensual / guía trimestral / otro) bajando lo mínimo.
- `descarga`: descargador genérico con robots.txt (usado en el intento a pr.tsmc.com) y la excepción `Bloqueado`.
- `parseo`: extrae cifras y fechas de los comunicados mensuales y de la guía trimestral de TSMC.
- `t0`: primera sesión NYSE cuya apertura (9:30 ET) es posterior a la publicación.
- `eventos`: trimestre, acumulado, guía en NT$, sorpresa S y banderas de exclusión.
- `verificacion`: compara la serie histórica reconstruida contra los comunicados.
- `construir`: arma los CSV de data/f01/ (línea de comandos).
"""
