"""Silver mínimo: de bronze (crudo de Alpaca/Tiingo) a Parquet tipado, deduplicado y validado contra el
calendario de sesiones XNYS. `parseo` es solo biblioteca estándar (lo reutiliza `eslabon.datos.fuentes`);
`transformar` usa pyarrow (capa administrada AWS SDK for pandas en Lambda)."""
