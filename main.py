import logging
import sys

from src.db.supabase_client import (
    get_client,
    bulk_insert_nodes,
    fetch_nodes_pending_embedding,
    bulk_update_embeddings,
)
from src.extractors.fred import fetch_all as fred_fetch_all
from src.embeddings.openai_embedder import embed_nodes

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def run() -> None:
    print("=== ValidateAI Financial Worker ===\n")

    client = get_client()

    # ── Paso 1: Ingesta FRED ───────────────────────────────────────────────
    print("[1/2] Extrayendo series FRED...")
    nodes = fred_fetch_all()
    inserted = bulk_insert_nodes(client, nodes)
    print(f"      OK {inserted}/{len(nodes)} nodos upserted en knowledge_nodes\n")

    # ── Paso 2: Embeddings (OpenAI text-embedding-3-small, 1536 dims) ──────
    print("[2/2] Generando embeddings (text-embedding-3-small)...")
    pending = fetch_nodes_pending_embedding(client, "Macroeconomia")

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

    # ── Fase futura: yfinance ──────────────────────────────────────────────
    # from src.extractors.yfinance_extractor import fetch_all as yf_fetch_all
    # nodes_yf = yf_fetch_all()
    # bulk_insert_nodes(client, nodes_yf)

    print("Pipeline completado.")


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
