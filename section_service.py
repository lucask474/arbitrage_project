import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List

from data_sources import DataSourceAgent, CountryData
from news_service import NewsService


COUNTRY_ALIASES = {
    "brasil": "BRA",
    "eua": "USA",
    "japao": "JPN",
    "turquia": "TUR",
    "mexico": "MEX",
}

USA_TOPIC_GUIDE = {
    "papelnaeconomiamundial": {
        "titulo": "Papel dos EUA na economia mundial",
        "resumo": "Os EUA seguem como principal emissor da moeda de reserva global (USD), referência para custo de capital e precificação de risco em mercados internacionais.",
        "bullets": [
            "Decisões do Federal Reserve impactam juros globais, fluxo para emergentes e valuation de ações/tech.",
            "Treasuries funcionam como ativo livre de risco na prática, influenciando curvas de juros no mundo inteiro.",
            "O dólar domina liquidação comercial e financeira, ampliando o efeito de choques de política monetária dos EUA.",
            "Atividade americana (consumo e emprego) afeta ciclo global de commodities e comércio internacional."
        ],
    },
    "riscopais": {
        "titulo": "Risco país — EUA",
        "resumo": "Risco soberano estruturalmente baixo, mas com monitoramento de dinâmica fiscal, juros longos e incerteza política.",
        "bullets": [
            "Ponto forte: profundidade do mercado de capitais e alta liquidez global.",
            "Ponto de atenção: trajetória de dívida/PIB e custo de rolagem com juros mais altos.",
            "Risco de mercado: reprecificação da ponta longa da curva em cenários de inflação persistente.",
            "Para leitura completa, combinar score sintético com CDS soberano e inclinação da curva Treasury."
        ],
    },
    "cambio": {
        "titulo": "Câmbio dos EUA (USD)",
        "resumo": "O dólar é moeda âncora global. Movimentos do DXY e da curva de juros americana tendem a liderar os principais pares cambiais.",
        "bullets": [
            "Juros reais mais altos nos EUA geralmente fortalecem USD contra moedas de maior risco.",
            "Em episódios de aversão a risco, o dólar tende a funcionar como porto seguro.",
            "Diferença de política monetária entre Fed e outros BCs é variável-chave para direção cambial.",
            "Monitorar payroll, CPI/PCE e comunicação do FOMC para antecipar volatilidade do USD."
        ],
    },
    "cenariomacroeconomico": {
        "titulo": "Cenário macroeconômico interno — EUA",
        "resumo": "O ciclo americano combina mercado de trabalho ainda resiliente e inflação em desaceleração gradual, com política monetária ainda restritiva em termos reais.",
        "bullets": [
            "Fed Funds define o piso de liquidez global; tom do FOMC altera rapidamente expectativas de risco.",
            "Inflação de serviços e núcleo (core) seguem como principais drivers da função de reação do Fed.",
            "Atividade (consumo e crédito) determina o ritmo possível de cortes de juros.",
            "Sinais de desaceleração com inflação controlada favorecem cenário de pouso suave (soft landing)."
        ],
    },
}

GLOSSARIO_BASE = {
    "juros": "Preço do dinheiro. Quando sobe, crédito tende a ficar mais caro.",
    "inflacao": "Alta geral de preços ao longo do tempo.",
    "juro_real": "Juros menos inflação. Mostra o aperto monetário de verdade.",
    "risco_pais": "Percepção de risco para investir/emprestar a um país.",
    "carry_trade": "Estratégia que busca ganhar com diferença de juros entre países.",
    "cambio": "Valor de uma moeda em relação a outra.",
    "politica_monetaria": "Ações do Banco Central para controlar inflação e atividade.",
}

SECTION_GLOSSARY_KEYS = {
    "papelnaeconomiamundial": ["carry_trade", "cambio", "politica_monetaria"],
    "riscopais": ["risco_pais", "juro_real", "inflacao"],
    "cambio": ["cambio", "juros", "carry_trade"],
    "cenariomacroeconomico": ["juros", "inflacao", "juro_real", "politica_monetaria"],
    "noticias": ["inflacao", "juros", "cambio"],
}


class SectionService:
    def __init__(self) -> None:
        self.data_agent = DataSourceAgent()
        self.news_service = NewsService()
        self._macro_cache: Dict[str, CountryData] = {}
        self._macro_cache_at: datetime | None = None
        self._macro_cache_ttl_seconds = 600
        self._snapshot_file = Path(__file__).resolve().parent / "data" / "macro_snapshots.json"
        self._snapshot_retention_days = 120
        self._snapshot_max_entries = 400

    def _get_all_data_cached(self) -> Dict[str, CountryData]:
        now = datetime.utcnow()
        if self._macro_cache and self._macro_cache_at:
            age = (now - self._macro_cache_at).total_seconds()
            if age < self._macro_cache_ttl_seconds:
                return self._macro_cache

        all_data = self.data_agent.collect_all()
        self._record_macro_snapshot(all_data)
        self._macro_cache = all_data
        self._macro_cache_at = now
        return all_data

    def _load_country(self, country_slug: str) -> CountryData:
        country_id = COUNTRY_ALIASES.get(country_slug.lower())
        if not country_id:
            raise ValueError("País inválido")

        all_data = self._get_all_data_cached()
        if country_id not in all_data:
            raise ValueError("Dados do país indisponíveis")
        return all_data[country_id]

    def get_section(self, section: str, country_slug: str) -> Dict[str, Any]:
        data = self._load_country(country_slug)
        builders = {
            "papelnaeconomiamundial": self._build_global_role,
            "riscopais": self._build_country_risk,
            "cambio": self._build_fx,
            "cenariomacroeconomico": self._build_macro,
            "noticias": self._build_news,
        }
        if section not in builders:
            raise ValueError("Seção inválida")
        return builders[section](data, country_slug)

    def _base_payload(self, section: str, country_slug: str, titulo: str, resumo: str, bullets: List[str], data: CountryData) -> Dict[str, Any]:
        updated_at = datetime.utcnow().isoformat() + "Z"
        confidence = round(data.confidence, 2)
        real_rate = round(data.interest_rate - data.inflation_12m, 2)

        return {
            "pais": country_slug,
            "secao": section,
            "titulo": titulo,
            "resumo": resumo,
            "bullets": bullets,
            "metricas": {
                "juros": round(data.interest_rate, 2),
                "inflacao_12m": round(data.inflation_12m, 2),
                "juro_real": real_rate,
            },
            "fontes": [data.source],
            "atualizado_em": updated_at,
            "confianca": confidence,
            "confianca_nivel": self._confidence_level(confidence),
            "dados_referencia_em": data.timestamp,
            "recencia_dados": self._format_age(data.timestamp),
            "semaforo_macro": self._macro_semaphore(real_rate),
            "impacto_no_bolso": self._wallet_impact(data, country_slug),
            "glossario": self._build_glossary(section),
            "historico_curto": self._build_short_history(data.id),
        }

    def _record_macro_snapshot(self, all_data: Dict[str, CountryData]) -> None:
        snapshots = self._load_snapshot_store()

        for country_id, country_data in all_data.items():
            series = snapshots.get(country_id, [])
            point = {
                "timestamp": country_data.timestamp,
                "juros": round(country_data.interest_rate, 2),
                "inflacao_12m": round(country_data.inflation_12m, 2),
                "juro_real": round(country_data.interest_rate - country_data.inflation_12m, 2),
                "confianca": round(country_data.confidence, 2),
            }

            if not series or series[-1].get("timestamp") != point["timestamp"]:
                series.append(point)

            snapshots[country_id] = self._prune_snapshot_series(series)

        self._save_snapshot_store(snapshots)

    def _load_snapshot_store(self) -> Dict[str, List[Dict[str, Any]]]:
        if not self._snapshot_file.exists():
            return {}

        try:
            return json.loads(self._snapshot_file.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _save_snapshot_store(self, snapshots: Dict[str, List[Dict[str, Any]]]) -> None:
        try:
            self._snapshot_file.parent.mkdir(parents=True, exist_ok=True)
            self._snapshot_file.write_text(
                json.dumps(snapshots, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            # Snapshot é apenas enriquecimento didático; não deve quebrar endpoint.
            pass

    def _prune_snapshot_series(self, series: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        cutoff = datetime.utcnow() - timedelta(days=self._snapshot_retention_days)
        filtered: List[Dict[str, Any]] = []

        for item in series:
            ts = item.get("timestamp", "")
            try:
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00")).replace(tzinfo=None)
            except Exception:
                continue
            if dt >= cutoff:
                filtered.append(item)

        if len(filtered) > self._snapshot_max_entries:
            return filtered[-self._snapshot_max_entries :]
        return filtered

    def _build_short_history(self, country_id: str) -> Dict[str, Any]:
        snapshots = self._load_snapshot_store()
        series = snapshots.get(country_id, [])
        if not series:
            return {
                "janela_dias": 90,
                "resumo": "Histórico ainda em formação. Gere novas leituras para comparar tendência.",
                "pontos": [],
            }

        points = series[-6:]
        if len(points) < 2:
            return {
                "janela_dias": 90,
                "resumo": "Ainda sem pontos suficientes para tendência. Mais leituras serão adicionadas automaticamente.",
                "pontos": points,
            }

        first = points[0]
        last = points[-1]
        delta_real = round(float(last.get("juro_real", 0.0)) - float(first.get("juro_real", 0.0)), 2)

        if delta_real > 0.3:
            trend = "melhora"
        elif delta_real < -0.3:
            trend = "piora"
        else:
            trend = "estabilidade"

        resumo = (
            f"Nos últimos {len(points)} registros, o juro real mostrou {trend} "
            f"({delta_real:+.2f} p.p. entre primeiro e último ponto)."
        )

        return {
            "janela_dias": 90,
            "resumo": resumo,
            "pontos": points,
        }

    @staticmethod
    def _confidence_level(confidence: float) -> str:
        if confidence >= 0.9:
            return "alta"
        if confidence >= 0.75:
            return "media"
        return "baixa"

    @staticmethod
    def _format_age(timestamp: str) -> str:
        if not timestamp:
            return "tempo indisponível"

        try:
            ts = datetime.fromisoformat(timestamp.replace("Z", "+00:00")).replace(tzinfo=None)
        except Exception:
            return "tempo indisponível"

        diff = datetime.utcnow() - ts
        minutes = max(0, int(diff.total_seconds() // 60))
        if minutes < 1:
            return "agora"
        if minutes < 60:
            return f"há {minutes} min"

        hours = minutes // 60
        if hours < 24:
            return f"há {hours}h"

        days = hours // 24
        return f"há {days}d"

    @staticmethod
    def _macro_semaphore(real_rate: float) -> Dict[str, str]:
        if real_rate >= 2.5:
            return {
                "status": "favoravel",
                "rotulo": "Favorável",
                "explicacao": "Juro real positivo indica maior capacidade de conter inflação no curto prazo.",
            }
        if real_rate >= 0:
            return {
                "status": "neutro",
                "rotulo": "Neutro",
                "explicacao": "Juro real perto de zero sugere equilíbrio frágil entre crescimento e inflação.",
            }
        return {
            "status": "atencao",
            "rotulo": "Atenção",
            "explicacao": "Juro real negativo tende a elevar pressão inflacionária e volatilidade.",
        }

    @staticmethod
    def _wallet_impact(data: CountryData, country_slug: str) -> List[str]:
        real_rate = round(data.interest_rate - data.inflation_12m, 2)
        impacts = [
            f"No dia a dia: inflação em {data.inflation_12m}% pressiona supermercado, transporte e serviços.",
            f"No crédito: juros em {data.interest_rate}% tendem a encarecer parcelas e financiamento.",
        ]

        if real_rate > 2:
            impacts.append("Na poupança/investimento: renda fixa tende a ganhar poder de compra mais facilmente.")
        else:
            impacts.append("Na poupança/investimento: proteger o poder de compra exige atenção ao juro real.")

        if country_slug == "eua":
            impacts.append("Efeito global: mudanças do Fed afetam câmbio, preços de importados e ativos no mundo.")

        return impacts

    @staticmethod
    def _build_glossary(section: str) -> List[Dict[str, str]]:
        keys = SECTION_GLOSSARY_KEYS.get(section, [])
        return [{"termo": key, "definicao": GLOSSARIO_BASE[key]} for key in keys if key in GLOSSARIO_BASE]

    def _build_global_role(self, data: CountryData, country_slug: str) -> Dict[str, Any]:
        if country_slug == "eua":
            usa = USA_TOPIC_GUIDE["papelnaeconomiamundial"]
            return self._base_payload(
                "papelnaeconomiamundial",
                country_slug,
                usa["titulo"],
                usa["resumo"],
                usa["bullets"],
                data,
            )

        resumo = (
            f"{data.country} influencia cadeias globais por tamanho de mercado,"
            " integração comercial e fluxo de capitais."
        )
        bullets = [
            "Impacta preço de ativos via diferencial de juros.",
            "Participa de fluxos de carry trade e rebalanceamento global.",
            "Mudanças de política monetária afetam moedas e risco regional.",
        ]
        return self._base_payload(
            "papelnaeconomiamundial",
            country_slug,
            "Papel na economia mundial",
            resumo,
            bullets,
            data,
        )

    def _build_country_risk(self, data: CountryData, country_slug: str) -> Dict[str, Any]:
        real_rate = data.interest_rate - data.inflation_12m
        # score simples de risco (0 = baixo risco, 100 = alto risco)
        risk_score = max(15, min(90, int(55 + (8 - real_rate) * 3)))

        if country_slug == "eua":
            usa = USA_TOPIC_GUIDE["riscopais"]
            usa_risk_score = max(20, min(55, risk_score - 22))
            bullets = usa["bullets"] + [f"Score sintético atual: {usa_risk_score}/100."]
            payload = self._base_payload(
                "riscopais",
                country_slug,
                usa["titulo"],
                usa["resumo"],
                bullets,
                data,
            )
            payload["risco_score"] = usa_risk_score
            payload["drivers"] = ["fiscal", "curva_treasury", "inflacao_core", "politica_monetaria"]
            payload["semaforo_macro"] = self._risk_semaphore(usa_risk_score)
            return payload

        resumo = "Score sintético para leitura rápida de prêmio de risco e volatilidade macro."
        bullets = [
            f"Score estimado: {risk_score}/100.",
            "Quanto maior a inflação e menor o juro real, maior o risco percebido.",
            "Use como triagem; confirmar com CDS, rating e fiscal.",
        ]
        payload = self._base_payload(
            "riscopais",
            country_slug,
            "Risco país",
            resumo,
            bullets,
            data,
        )
        payload["risco_score"] = risk_score
        payload["semaforo_macro"] = self._risk_semaphore(risk_score)
        return payload

    @staticmethod
    def _risk_semaphore(risk_score: int) -> Dict[str, str]:
        if risk_score <= 35:
            return {
                "status": "favoravel",
                "rotulo": "Favorável",
                "explicacao": "Risco soberano relativamente baixo para padrões históricos.",
            }
        if risk_score <= 60:
            return {
                "status": "neutro",
                "rotulo": "Neutro",
                "explicacao": "Risco moderado; cenário depende da evolução fiscal e inflacionária.",
            }
        return {
            "status": "atencao",
            "rotulo": "Atenção",
            "explicacao": "Risco elevado e maior sensibilidade a choques de mercado.",
        }

    def _build_fx(self, data: CountryData, country_slug: str) -> Dict[str, Any]:
        fx_pairs = {
            "brasil": "BRL/USD",
            "eua": "DXY (índice do dólar)",
            "japao": "JPY/USD",
            "turquia": "TRY/USD",
            "mexico": "MXN/USD",
        }

        if country_slug == "eua":
            usa = USA_TOPIC_GUIDE["cambio"]
            payload = self._base_payload(
                "cambio",
                country_slug,
                usa["titulo"],
                usa["resumo"],
                usa["bullets"],
                data,
            )
            payload["cambio"] = {
                "par": fx_pairs.get(country_slug, "N/A"),
                "spot": None,
                "variacao_30d": None,
            }
            payload["drivers"] = ["diferencial_juros", "DXY", "FOMC", "risk_on_off"]
            return payload

        resumo = "Visão simplificada de câmbio e sensibilidade a juros/inflação."
        bullets = [
            "Moedas de maior carry tendem a reagir mais a choque de risco global.",
            "Política monetária e fluxo externo são vetores centrais do câmbio.",
            "Cruzar com balança comercial melhora leitura tática.",
        ]
        payload = self._base_payload(
            "cambio",
            country_slug,
            "Câmbio",
            resumo,
            bullets,
            data,
        )
        payload["cambio"] = {
            "par": fx_pairs.get(country_slug, "N/A"),
            "spot": None,
            "variacao_30d": None,
        }
        return payload

    def _build_macro(self, data: CountryData, country_slug: str) -> Dict[str, Any]:
        real_rate = round(data.interest_rate - data.inflation_12m, 2)
        stance = "contracionista" if real_rate > 2 else "neutra/expansionista"

        if country_slug == "eua":
            usa = USA_TOPIC_GUIDE["cenariomacroeconomico"]
            bullets = usa["bullets"] + [
                f"Leitura atual: juros {data.interest_rate}% | inflação 12m {data.inflation_12m}% | juro real {real_rate}%.",
            ]
            payload = self._base_payload(
                "cenariomacroeconomico",
                country_slug,
                usa["titulo"],
                usa["resumo"],
                bullets,
                data,
            )
            payload["stance_monetaria"] = stance
            return payload

        resumo = (
            f"Com juro real em {real_rate}%, a política monetária parece {stance}"
            " no horizonte de curto prazo."
        )
        bullets = [
            f"Juros: {data.interest_rate}% | Inflação 12m: {data.inflation_12m}%.",
            f"Juro real aproximado: {real_rate}%.",
            "Monitorar atividade, fiscal e expectativas para próximos ajustes.",
        ]
        return self._base_payload(
            "cenariomacroeconomico",
            country_slug,
            "Cenário macroeconômico interno",
            resumo,
            bullets,
            data,
        )

    def _build_news(self, data: CountryData, country_slug: str) -> Dict[str, Any]:
        news = self.news_service.get_country_news(country_slug, limit=5)
        items = news.get("items", [])

        if not items:
            payload = self._base_payload(
                "noticias",
                country_slug,
                "Notícias econômicas recentes",
                "Sem notícias recentes disponíveis no momento. Tente novamente em alguns minutos.",
                ["A seção usa cache local de fontes públicas para custo zero e alta disponibilidade."],
                data,
            )
            payload["news_items"] = []
            payload["news_cache"] = {
                "origem": news.get("source", "desconhecida"),
                "atualizado_em": news.get("updated_at"),
            }
            return payload

        bullets = []
        for item in items:
            title = item.get("title", "Sem título")
            url = item.get("url", "#")
            impacto = item.get("impacto", "Sem leitura de impacto")
            bullets.append(
                f"<a href='{url}' target='_blank' rel='noopener noreferrer'>{title}</a> — Impacto: {impacto}"
            )

        payload = self._base_payload(
            "noticias",
            country_slug,
            "Notícias econômicas recentes",
            "Leitura rápida de manchetes e possível impacto macro, com regras determinísticas (sem IA em tempo real).",
            bullets,
            data,
        )
        payload["news_items"] = items
        payload["news_cache"] = {
            "origem": news.get("source", "desconhecida"),
            "atualizado_em": news.get("updated_at"),
        }
        payload["metodo_impacto"] = "heuristico_keyword_rules"
        return payload
