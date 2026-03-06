"""Serviço de notícias econômicas por país com cache local e custo zero.

Estratégia:
- Fontes RSS públicas (Google News RSS por país)
- Sem IA em tempo real
- Impacto macro por heurística de palavras-chave
- Cache em arquivo JSON com TTL para reduzir latência e falhas
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List
import xml.etree.ElementTree as ET

import requests


class NewsService:
    CACHE_FILE = Path(__file__).parent / "data" / "news_cache.json"
    CACHE_TTL_HOURS = 6

    NEWS_SOURCES = {
        "brasil": [
            {
                "name": "Google News BR - Economia",
                "url": "https://news.google.com/rss/search?q=Brasil+economia+juros+infla%C3%A7%C3%A3o&hl=pt-BR&gl=BR&ceid=BR:pt-419",
            }
        ],
        "eua": [
            {
                "name": "Google News US - Economy",
                "url": "https://news.google.com/rss/search?q=US+economy+Fed+inflation+rates&hl=en-US&gl=US&ceid=US:en",
            }
        ],
        "japao": [
            {
                "name": "Google News JP - Economy",
                "url": "https://news.google.com/rss/search?q=Japan+economy+BOJ+inflation+yen&hl=en-US&gl=US&ceid=US:en",
            }
        ],
        "turquia": [
            {
                "name": "Google News TR - Economy",
                "url": "https://news.google.com/rss/search?q=Turkey+economy+CBRT+inflation+lira&hl=en-US&gl=US&ceid=US:en",
            }
        ],
        "mexico": [
            {
                "name": "Google News MX - Economy",
                "url": "https://news.google.com/rss/search?q=Mexico+economy+Banxico+inflation+peso&hl=es-419&gl=MX&ceid=MX:es-419",
            }
        ],
    }

    IMPACT_RULES = [
        (
            ["inflation", "inflação", "cpi", "prices", "preços"],
            "Pode elevar cautela com inflação e manter viés de juros mais altos por mais tempo.",
        ),
        (
            ["rate", "rates", "juros", "fed", "boj", "banxico", "cbrt", "central bank"],
            "Afeta expectativas de política monetária e costuma gerar volatilidade em câmbio e renda fixa.",
        ),
        (
            ["gdp", "growth", "crescimento", "recession", "recessão"],
            "Muda a leitura de ciclo econômico e pode alterar projeções de risco e atividade.",
        ),
        (
            ["currency", "dólar", "dollar", "yen", "lira", "peso", "real", "câmbio"],
            "Impacta câmbio e custo de importação, com reflexos em inflação e fluxo externo.",
        ),
        (
            ["oil", "commodities", "energia", "energy"],
            "Pode pressionar preços e balança comercial, influenciando inflação e crescimento.",
        ),
        (
            ["fiscal", "debt", "dívida", "budget", "deficit", "déficit"],
            "Afeta percepção de risco país e prêmio exigido pelos investidores.",
        ),
    ]

    def get_country_news(self, country_slug: str, limit: int = 5) -> Dict[str, object]:
        country_slug = country_slug.lower()
        if country_slug not in self.NEWS_SOURCES:
            return {
                "items": [],
                "source": "sem_fonte",
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }

        cache = self._load_cache()
        country_cache = cache.get("countries", {}).get(country_slug)

        if country_cache and self._is_cache_fresh(country_cache.get("updated_at")):
            items = country_cache.get("items", [])[:limit]
            return {
                "items": items,
                "source": "cache_local",
                "updated_at": country_cache.get("updated_at"),
            }

        items = self._collect_country_news(country_slug, max_items=max(limit * 2, 8))
        updated_at = datetime.now(timezone.utc).isoformat()

        cache.setdefault("countries", {})[country_slug] = {
            "updated_at": updated_at,
            "items": items,
        }
        self._save_cache(cache)

        return {
            "items": items[:limit],
            "source": "rss_publico",
            "updated_at": updated_at,
        }

    def _collect_country_news(self, country_slug: str, max_items: int) -> List[Dict[str, str]]:
        seen_titles = set()
        collected: List[Dict[str, str]] = []

        for source in self.NEWS_SOURCES.get(country_slug, []):
            fetched = self._fetch_rss(source["url"], source["name"], max_items=max_items)
            for item in fetched:
                title_key = item["title"].strip().lower()
                if not title_key or title_key in seen_titles:
                    continue
                seen_titles.add(title_key)
                item["impacto"] = self._infer_impact(item["title"]) 
                collected.append(item)
                if len(collected) >= max_items:
                    break
            if len(collected) >= max_items:
                break

        return collected

    def _fetch_rss(self, url: str, source_name: str, max_items: int = 10) -> List[Dict[str, str]]:
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            root = ET.fromstring(response.content)

            items: List[Dict[str, str]] = []
            for item in root.findall("./channel/item")[:max_items]:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                pub_date = (item.findtext("pubDate") or "").strip()

                if not title or not link:
                    continue

                items.append(
                    {
                        "title": title,
                        "url": link,
                        "source": source_name,
                        "published_at": pub_date,
                    }
                )
            return items
        except Exception:
            return []

    def _infer_impact(self, title: str) -> str:
        title_l = title.lower()
        for keywords, explanation in self.IMPACT_RULES:
            if any(k in title_l for k in keywords):
                return explanation
        return "Pode alterar sentimento de mercado no curto prazo; acompanhar confirmação nos dados macro."

    def _is_cache_fresh(self, updated_at: str | None) -> bool:
        if not updated_at:
            return False
        try:
            dt = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
            return datetime.now(timezone.utc) - dt < timedelta(hours=self.CACHE_TTL_HOURS)
        except Exception:
            return False

    def _load_cache(self) -> Dict[str, object]:
        if not self.CACHE_FILE.exists():
            return {"countries": {}}
        try:
            with self.CACHE_FILE.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"countries": {}}

    def _save_cache(self, cache: Dict[str, object]) -> None:
        self.CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with self.CACHE_FILE.open("w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
