"""
Extractor yfinance — Fase 2.

Pendiente de activar cuando el Worker FRED esté en prod y validado.
Cobertura prevista: S&P 500, IPSA, commodities relevantes (cobre, litio).

Stub intencionalmente vacío para respetar el backoff architecture
y evitar HTTP 429 de Yahoo Finance en el arranque.
"""

# from yfinance import Ticker
# from tenacity import retry, stop_after_attempt, wait_exponential


def fetch_all() -> list[dict]:
    raise NotImplementedError("yfinance extractor — activar en Fase 2")
