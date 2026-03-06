"""
Entrypoint da aplicação multiagente.
Orquestra a coleta de dados macroeconômicos de 5 países,
gera análises didáticas com Gemini e renderiza mapa interativo.

Uso:
    export GEMINI_API_KEY="sua_chave_aqui"
    python3 mapa_de_arbitragem.py

Output:
    mapa_educacional.html - Mapa interativo com dados e análises
"""

from coordinator import Coordinator, PipelineConfig


def run_pipeline() -> None:
    """
    Executa o pipeline completo:
    1. Coleta dados de APIs oficiais (Brasil real, demais com fallback)
    2. Gera análises narrativas com Gemini
    3. Renderiza mapa interativo
    """
    coordinator = Coordinator(PipelineConfig())
    report = coordinator.run()
    
    if report["status"] == "ok":
        print(f"\n✓ Mapa gerado com sucesso: {report['output']}")
        print(f"  Países: {report['countries_processed']}")
    else:
        print(f"\n✗ Falha no pipeline: {report.get('error', 'erro desconhecido')}")


if __name__ == "__main__":
    run_pipeline()
