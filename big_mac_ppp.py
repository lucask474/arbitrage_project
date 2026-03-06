"""
Dataset versionado para referência didática do Índice Big Mac (PPC).

Observação:
- Este dado é usado como referência educacional (não macro oficial de banco central).
- Mantemos fonte e data-base explícitas para transparência.
"""

from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path


@dataclass(frozen=True)
class BigMacReference:
    country_slug: str
    price_usd: float
    reference_date: str
    source: str


DATA_FILE = Path(__file__).parent / "data" / "big_mac_ppp.json"


@lru_cache(maxsize=1)
def _load_big_mac_dataset() -> dict:
    if not DATA_FILE.exists():
        return {
            "metadata": {
                "reference_date": "2026-03-05",
                "source": "The Economist - Big Mac Index (referência didática)",
            },
            "prices_usd": {"brasil": 4.80, "eua": 5.69},
        }

    with DATA_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_big_mac_reference(country_slug: str) -> BigMacReference | None:
    dataset = _load_big_mac_dataset()
    metadata = dataset.get("metadata", {})
    prices = dataset.get("prices_usd", {})

    value = prices.get(country_slug)
    if value is None:
        return None

    return BigMacReference(
        country_slug=country_slug,
        price_usd=float(value),
        reference_date=metadata.get("reference_date", "N/A"),
        source=metadata.get("source", "Fonte não informada"),
    )
