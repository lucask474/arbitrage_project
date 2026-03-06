# 📚 FRED API - Séries Disponíveis e Exemplos

**Documentação:** https://fred.stlouisfed.org/docs/api/  
**Registro:** https://fred.stlouisfed.org/docs/api/api_key.html

---

## 🔑 Série Principal Implementada

### FEDFUNDS - Federal Funds Rate
```
Series ID: FEDFUNDS
Frequência: Diária (apenas dias úteis)
Unidade: Percentual (%) anual
Lag: 0 dias (divulgado intraday)
Descrição: A taxa de juros overnight que os bancos cobram um do outro
```

**Uso Atual:**
```python
url = "https://api.stlouisfed.org/fred/series/FEDFUNDS/observations"
params = {
    "api_key": FRED_API_KEY,
    "limit": 1,
    "sort_order": "desc",
    "file_type": "json"
}
response = requests.get(url, params=params)
fed_funds = float(response.json()["observations"][0]["value"])
```

---

## 📊 Série Secundária Implementada

### CPIAUCSL - Consumer Price Index All Urban
```
Series ID: CPIAUCSL
Frequência: Mensal
Base: 1982-84 = 100
Lag: ~14 dias (divulgado entre 10-12 dias úteis do mês seguinte)
Descrição: Índice de preços ao consumidor principal (inflação)
```

**Uso Atual:**
```python
# Busca últimos 13 meses (para calcular 12m)
url = "https://api.stlouisfed.org/fred/series/CPIAUCSL/observations"
params = {
    "api_key": FRED_API_KEY,
    "limit": 13,
    "sort_order": "desc",
    "file_type": "json"
}

# Calcula: ((CPI_atual / CPI_12m_atrás) - 1) * 100
inflacao_12m = ((cpi_atual / cpi_12m_atras) - 1.0) * 100
```

---

## 🔓 Séries Alternativas (Bonus)

Caso queira adicionar mais métricas no futuro:

### Taxa de Desemprego
```
UNRATE: Unemployment Rate
Frequência: Mensal
Lag: ~5 dias
URL: https://fred.stlouisfed.org/series/UNRATE
```

### Produto Interno Bruto (PIB)
```
A191RL1Q225SBEA: Real Gross Domestic Product
Frequência: Trimestral
URL: https://fred.stlouisfed.org/series/A191RL1Q225SBEA
```

### Produção Industrial
```
INDPRO: Industrial Production Index
Frequência: Mensal
URL: https://fred.stlouisfed.org/series/INDPRO
```

### Confiança do Consumidor
```
UMCSENT: University of Michigan Inflation Expectation
Frequência: Mensal
URL: https://fred.stlouisfed.org/series/UMCSENT
```

---

## 🧪 Testar Séries via CLI

### 1. Registre uma API Key
https://fred.stlouisfed.org/docs/api/api_key.html

### 2. Exporte a chave
```bash
export FRED_API_KEY="sua_chave_aqui"
```

### 3. Teste Fed Funds (última observação)
```bash
curl -s "https://api.stlouisfed.org/fred/series/FEDFUNDS/observations?api_key=${FRED_API_KEY}&limit=1&sort_order=desc&file_type=json" | jq '.observations[0]'
```

**Resposta Exemplo:**
```json
{
  "date": "2026-03-05",
  "value": "4.33"
}
```

### 4. Teste CPI (últimos 3 meses)
```bash
curl -s "https://api.stlouisfed.org/fred/series/CPIAUCSL/observations?api_key=${FRED_API_KEY}&limit=3&sort_order=desc&file_type=json" | jq '.observations'
```

**Resposta Exemplo:**
```json
[
  {"date": "2026-02-01", "value": "315.789"},
  {"date": "2026-01-01", "value": "315.234"},
  {"date": "2025-12-01", "value": "314.567"}
]
```

---

## 📈 Calendário de Divulgação

| Série | Frequência | Divulgação | Lag |
|-------|-----------|------------|-----|
| **FEDFUNDS** | Diária | Intraday | 0d |
| **CPIAUCSL** | Mensal | 10-12 dias úteis | ~14d |
| UNRATE | Mensal | Primeira sexta-feira | ~5d |
| A191RL1Q225SBEA | Trimestral | ~1 mês | ~30d |
| INDPRO | Mensal | ~15º dia | ~15d |

---

## 🔗 Endpoints FRED Úteis

### 1. Buscar Série por Palavra-chave
```bash
GET https://api.stlouisfed.org/fred/series/search
  ?search_text=unemployment
  &api_key=YOUR_API_KEY
  &limit=100
  &file_type=json
```

### 2. Obter Info da Série
```bash
GET https://api.stlouisfed.org/fred/series/FEDFUNDS
  ?api_key=YOUR_API_KEY
  &file_type=json
```

**Resposta:**
```json
{
  "id": "FEDFUNDS",
  "title": "Effective Federal Funds Rate",
  "units": "Percent",
  "frequency": "Daily",
  "last_updated": "2026-03-05T20:30:00Z",
  ...
}
```

### 3. Histórico Completo com Datas
```bash
GET https://api.stlouisfed.org/fred/series/FEDFUNDS/observations
  ?api_key=YOUR_API_KEY
  &observation_start=2025-01-01
  &observation_end=2026-03-05
  &file_type=json
```

---

## 💡 Dicas Úteis

### 1. Parsing JSON Preguiçoso
```bash
# Instale jq se não tiver:
sudo apt install jq

# Use para pretty-print:
curl -s "https://api.stlouisfed.org/fred/series/FEDFUNDS/observations?..." | jq '.'
```

### 2. Comparar Com Outros Índices
```bash
# Você pode buscar múltiplas séries e comparar:

# Japão comparável a FEDFUNDS:
JPY_RATE = "JPUSXRA"  # Bank of Japan Policy Rate

# Inflação global comparável a CPIAUCSL:
DEU_INFLATION = "DEUCPIALLMINMEI"  # Alemanha CPI
```

### 3. Rate Limiting
- **Limite:** 120 requisições/minuto
- **Nossa app:** 1-2 requisições/execução = ✅ ZERO problemas

### 4. Campos Opcionais em Observações
```json
{
  "date": "2026-03-05",
  "value": "4.33",
  "realtime_start": "2026-03-05",
  "realtime_end": "2026-03-05"
}
```

Se `value` for "." = dado não disponível, trate como null.

---

## 🚀 Próxima Etapa: Expandir Séries

Para adicionar mais métricas (desemprego, PIB, etc), siga o padrão:

```python
def _fetch_unemployment(self) -> float:
    """Busca taxa de desemprego (UNRATE)"""
    return self._fetch_series_latest("UNRATE")

def _fetch_gdp_growth(self) -> float:
    """Busca crescimento do PIB (A191RL1Q225SBEA)"""
    # Trimestral, precisa de tratamento especial
    # Implementar se necessário
    pass
```

---

## 📞 Suporte FRED

- **Documentação:** https://fred.stlouisfed.org/docs/api/
- **Série Browser:** https://fred.stlouisfed.org/
- **Report Issues:** https://github.com/FRBSL/FRED-API/issues

---

## ✅ Checklist

Antes de usar FRED em produção:

- [ ] Registrado em https://fred.stlouisfed.org/docs/api/
- [ ] API Key copiada
- [ ] Testou `test_fred_adapter.sh` com sucesso
- [ ] Configurou `FRED_API_KEY` env var
- [ ] Rodou `python3 mapa_de_arbitragem.py` com dados reais
- [ ] Verificou que Fed Funds e CPI são números reais
- [ ] Verificou que confiança é 0.98 (não 0.7)

**Tudo pronto!** 🎉
