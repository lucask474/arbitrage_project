"""
Orquestrador principal da aplicação multiagente.

Responsabilidades:
1. DataSourceAgent - Coleta de dados de múltiplas fontes
2. NarrativeAgent - Geração de análises didáticas com Gemini
3. AnalysisAgent - Validação e processamento de dados
4. MapAgent - Renderização de mapa interativo

Fluxo:
    Collect → Analyze → Render
"""

import os
from dataclasses import dataclass
from typing import Any, Dict

import folium
import pandas as pd
from google import genai

from big_mac_ppp import get_big_mac_reference
from data_sources import DataSourceAgent, CountryData


@dataclass
class PipelineConfig:
    model: str = "gemini-2.5-flash"
    output_html: str = "mapa_educacional.html"
    use_real_data: bool = True  # Se True, usa APIs reais; se False, usa Gemini


class NarrativeAgent:
    """Agente que gera análise didática usando Gemini"""
    
    def __init__(self, model: str):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("Defina GEMINI_API_KEY no ambiente.")
        
        self.client = genai.Client(api_key=api_key)
        self.model = model
    
    def generate_analysis(self, country_data: CountryData) -> str:
        """Gera análise didática para um país específico"""
        prompt = f"""
Aja como um professor de economia didático.
Para o país {country_data.country}, com:
- Taxa de juros: {country_data.interest_rate}%
- Inflação (12 meses): {country_data.inflation_12m}%
- Juro real: {country_data.interest_rate - country_data.inflation_12m:.2f}%

Escreva EXATAMENTE 2 parágrafos didáticos para leigos:
1. Primeiro parágrafo: explique a política monetária atual do país de forma simples.
2. Segundo parágrafo: cite a principal notícia econômica recente do país.

Retorne apenas o texto, sem formatação markdown.
"""
        
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
        )
        return response.text.strip()


class AnalysisAgent:
    @staticmethod
    def process_country_data(
        country_data_dict: Dict[str, CountryData],
        narrative_agent: NarrativeAgent
    ) -> pd.DataFrame:
        """
        Processa dados coletados e gera análises narrativas.
        Converte CountryData para DataFrame padronizado.
        """
        rows = []
        
        for country_id, data in country_data_dict.items():
            print(f"Gerando análise narrativa: {data.country}...", end=" ")
            try:
                analysis = narrative_agent.generate_analysis(data)
                print("✓")
            except Exception as e:
                print(f"✗ Usando fallback")
                analysis = f"Dados coletados de {data.source}. Análise detalhada indisponível."
            
            rows.append({
                "id": data.id,
                "Slug": AnalysisAgent._slug_from_country_id(data.id),
                "Pais": data.country,
                "Juros": data.interest_rate,
                "Inflacao": data.inflation_12m,
                "JuroReal": round(data.interest_rate - data.inflation_12m, 2),
                "Lat": data.lat,
                "Lon": data.lon,
                "Analise": analysis,
                "Fonte": data.source,
                "Confianca": data.confidence
            })
        
        df = pd.DataFrame(rows)
        
        # Validação básica
        if df.empty:
            raise ValueError("Nenhum dado válido para processar")
        
        return df

    @staticmethod
    def _slug_from_country_id(country_id: str) -> str:
        mapping = {
            "BRA": "brasil",
            "USA": "eua",
            "JPN": "japao",
            "TUR": "turquia",
            "MEX": "mexico",
        }
        return mapping.get(country_id, country_id.lower())


class MapAgent:
    @staticmethod
    def _build_brazil_ppp_section() -> str:
        """Bloco didático do Índice Big Mac (PPC) para o popup do Brasil."""
        br_ref = get_big_mac_reference("brasil")
        usa_ref = get_big_mac_reference("eua")

        if not br_ref or not usa_ref:
            return ""

        big_mac_brl_usd = br_ref.price_usd
        big_mac_usa_usd = usa_ref.price_usd
        undervaluation_pct = ((big_mac_brl_usd / big_mac_usa_usd) - 1.0) * 100.0

        return f"""
        <div class="ppp-card">
            <div class="ppp-title">O Cenário</div>
            <div class="ppp-text">
                O Banco Central está segurando os juros altos para frear os preços no supermercado,
                tentando reancorar as expectativas de inflação e reduzir a pressão sobre o custo de vida.
            </div>

            <div class="ppp-title ppp-title-gap">O Teste do Hambúrguer (Índice Big Mac / PPC)</div>
            <div class="ppp-text">
                Hoje um Big Mac custa cerca de US$ {big_mac_brl_usd:.2f} no Brasil e US$ {big_mac_usa_usd:.2f} nos EUA.
                Isso sugere uma desvalorização implícita do real de {abs(undervaluation_pct):.1f}% pela ótica de paridade de poder de compra (PPC),
                embora diferenças de custo local (salário, aluguel, impostos e logística) também influenciem o preço final.
            </div>
            <div class="ppp-footnote">
                Fonte: {br_ref.source} | Data-base: {br_ref.reference_date}
            </div>
        </div>
        """

    @staticmethod
    def render(df: pd.DataFrame, output_html: str) -> None:
        world_map = folium.Map(location=[20, 0], zoom_start=2)

        helper_css = """
        <style>
            .country-popup {
                font-family: Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
                width: 340px;
                color: #0f172a;
            }
            .popup-card {
                background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                padding: 10px;
                box-shadow: 0 8px 20px rgba(15, 23, 42, 0.08);
            }
            .popup-header {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 8px;
                margin-bottom: 8px;
            }
            .popup-title {
                font-size: 16px;
                font-weight: 800;
                color: #1e293b;
                margin: 0;
            }
            .status-dot {
                width: 10px;
                height: 10px;
                border-radius: 50%;
                display: inline-block;
            }
            .status-dot.ok { background: #22c55e; }
            .status-dot.warn { background: #f59e0b; }
            .kpi-row {
                display: flex;
                gap: 6px;
                flex-wrap: wrap;
                margin-bottom: 8px;
            }
            .kpi-pill {
                display: inline-flex;
                align-items: center;
                gap: 4px;
                padding: 4px 8px;
                border-radius: 999px;
                border: 1px solid #dbeafe;
                background: #eff6ff;
                color: #1d4ed8;
                font-size: 11px;
                font-weight: 700;
            }
            .analysis-box {
                margin: 8px 0;
                padding: 8px;
                border-radius: 8px;
                border: 1px solid #e5e7eb;
                background: #ffffff;
                font-size: 12px;
                color: #334155;
                text-align: justify;
                line-height: 1.45;
            }
            .ppp-card {
                margin-top: 10px;
                padding: 10px;
                border: 1px solid #e2e8f0;
                border-radius: 10px;
                background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            }
            .ppp-title {
                font-size: 13px;
                font-weight: 800;
                color: #0f172a;
                margin-bottom: 4px;
            }
            .ppp-title-gap { margin-top: 10px; }
            .ppp-text {
                font-size: 12px;
                color: #334155;
                text-align: justify;
                line-height: 1.45;
            }
            .ppp-footnote {
                font-size: 11px;
                color: #64748b;
                margin-top: 6px;
            }
            .guide-box { margin-top: 8px; }
            .guide-select {
                width: 100%;
                padding: 8px;
                border-radius: 8px;
                border: 1px solid #cbd5e1;
                font-size: 12px;
                color: #0f172a;
                background: #ffffff;
            }
            .guide-content {
                margin-top: 8px;
                padding: 10px;
                border-radius: 8px;
                background: #ffffff;
                border: 1px solid #e5e7eb;
                font-size: 12px;
                color: #0f172a;
                max-height: 260px;
                overflow-y: auto;
                line-height: 1.45;
            }
            .guide-content .muted { color: #64748b; }
            .guide-content ul {
                margin: 6px 0 0 16px;
                padding: 0;
            }
            .guide-content li { margin-bottom: 4px; }
            .cache-badge {
                display: inline-block;
                margin-top: 6px;
                padding: 2px 8px;
                border-radius: 999px;
                background: #e2e8f0;
                color: #0f172a;
                font-size: 11px;
                font-weight: 600;
            }
            .source-line {
                margin-top: 8px;
                padding-top: 8px;
                border-top: 1px dashed #e2e8f0;
                color: #64748b;
                font-size: 11px;
            }
            .macro-badge {
                display: inline-block;
                margin-top: 6px;
                padding: 3px 8px;
                border-radius: 999px;
                font-size: 11px;
                font-weight: 700;
            }
            .macro-badge.favoravel { background: #dcfce7; color: #166534; }
            .macro-badge.neutro { background: #fef9c3; color: #854d0e; }
            .macro-badge.atencao { background: #fee2e2; color: #991b1b; }
            .guide-mini-title {
                margin-top: 8px;
                font-size: 11px;
                font-weight: 700;
                color: #334155;
                text-transform: uppercase;
                letter-spacing: 0.03em;
            }
        </style>
        """

        helper_js = """
        <script>
            function timeAgoFromIso(isoString) {
                if (!isoString) return 'tempo indisponível';
                const dt = new Date(isoString);
                if (Number.isNaN(dt.getTime())) return 'tempo indisponível';

                const diffMs = Date.now() - dt.getTime();
                const diffMin = Math.max(0, Math.floor(diffMs / 60000));

                if (diffMin < 1) return 'agora';
                if (diffMin < 60) return `há ${diffMin} min`;

                const diffH = Math.floor(diffMin / 60);
                if (diffH < 24) return `há ${diffH}h`;

                const diffD = Math.floor(diffH / 24);
                return `há ${diffD}d`;
            }

            async function loadCountrySection(countrySlug, section, targetId) {
                const target = document.getElementById(targetId);
                if (!target || !section) return;
                target.innerHTML = '<span class="muted">Carregando...</span>';

                try {
                    const endpoint = `/${section}/${countrySlug}`;
                    const response = await fetch(endpoint);
                    if (!response.ok) {
                        throw new Error(`HTTP ${response.status}`);
                    }
                    const data = await response.json();

                    const bullets = (data.bullets || [])
                        .map(item => `<li>${item}</li>`)
                        .join('');

                    const semaforo = data.semaforo_macro || {};
                    const semaforoStatus = semaforo.status || 'neutro';
                    const semaforoRotulo = semaforo.rotulo || 'Neutro';
                    const semaforoExp = semaforo.explicacao || '';

                    const confiancaNivel = data.confianca_nivel || '-';
                    const recenciaDados = data.recencia_dados || 'tempo indisponível';

                    const impactoNoBolso = (data.impacto_no_bolso || [])
                        .map(item => `<li>${item}</li>`)
                        .join('');

                    const glossario = (data.glossario || [])
                        .map(entry => `<li><b>${entry.termo}</b>: ${entry.definicao}</li>`)
                        .join('');

                    const historicoCurto = data.historico_curto || {};
                    const historicoResumo = historicoCurto.resumo || '';
                    const historicoPontos = (historicoCurto.pontos || [])
                        .slice(-4)
                        .map(p => {
                            const ts = p.timestamp ? String(p.timestamp).slice(0, 10) : '-';
                            return `<li>${ts}: juro real ${p.juro_real ?? '-'}% (juros ${p.juros ?? '-'}% | inflação ${p.inflacao_12m ?? '-'}%)</li>`;
                        })
                        .join('');

                    let newsBadge = '';
                    if (section === 'noticias') {
                        const cacheInfo = data.news_cache || {};
                        const origem = cacheInfo.origem || 'cache';
                        const age = timeAgoFromIso(cacheInfo.atualizado_em);
                        newsBadge = `<div class="cache-badge">Notícias ${age} · ${origem}</div>`;
                    }

                    target.innerHTML = `
                        <div><b>${data.titulo || 'Guia'}</b></div>
                        <div style="margin-top:4px;">${data.resumo || ''}</div>
                        <div class="macro-badge ${semaforoStatus}">Semáforo macro: ${semaforoRotulo}</div>
                        <div class="muted" style="margin-top:4px;">${semaforoExp}</div>
                        ${newsBadge}
                        <ul>${bullets}</ul>
                        ${impactoNoBolso ? `<div class="guide-mini-title">Impacto no bolso</div><ul>${impactoNoBolso}</ul>` : ''}
                        ${historicoResumo ? `<div class="guide-mini-title">Mini histórico</div><div style="margin-top:4px;">${historicoResumo}</div>` : ''}
                        ${historicoPontos ? `<ul>${historicoPontos}</ul>` : ''}
                        ${glossario ? `<div class="guide-mini-title">Glossário rápido</div><ul>${glossario}</ul>` : ''}
                        <div class="source-line">
                            Fonte: ${(data.fontes || []).join(', ')} | Confiança: ${data.confianca ?? '-'} (${confiancaNivel}) | Dados: ${recenciaDados}
                        </div>
                    `;
                } catch (err) {
                    target.innerHTML = '<span class="muted">Não foi possível carregar a seção.</span>';
                }
            }
        </script>
        """

        world_map.get_root().header.add_child(folium.Element(helper_css))
        world_map.get_root().html.add_child(folium.Element(helper_js))

        folium.Choropleth(
            geo_data="https://raw.githubusercontent.com/python-visualization/folium/main/examples/data/world-countries.json",
            name="Juro Real",
            data=df,
            columns=["id", "JuroReal"],
            key_on="feature.id",
            fill_color="RdYlGn",
            nan_fill_color="lightgrey",
            legend_name="Taxa de Juro Real (%)",
        ).add_to(world_map)

        for _, row in df.iterrows():
            fonte_info = f"<br><small><i>Fonte: {row['Fonte']}</i></small>" if 'Fonte' in row else ""
            status_class = "ok" if row.get('Confianca', 1.0) >= 0.9 else "warn"
            target_id = f"guide-{row['id'].lower()}"
            brazil_ppp_section = MapAgent._build_brazil_ppp_section() if row.get("Slug") == "brasil" else ""
            
            html_popup = f"""
            <div class="country-popup">
                <div class="popup-card">
                    <div class="popup-header">
                        <h3 class="popup-title">{row['Pais']}</h3>
                        <span class="status-dot {status_class}"></span>
                    </div>
                    <div class="kpi-row">
                        <span class="kpi-pill">Juro real: {row['JuroReal']}%</span>
                        <span class="kpi-pill">Juros: {row['Juros']}%</span>
                        <span class="kpi-pill">Inflação: {row['Inflacao']}%</span>
                    </div>
                    <div class="analysis-box">
                        {row['Analise']}
                    </div>
                    {brazil_ppp_section}
                    <div class="guide-box">
                        <select class="guide-select" onchange="loadCountrySection('{row['Slug']}', this.value, '{target_id}')">
                            <option value="">Abrir guia rápido...</option>
                            <option value="papelnaeconomiamundial">Papel na economia mundial</option>
                            <option value="riscopais">Risco país</option>
                            <option value="cambio">Câmbio</option>
                            <option value="cenariomacroeconomico">Cenário macroeconômico interno</option>
                            <option value="noticias">Notícias</option>
                        </select>
                        <div id="{target_id}" class="guide-content">
                            <span class="muted">Selecione uma seção para consultar o endpoint.</span>
                        </div>
                    </div>
                    {fonte_info}
                </div>
            </div>
            """

            folium.Marker(
                location=[row["Lat"], row["Lon"]],
                popup=folium.Popup(html_popup, max_width=370),
                icon=folium.Icon(color="blue", icon="info-sign"),
            ).add_to(world_map)

        world_map.save(output_html)


class Coordinator:
    def __init__(self, config: PipelineConfig):
        self.config = config
        self.data_source_agent = DataSourceAgent()
        self.narrative_agent = NarrativeAgent(model=config.model)
        self.analysis_agent = AnalysisAgent()
        self.map_agent = MapAgent()

    def run(self) -> Dict[str, Any]:
        report: Dict[str, Any] = {
            "status": "ok",
            "countries_collected": 0,
            "countries_processed": 0,
            "output": self.config.output_html,
            "sources": []
        }
        
        try:
            # Fase 1: Coleta de dados de APIs reais
            print("\n=== FASE 1: Coleta de Dados ===")
            country_data = self.data_source_agent.collect_all()
            report["countries_collected"] = len(country_data)
            report["sources"] = [d.source for d in country_data.values()]
            
            # Fase 2: Processamento e geração de análises
            print("\n=== FASE 2: Análise e Narrativas ===")
            df = self.analysis_agent.process_country_data(
                country_data, 
                self.narrative_agent
            )
            report["countries_processed"] = len(df)
            
            # Fase 3: Renderização do mapa
            print("\n=== FASE 3: Renderização do Mapa ===")
            self.map_agent.render(df, self.config.output_html)
            print(f"✓ Mapa gerado: {self.config.output_html}\n")
            
            return report
            
        except Exception as e:
            report["status"] = "error"
            report["error"] = str(e)
            return report
