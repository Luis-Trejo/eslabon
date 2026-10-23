"""Piezas comunes de los conectores de la etapa 1 (Alpaca, Tiingo): HTTP con límites y reintentos,
credenciales (SSM o variables de entorno), observaciones en bronze, estado de trabajos y universo.

Solo biblioteca estándar (boto3 perezoso): los conectores corren en Lambda sin capas.
"""
