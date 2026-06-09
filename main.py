import logging
import sys

from src.db.supabase_client import (
    get_client,
    bulk_insert_nodes,
    fetch_nodes_pending_embedding,
    bulk_update_embeddings,
)
from src.extractors.fred import fetch_all as fred_fetch_all
from src.extractors.yfinance_extractor import fetch_all as yf_fetch_all
from src.embeddings.openai_embedder import embed_nodes

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# Categorias que maneja este worker (para filtrar embeddings pendientes)
WORKER_CATEGORIES = [
    "Macroeconomia",   # FRED: GDP, CPI, FEDFUNDS
    "Mercados",        # yfinance: S&P 500, NASDAQ
    "Mercados Chile",  # yfinance: IPSA, ECH
    "Mercados LATAM",  # yfinance: ILF
    "Commodities",     # yfinance: Cobre, WTI, Oro, Litio
    "Forex Chile",     # yfinance: USD/CLP
    "Riesgo",          # yfinance: VIX
    "Tasas USA",       # yfinance: Treasury 10Y
]


def run() -> None:
    print("=== ValidateAI Financial Worker ===\n")

    client = get_client()

    # ── Paso 1: Ingesta FRED (Macroeconomia) ─────────────────────────────
    print("[1/3] Extrayendo series FRED (GDP / CPI / FEDFUNDS)...")
    fred_nodes = fred_fetch_all()
    inserted_fred = bulk_insert_nodes(client, fred_nodes)
    print(f"      OK {inserted_fred}/{len(fred_nodes)} nodos FRED upserted\n")

    # ── Paso 2: Ingesta yfinance (Mercados / Commodities / Forex) ────────
    print("[2/3] Extrayendo tickers via yfinance...")
    print("      S&P 500 | NASDAQ | IPSA | Cobre | WTI | Oro | Litio")
    print("      USD/CLP | VIX | Treasury 10Y | ECH | ILF\n")
    yf_nodes = yf_fetch_all()
    inserted_yf = bulk_insert_nodes(client, yf_nodes)
    print(f"\n      OK {inserted_yf}/{len(yf_nodes)} nodos yfinance upserted\n")

    total_nodes = len(fred_nodes) + len(yf_nodes)
    total_inserted = inserted_fred + inserted_yf
    print(f"      Total pipeline: {total_inserted}/{total_nodes} nodos en knowledge_nodes\n")

    # ── Paso 3: Embeddings — todos los nodos pendientes del worker ───────
    print("[3/3] Generando embeddings (text-embedding-3-small, 1536 dims)...")
    pending = fetch_nodes_pending_embedding(client, categories=WORKER_CATEGORIES)

    if not pending:
        print("      -- todos los nodos ya tienen embedding\n")
    else:
        print(f"      {len(pending)} nodo(s) sin embedding encontrados...")
        vectors = embed_nodes(pending)
        updates = [
            {"id": node["id"], "embedding": vector}
            for node, vector in zip(pending, vectors)
        ]
        updated = bulk_update_embeddings(client, updates)
        print(f"      OK {updated}/{len(pending)} embeddings actualizados\n")

    print("Pipeline completado.")
    print(f"  - FRED:     {len(fred_nodes)} series macro (GraphRAG Macroeconomia)")
    print(f"  - yfinance: {len(yf_nodes)} tickers (indices, commodities, forex)")
    print(f"  - Total:    {total_nodes} nodos con embedding vectorial en Supabase")

    # ── Phase 3 (pendiente): OpenBB ──────────────────────────────────────
    # from src.extractors.openbb_extractor import fetch_all as openbb_fetch_all
    # openbb_nodes = openbb_fetch_all()
    # bulk_insert_nodes(client, openbb_nodes)
    # Agrega: M2, Desempleo, Curva 10Y-2Y, High Yield Spread, INDPRO


if __name__ == "__main__":
    try:
        run()
    except EnvironmentError as exc:
        print(f"\n[CONFIG ERROR] {exc}", file=sys.stderr)
        print("Revisa las variables de entorno en .env", file=sys.stderr)
        sys.exit(1)
    except Exception:
        logging.exception("Error no manejado en el pipeline")
        sys.exit(1)
