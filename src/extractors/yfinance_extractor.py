"""
yfinance_extractor.py — BralidusPY Phase 2
Extrae precios historicos mensuales de indices, commodities y forex via Yahoo Finance.
Genera nodos GraphRAG con la misma estructura que el extractor FRED.
"""
from __future__ import annotations
import logging
from tenacity import retry, stop_after_attempt, wait_exponential
import yfinance as yf

log = logging.getLogger(__name__)

# ── Config de tickers ─────────────────────────────────────────────────────────

TICKER_CONFIG: dict[str, dict] = {
    # ── Indices de mercado ────────────────────────────────────────────────
    "^GSPC": {
        "title":      "S&P 500 (Indice Mercado USA)",
        "category":   "Mercados",
        "unit":       "puntos",
        "shortLabel": "S&P 500",
        "fuente":     "Yahoo Finance / S&P Dow Jones Indices",
        "tags":       ["indices", "usa", "renta_variable", "mercados"],
        "semantic": (
            "El S&P 500 es el principal indicador del mercado bursatil estadounidense, "
            "compuesto por las 500 mayores empresas cotizadas. Es el benchmark global "
            "de sentimiento inversor y proxy del apetito por riesgo: cuando sube, el "
            "capital fluye hacia activos de riesgo incluidas startups y VC."
        ),
    },
    "^IXIC": {
        "title":      "NASDAQ Composite (Tecnologia USA)",
        "category":   "Mercados",
        "unit":       "puntos",
        "shortLabel": "NASDAQ",
        "fuente":     "Yahoo Finance / NASDAQ",
        "tags":       ["indices", "usa", "tecnologia", "startups", "vc"],
        "semantic": (
            "El NASDAQ Composite concentra empresas tecnologicas y de alto crecimiento. "
            "Es el benchmark de referencia para startups y fondos VC: cuando cae, "
            "las valoraciones de empresas early-stage se comprimen y el capital de "
            "riesgo se retrae. Impacto directo en rondas de financiamiento LATAM."
        ),
    },
    "^IPSA": {
        "title":      "IPSA (Indice Bursatil Chile)",
        "category":   "Mercados Chile",
        "unit":       "puntos",
        "shortLabel": "IPSA",
        "fuente":     "Yahoo Finance / Bolsa de Santiago",
        "tags":       ["indices", "chile", "renta_variable", "mercado_local"],
        "semantic": (
            "El IPSA mide el desempeno de las 30 empresas mas transadas en la "
            "Bolsa de Santiago. Refleja la confianza inversora local y el ciclo "
            "economico chileno. Cuando cae, aumenta la aversion al riesgo local "
            "y se dificultan rondas de inversion nacionales."
        ),
    },
    # ── Commodities ──────────────────────────────────────────────────────
    "HG=F": {
        "title":      "Cobre Futuros (Commodity Chile)",
        "category":   "Commodities",
        "unit":       "USD/lb",
        "shortLabel": "Cobre",
        "fuente":     "Yahoo Finance / COMEX",
        "tags":       ["commodities", "cobre", "chile", "minerales", "exportaciones"],
        "semantic": (
            "El cobre es el principal commodity de exportacion chileno (~50% de "
            "exportaciones). Su precio determina el ciclo economico de Chile: "
            "ingresos fiscales via royalty minero, nivel del USD/CLP y el nivel "
            "de inversion publica y privada en el pais."
        ),
    },
    "CL=F": {
        "title":      "WTI Petroleo Crudo (Futuros)",
        "category":   "Commodities",
        "unit":       "USD/barril",
        "shortLabel": "WTI",
        "fuente":     "Yahoo Finance / NYMEX",
        "tags":       ["commodities", "petroleo", "energia", "costos_logistica"],
        "semantic": (
            "El precio del petroleo WTI impacta los costos de logistica, transporte "
            "y energia. Para startups con modelo fisico o logistico, los shocks de "
            "precio del petroleo comprimen margenes y encarecen la cadena de "
            "distribucion en Chile y LATAM."
        ),
    },
    "GC=F": {
        "title":      "Oro (Gold Futures)",
        "category":   "Commodities",
        "unit":       "USD/oz",
        "shortLabel": "Oro",
        "fuente":     "Yahoo Finance / COMEX",
        "tags":       ["commodities", "oro", "safe_haven", "riesgo"],
        "semantic": (
            "El oro es el activo refugio por excelencia. Su precio sube en "
            "periodos de incertidumbre geopolitica, recesion o alta inflacion. "
            "Funciona como indicador inverso del apetito por riesgo: cuando sube "
            "con fuerza, los inversores huyen de activos especulativos como startups."
        ),
    },
    "ALB": {
        "title":      "Albemarle Corp (Proxy Litio Chile)",
        "category":   "Commodities",
        "unit":       "USD",
        "shortLabel": "Litio (ALB)",
        "fuente":     "Yahoo Finance / NYSE",
        "tags":       ["commodities", "litio", "chile", "mineria", "energia_limpia"],
        "semantic": (
            "Albemarle es el mayor productor de litio del mundo y opera el Salar "
            "de Atacama en Chile. Su accion es el proxy de mercado mas liquido del "
            "precio del litio. Relevante para startups en cleantech, movilidad "
            "electrica y la economia de la transicion energetica en Chile."
        ),
    },
    # ── Forex Chile ──────────────────────────────────────────────────────
    "USDCLP=X": {
        "title":      "USD/CLP (Tipo de Cambio Chile)",
        "category":   "Forex Chile",
        "unit":       "CLP/USD",
        "shortLabel": "USD/CLP",
        "fuente":     "Yahoo Finance / Mercado Forex",
        "tags":       ["forex", "chile", "tipo_de_cambio", "dolar", "importaciones"],
        "semantic": (
            "El tipo de cambio USD/CLP es critico para startups chilenas: determina "
            "el costo de herramientas SaaS internacionales, cloud (AWS, GCP, Azure), "
            "hardware importado y cualquier gasto en dolares. Una devaluacion del peso "
            "encarece directamente el opex/capex de empresas con gastos en USD."
        ),
    },
    # ── Riesgo y tasas ────────────────────────────────────────────────────
    "^VIX": {
        "title":      "VIX (Indice de Volatilidad de Mercados)",
        "category":   "Riesgo",
        "unit":       "indice",
        "shortLabel": "VIX",
        "fuente":     "Yahoo Finance / CBOE",
        "tags":       ["riesgo", "volatilidad", "mercados", "apetito_riesgo"],
        "semantic": (
            "El VIX mide la volatilidad implicita del S&P 500 a 30 dias. Conocido "
            "como el indice del miedo: valores sobre 30 indican estres severo y "
            "correlacionan con cierre de rondas VC y caida de valoraciones. "
            "Por debajo de 15 indica mercados tranquilos favorables a financiamiento."
        ),
    },
    "^TNX": {
        "title":      "Tasa del Tesoro USA 10 Anos",
        "category":   "Tasas USA",
        "unit":       "%",
        "shortLabel": "Treasury 10Y",
        "fuente":     "Yahoo Finance / US Treasury",
        "tags":       ["tasas", "usa", "bonos", "costo_capital", "vc"],
        "semantic": (
            "La tasa del Tesoro USA a 10 anos es la tasa libre de riesgo global. "
            "Cuando sube, aumenta la tasa de descuento de flujos futuros y las "
            "valoraciones de startups caen por DCF. Es el principal driver macro "
            "del mercado VC: altas tasas = menores multiplos = valuaciones bajas."
        ),
    },
    # ── ETF Chile ─────────────────────────────────────────────────────────
    "ECH": {
        "title":      "iShares MSCI Chile ETF",
        "category":   "Mercados Chile",
        "unit":       "USD",
        "shortLabel": "ECH Chile ETF",
        "fuente":     "Yahoo Finance / BlackRock iShares",
        "tags":       ["etf", "chile", "inversores_extranjeros", "renta_variable"],
        "semantic": (
            "El ETF ECH (iShares MSCI Chile) representa la exposicion de inversores "
            "institucionales internacionales al mercado chileno. Cuando cae, senala "
            "salida de capital extranjero de Chile, lo que presiona el USD/CLP al "
            "alza y reduce el apetito por inversiones en empresas locales."
        ),
    },
    "ILF": {
        "title":      "iShares Latin America 40 ETF",
        "category":   "Mercados LATAM",
        "unit":       "USD",
        "shortLabel": "LATAM 40 ETF",
        "fuente":     "Yahoo Finance / BlackRock iShares",
        "tags":       ["etf", "latam", "chile", "brasil", "mercados_emergentes"],
        "semantic": (
            "El ETF ILF agrupa las 40 mayores empresas de America Latina. Es el "
            "indicador de sentimiento inversor regional. Relevante para startups "
            "que buscan expansion LATAM: un ILF en baja senala menor apetito "
            "por riesgo emergente y posibles dificultades para captar capital regional."
        ),
    },
}


# ── Extractor ─────────────────────────────────────────────────────────────────

@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=30))
def _fetch_history(symbol: str) -> list[dict]:
    """Descarga historial mensual de los ultimos 5 anos."""
    ticker = yf.Ticker(symbol)
    hist = ticker.history(period="5y", interval="1mo")
    if hist.empty:
        raise ValueError(f"Historial vacio para {symbol}")

    obs: list[dict] = []
    for ts, row in hist.iterrows():
        close = row.get("Close")
        if close is None:
            continue
        try:
            val = float(close)
        except (TypeError, ValueError):
            continue
        if val != val:  # NaN check without math import
            continue
        obs.append({
            "date":  ts.strftime("%Y-%m-%d"),
            "value": round(val, 6),
        })

    obs.sort(key=lambda x: x["date"], reverse=True)  # mas reciente primero
    return obs


def ticker_to_node(symbol: str) -> dict:
    cfg = TICKER_CONFIG[symbol]
    observations = _fetch_history(symbol)

    latest = observations[0] if observations else None
    latest_date = latest["date"] if latest else None
    latest_val  = latest["value"] if latest else None

    content = (
        f"{cfg['semantic']} "
        f"Ultimo valor registrado: {latest_val} {cfg['unit']} "
        f"en {latest_date[:7] if latest_date else 'N/A'}. "
        f"Serie historica mensual con {len(observations)} observaciones disponible "
        f"para analisis de correlacion y contexto de mercado."
    )

    return {
        "document_title": cfg["title"],
        "header_path":    "Introduccion",
        "content":        content,
        "category":       cfg["category"],
        "tags":           cfg["tags"],
        "metadata": {
            "symbol":        symbol,
            "fuente":        cfg["fuente"],
            "url_fuente":    f"https://finance.yahoo.com/quote/{symbol.replace('=', '%3D')}",
            "unidad":        cfg["unit"],
            "frecuencia":    "mensual",
            "ultima_fecha":  latest_date,
            "ultimo_valor":  latest_val,
            "observaciones": observations,
        },
        "embedding": None,
    }


def fetch_all() -> list[dict]:
    """Extrae todos los tickers configurados. Retorna lista de nodos GraphRAG."""
    nodes: list[dict] = []
    for symbol, cfg in TICKER_CONFIG.items():
        log.info("  yfinance -> %s (%s)", symbol, cfg["shortLabel"])
        try:
            node = ticker_to_node(symbol)
            count = len(node["metadata"]["observaciones"])
            log.info("     -> %d obs, ultimo %.4f %s", count,
                     node["metadata"]["ultimo_valor"] or 0, cfg["unit"])
            nodes.append(node)
        except Exception as exc:
            log.error("     ERROR %s: %s", symbol, exc)
    return nodes
