"""
Exemplos de como usar a FRED API com a implementação atual.

Veja FRED_QUICKSTART.md para setup rápido.
"""

# ==============================================================================
# EXEMPLO 1: Testar sem FRED_API_KEY (usa fallback)
# ==============================================================================

from data_sources import USADataAdapter

# Sem API key: usa estimativa
adapter = USADataAdapter(fred_api_key=None)
data = adapter.fetch()

print(f"Taxa: {data.interest_rate}%")
print(f"Inflação: {data.inflation_12m}%")
print(f"Confiança: {data.confidence}")
print(f"Fonte: {data.source}")

# Output (sem FRED_API_KEY):
# Taxa: 4.5%
# Inflação: 3.2%
# Confiança: 0.7
# Fonte: Estimativa (FRED indisponível - configure FRED_API_KEY)


# ==============================================================================
# EXEMPLO 2: Testar com FRED_API_KEY (dados reais do Federal Reserve)
# ==============================================================================

import os
from data_sources import USADataAdapter

# Obter chave do ambiente
fred_key = os.getenv("FRED_API_KEY")

if fred_key:
    adapter = USADataAdapter(fred_api_key=fred_key)
    data = adapter.fetch()
    
    print(f"✓ Taxa Fed Funds: {data.interest_rate}%")
    print(f"✓ Inflação 12m: {data.inflation_12m}%")
    print(f"✓ Confiança: {data.confidence}")
    print(f"✓ Fonte: {data.source}")
    
    # Output (com FRED_API_KEY válida):
    # ✓ Taxa Fed Funds: 4.33%
    # ✓ Inflação 12m: 3.45%
    # ✓ Confiança: 0.98
    # ✓ Fonte: FRED (Federal Reserve Economic Data) - Oficial
else:
    print("⚠️ FRED_API_KEY não configurada")
    print("Execute: export FRED_API_KEY='sua_chave_aqui'")


# ==============================================================================
# EXEMPLO 3: Usar no Pipeline Completo
# ==============================================================================

from data_sources import DataSourceAgent
from coordinator import Coordinator

# Coleta dados de todos os países (USA usa FRED se chave disponível)
agent = DataSourceAgent()
country_data = agent.collect_all()

print("\n5 Países Coletados:")
for country_id, data in country_data.items():
    print(f"  {country_id}: Taxa {data.interest_rate}% ({data.source[:40]}...)")

# Output:
# 5 Países Coletados:
#   BRA: Taxa 15.0% (Banco Central (SGS) - IPCA calculado...)
#   USA: Taxa 4.5% (Estimativa - FRED indisponível...) OU Taxa 4.33% (FRED Oficial...)
#   JPN: Taxa -0.1% (Fallback - estimativa...)
#   TUR: Taxa 50.0% (Fallback - estimativa...)
#   MEX: Taxa 11.0% (Fallback - estimativa...)


# ==============================================================================
# EXEMPLO 4: Testar Apenas FRED (Debug)
# ==============================================================================

import os
from data_sources import FREDDataAdapter

fred_key = os.getenv("FRED_API_KEY")

if fred_key:
    adapter = FREDDataAdapter(fred_key)
    
    # Buscar Fed Funds Rate
    fed_funds = adapter._fetch_series_latest("FEDFUNDS")
    print(f"FEDFUNDS (Fed Funds Rate): {fed_funds}%")
    
    # Calcular CPI 12m
    cpi_12m = adapter._fetch_cpi_12m_inflation()
    print(f"CPIAUCSL (CPI 12m): {cpi_12m}%")
else:
    print("⚠️ Defina FRED_API_KEY para testar")


# ==============================================================================
# EXEMPLO 5: Tratamento de Erros
# ==============================================================================

import os
from data_sources import USADataAdapter

fred_key = os.getenv("FRED_API_KEY", "invalid_key_test")

try:
    adapter = USADataAdapter(fred_api_key=fred_key)
    data = adapter.fetch()
    
    # Se FRED falhar, vai usar fallback automaticamente
    print(f"Sucesso: {data.source}")
    
except Exception as e:
    print(f"Erro (não deve acontecer com fallback): {e}")

# Output (mesmo com chave inválida):
# Sucesso: Estimativa (FRED indisponível - configure FRED_API_KEY)
# Porque: FREDDataAdapter tenta, falha, cai no fallback


# ==============================================================================
# EXEMPLO 6: Comparar Antes vs Depois
# ==============================================================================

import os
from data_sources import USADataAdapter

print("\n=== Comparação Antes vs Depois ===\n")

# ANTES (sem FRED_API_KEY)
print("ANTES (sem FRED_API_KEY):")
adapter_before = USADataAdapter(fred_api_key=None)
data_before = adapter_before.fetch()
print(f"  Taxa: {data_before.interest_rate}%")
print(f"  Inflação: {data_before.inflation_12m}%")
print(f"  Confiança: {data_before.confidence}")
print(f"  Fonte: {data_before.source[:50]}...")

# DEPOIS (com FRED_API_KEY)
fred_key = os.getenv("FRED_API_KEY")
if fred_key:
    print("\nDEPOIS (com FRED_API_KEY):")
    adapter_after = USADataAdapter(fred_api_key=fred_key)
    data_after = adapter_after.fetch()
    print(f"  Taxa: {data_after.interest_rate}%")
    print(f"  Inflação: {data_after.inflation_12m}%")
    print(f"  Confiança: {data_after.confidence}")
    print(f"  Fonte: {data_after.source[:50]}...")
    
    # Mostrar diferença
    if data_before.confidence < data_after.confidence:
        print(f"\n  ✓ Confiança aumentou de {data_before.confidence} para {data_after.confidence}")
        print(f"  ✓ Dados agora são OFICIAIS do Federal Reserve")
else:
    print("\n⚠️ Configure FRED_API_KEY para ver dados reais")


# ==============================================================================
# EXEMPLO 7: Rodar o Script
# ==============================================================================

"""
Opção A: Sem FRED (fallback automático)
    $ python3 exemplo.py

Opção B: Com FRED (dados reais)
    $ export FRED_API_KEY="sua_chave_aqui"
    $ python3 exemplo.py

Opção C: Testar completo
    $ bash test_fred_adapter.sh

"""
