#!/bin/bash
# test_fred_adapter.sh - Script para testar FRED adapter

echo "=== Teste 1: Sem FRED_API_KEY (fallback) ==="
python3 -c "
from data_sources import USADataAdapter
adapter = USADataAdapter(fred_api_key=None)
data = adapter.fetch()
print(f'Taxa Selic: {data.interest_rate}%')
print(f'Inflação: {data.inflation_12m}%')
print(f'Confiança: {data.confidence}')
print(f'Fonte: {data.source}')
"

echo ""
echo "=== Teste 2: Com FRED_API_KEY válida (se disponível) ==="
if [ -z "$FRED_API_KEY" ]; then
    echo "⚠️  FRED_API_KEY não configurada"
    echo "Para testar, execute:"
    echo "  export FRED_API_KEY='sua_chave_aqui'"
    echo "  bash test_fred_adapter.sh"
else
    python3 -c "
from data_sources import USADataAdapter
adapter = USADataAdapter(fred_api_key='$FRED_API_KEY')
try:
    data = adapter.fetch()
    print(f'✓ Taxa Fed Funds: {data.interest_rate}%')
    print(f'✓ Inflação 12m: {data.inflation_12m}%')
    print(f'✓ Confiança: {data.confidence}')
    print(f'✓ Fonte: {data.source}')
except Exception as e:
    print(f'✗ Erro: {e}')
"
fi

echo ""
echo "=== Teste 3: FRED Series (Debug) ==="
if [ -z "$FRED_API_KEY" ]; then
    echo "⚠️  FRED_API_KEY não configurada, pulando teste de series"
else
    python3 -c "
from data_sources import FREDDataAdapter
adapter = FREDDataAdapter('$FRED_API_KEY')
try:
    fed = adapter._fetch_series_latest('FEDFUNDS')
    print(f'FEDFUNDS (Fed Funds Rate): {fed}%')
    cpi = adapter._fetch_cpi_12m_inflation()
    print(f'CPIAUCSL (CPI 12m): {cpi}%')
except Exception as e:
    print(f'Erro: {e}')
"
fi
