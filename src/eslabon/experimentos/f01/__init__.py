"""F01: sorpresa del ingreso mensual de TSMC contra su guía trimestral (pre-registro
docs/hipotesis/pre-registros/F01-tsmc-sorpresa-mensual.md, D-025).

Este paquete SOLO construye el conjunto de eventos (fechas, guía, sorpresa). No lee ni calcula precios.

Módulos:
- `descarga`: descarga con caché local, robots.txt, User-Agent identificado y pausa; se detiene ante bloqueos.
- `parseo`: extrae cifras y fechas de los comunicados mensuales y de la guía trimestral de TSMC.
- `t0`: primera sesión NYSE cuya apertura (9:30 ET) es posterior a la publicación.
- `eventos`: trimestre, acumulado, guía en NT$, sorpresa S y banderas de exclusión.
- `verificacion`: compara la serie histórica reconstruida contra los comunicados.
- `construir`: arma los CSV de data/f01/ (línea de comandos).
"""
