"""
openbb_extractor.py — BralidusPY Phase 3
Agrega datos macroeconomicos que FRED y yfinance no cubren:
M2, desempleo, produccion industrial, curva de rendimiento, BLS, World Bank.

Requiere: pip install openbb>=4.3.3
Requiere: openbb.user.credentials para proveedores como FRED (ya tenemos la key),
          Intrinio, Tiingo, o el hub gratuito de OpenBB.

Para activar:
  1. pip install openbb>=4.3.3
  2. from openbb import obb
  3. obb.user.credentials.fred_api_key = os.getenv("FRED_API_KEY")
  4. Descomentar el codigo de abajo

SERIES PREVISTAS (Phase 3):
  - UNRATE      FRED   Desempleo USA (%)
  - M2SL        FRED   M2 Money Supply (miles M USD)
  - INDPRO       FRED   Produccion Industrial USA
  - T10Y2Y      FRED   Spread 10Y-2Y (indicador recesion)
  - BAMLH0A0HYM2 FRED  High Yield Spread (apetito riesgo credito)
  - DEXCHUS      FRED   USD/CNY (yuan, comercio global)
  - WTISPLC      FRED   WTI spot price series oficial
  - World Bank: Chile PIB per capita, tasa desempleo, FDI
"""

# ── Stub Phase 3 ─────────────────────────────────────────────────────────────

OPENBB_SERIES_CONFIG: dict[str, dict] = {
    "UNRATE": {
        "title":    "Desempleo USA (Unemployment Rate)",
        "category": "Macroeconomia",
        "unit":     "%",
        "fuente":   "OpenBB / FRED — BLS",
        "tags":     ["macroeconomia", "desempleo", "usa", "empleo"],
        "semantic": (
            "La tasa de desempleo de EE.UU. es un indicador adelantado del ciclo "
            "economico americano. Un desempleo bajo refleja economia solida y "
            "mayor tolerancia de la Fed a mantener tasas altas."
        ),
    },
    "M2SL": {
        "title":    "M2 Money Supply USA",
        "category": "Macroeconomia",
        "unit":     "miles M USD",
        "fuente":   "OpenBB / FRED — Federal Reserve",
        "tags":     ["macroeconomia", "liquidez", "m2", "fed", "vc_appetite"],
        "semantic": (
            "El M2 mide la liquidez total del sistema financiero USA. Cuando "
            "crece rapidamente (QE), hay mas capital disponible para activos de "
            "riesgo incluyendo VC. Cuando cae (QT), el capital se retrae y las "
            "rondas de financiamiento se vuelven mas selectivas."
        ),
    },
    "T10Y2Y": {
        "title":    "Spread Curva 10Y-2Y USA (Indicador Recesion)",
        "category": "Tasas USA",
        "unit":     "%",
        "fuente":   "OpenBB / FRED — US Treasury",
        "tags":     ["tasas", "curva_rendimiento", "recesion", "usa", "indicador_adelantado"],
        "semantic": (
            "El spread entre la tasa del Tesoro a 10 y 2 anos es el indicador "
            "de recesion mas usado por economistas. Cuando es negativo (curva "
            "invertida) ha precedido todas las recesiones USA de los ultimos 50 anos. "
            "Una curva invertida senala riesgo alto de contraccion economica en 12-18 meses."
        ),
    },
    "BAMLH0A0HYM2": {
        "title":    "High Yield Credit Spread (Apetito Riesgo Credito)",
        "category": "Riesgo",
        "unit":     "%",
        "fuente":   "OpenBB / FRED — ICE BofA",
        "tags":     ["riesgo", "credito", "high_yield", "bonos", "apetito_riesgo"],
        "semantic": (
            "El spread de high yield mide el sobrecosto que pagan los bonos "
            "de alto rendimiento sobre los Treasuries. Cuando sube, refleja "
            "mayor aversion al riesgo crediticio: startups y empresas con "
            "balance debil tienen acceso mas caro o nulo al financiamiento."
        ),
    },
    "INDPRO": {
        "title":    "Produccion Industrial USA",
        "category": "Macroeconomia",
        "unit":     "indice (2017=100)",
        "fuente":   "OpenBB / FRED — Federal Reserve",
        "tags":     ["macroeconomia", "industria", "produccion", "ciclo_economico"],
        "semantic": (
            "El indice de produccion industrial USA mide la actividad fabril, "
            "minera y de utilities. Es un indicador coincidente del ciclo economico. "
            "Relevante para startups B2B industriales o con clientes manufactureros."
        ),
    },
}


def fetch_all() -> list[dict]:
    """Phase 3: activar cuando openbb>=4.3.3 este instalado y credenciales configuradas."""
    raise NotImplementedError(
        "openbb_extractor es Phase 3.\n"
        "Para activar:\n"
        "  1. pip install openbb>=4.3.3\n"
        "  2. Agregar FRED_API_KEY al .env (ya existe)\n"
        "  3. Descomentar el codigo en este archivo"
    )
