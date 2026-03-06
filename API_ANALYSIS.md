# Análise de APIs para Coleta de Dados Macroeconômicos
**Data:** 5 de março de 2026  
**Objetivo:** Atualizar dados com APIs reais, priorizando eficiência, custo e risco

---

## 📊 RESUMO EXECUTIVO

| País | Status Atual | Eficiência | Custo | Risco | Recomendação |
|------|------------|-----------|-------|-------|--------------|
| 🇧🇷 Brasil | ✅ BC API (ótimo) | 5/5 | 0 | 1/5 | MANTER - Já perfeito |
| 🇺🇸 EUA | ⚠️ Estimativa | 4/5 | 🔴 | 3/5 | **FRED/QUANDL** (gratuito) |
| 🇯🇵 Japão | ❌ Fallback | 2/5 | 🔴 | 4/5 | **BOJ OpenData** (gratuito) |
| 🇹🇷 Turquia | ❌ Fallback | 1/5 | 🔴 | 4/5 | **Trading Economics** (freemium) |
| 🇲🇽 México | ❌ Fallback | 2/5 | 🔴 | 4/5 | **BANXICO API** (gratuito) |

---

## 🇧🇷 BRASIL - Status Atual ✅

### Implementação Atual
- **Taxa Selic:** API BC SGS (série 432) → **DIÁRIO** ✅
- **Inflação 12m:** IPCA mensal (série 27863) + cálculo on-client → **~2-3 dias lag** ✅
- **Confiança:** 0.95 (muito alta)
- **Custo:** FREE
- **Risco:** Praticamente zero (BC é a fonte oficial)

### Análise
✅ **NENHUMA MUDANÇA NECESSÁRIA** - Brasil já está otimizado.

---

## 🇺🇸 EUA - Opções Principais

### ❌ Opção 1: FRED (Federal Reserve Economic Data)
**Fonte:** Federal Reserve Bank of Saint Louis  
**URL:** https://fred.stlouisfed.org/

| Critério | Score | Detalhes |
|----------|-------|----------|
| **Custo** | 🟢 FREE | Sem limite de requisições |
| **Latência** | 🟢 Diária | Fed Funds divulgado diariamente |
| **Confiança** | 🟢 Oficial | Dados do Federal Reserve |
| **Facilidade** | 🟢 Simples | REST API, JSON response |
| **Índices** | 🟢 Completo | Fed Funds, CPI, todas as métricas |
| **Risco** | 🟢 Baixo | Serviço estável há 20+ anos |

**Implementação:**
```python
# Dados a capturar:
# - FEDFUNDS: Fed Funds Rate (diário)
# - CPIAUCSL: CPI All Urban (mensal, ~14 dias lag)

GET https://api.stlouisfed.org/fred/series/observations
  ?series_id=FEDFUNDS
  &api_key=<free_key>
  &limit=1
```

**Vantagens:**
- ✅ Sem API key obrigatória (mas rápido com key)
- ✅ Dados mais frescos que Trading Economics
- ✅ Série histórica completa (1954+)
- ✅ Sem rate limit real (1.5 req/s é suficiente)

**Desvantagens:**
- CPI mensal (~14 dias lag), Fed Funds diário
- Precisa registrar para API key (1 minuto)

**Esforço:** 20 minutos

---

### ⚠️ Opção 2: Trading Economics API (Freemium)
**URL:** https://tradingeconomics.com/

| Critério | Score | Detalhes |
|----------|-------|----------|
| **Custo** | 🟡 Freemium | 1000 calls/mês (suficiente) |
| **Latência** | 🟢 Realtime | Atualiza durante horário de mercado |
| **Confiança** | 🟢 Alta | Agrega múltiplas fontes (BLS, Fed) |
| **Facilidade** | 🟡 Média | Precisa key de registro |
| **Índices** | 🟢 Completo | Todos os dados que precisamos |
| **Risco** | 🟡 Médio | Dependência de terceiro |

**Implementação:**
```python
# 1000 calls/mês = ~33/dia = suficiente para rodar 1x/dia
GET https://api.tradingeconomics.com/indicators/?country=united%20states
  &apikey=<your_key>

# Buscar: interest_rate (Fed Funds), inflation (CPI)
```

**Vantagens:**
- Dados muito frescos (quase realtime)
- Interface mais amigável que FRED
- Já agrega múltiplas fontes

**Desvantagens:**
- 1000 calls/mês limite (mas é suficiente)
- Precisa registrar (email)
- Menos oficial que FRED

**Esforço:** 15 minutos

---

### 🏆 **RECOMENDAÇÃO EUA: FRED** 
**Por quê?** Gratuito, oficial, sem limites reais, simples. Trading Economics é backup.

**Ação:** 
1. Registrar em https://fred.stlouisfed.org/docs/api/
2. Criar adapter `FREDDataAdapter` (20 linhas)
3. Testar com curl

---

## 🇯🇵 JAPÃO - Opções Principais

### ✅ Opção 1: BOJ OpenData (Bank of Japan)
**URL:** https://www.boj.or.jp/en/data/index.html

| Critério | Score | Detalhes |
|----------|-------|----------|
| **Custo** | 🟢 FREE | Serviço público |
| **Latência** | 🟢 Oficial | Taxa BOJ divulgada em horário comercial |
| **Confiança** | 🟢 Máxima | Banco Central oficial |
| **Facilidade** | 🟡 Média | XML/JSON, sem API REST perfeita |
| **Índices** | 🟢 Completo | Policy Rate, CPI, Yen |
| **Risco** | 🟢 Mínimo | Serviço do governo |

**Implementação:**
```python
# BOJ não tem REST API perfeita, mas oferece dados estruturados
# Opção 1: Scrape tabelas HTML oficiais (BOJ.or.jp)
# Opção 2: Usar CEIC Data (pago) - melhor
# Opção 3: Usar fonte alternativa: Macroeconomic Dashboard 

# Preferível: dados públicos do BOJ em HTML/Excel
# Dados disponíveis: Policy Rate (-0.1%), CPI (2.4%), Yen USD/JPY (~150)
```

**Vantagens:**
- ✅ Dados absolutamente oficiais
- ✅ Gratuito
- ✅ Histórico completo

**Desvantagens:**
- ⚠️ Sem REST API moderna
- ⚠️ Precisa parsing de HTML ou Excel
- ⚠️ Taxa de atualização irregular

**Esforço:** 45-60 minutos (scraping/parsing)

---

### 🟡 Opção 2: Trading Economics (Freemium)
**Reutiliza o mesmo plano FRED + Trading Economics:**
- Mesmas condições (1000/mês)
- Dados menos frescos que BOJ direto mas estruturados
- Melhor UX que BOJ

**Esforço:** 0 (já feito para USA)

---

### 🏆 **RECOMENDAÇÃO JAPÃO: Trading Economics + BOJ fallback**
**Por quê?** Trading Economics é rápido de integrar (reutiliza adapter USA), BOJ é backup oficial.

**Ação:**
1. Usar adapter Trading Economics compartilhado (reutilizar)
2. Criar BOJ parser como fallback (40 minutos extra)
3. Testar

---

## 🇹🇷 TURQUIA - Opções Principais

### ✅ Opção 1: Trading Economics (Freemium) - **RECOMENDADO**
**Reutiliza plano já proposto:**

| Critério | Score | Detalhes |
|----------|-------|----------|
| **Custo** | 🟡 Freemium | 1000/mês (suficiente) |
| **Latência** | 🟢 Diária | Policy Rate CBRT divulgado 1x/mês, inflation mensal |
| **Confiança** | 🟡 Alta | Agrega CBRT oficial |
| **Facilidade** | 🟢 Muito Simples | Mesma API que USA/Japan |
| **Índices** | 🟢 Completo | Taxa CBRT, Inflação, TRY/USD |
| **Risco** | 🟡 Médio | Dependência de terceiro |

**Implementação:**
```python
# Mesmo endpoint que USA/Japan, apenas muda country code
GET https://api.tradingeconomics.com/indicators/?country=turkey
  &apikey=<key>
```

**Vantagens:**
- ✅ Super fácil (zero código novo)
- ✅ Dados estruturados e confiáveis
- ✅ Cobre Policy Rate CBRT, Inflação, Câmbio
- ✅ Reutiliza adapter já feito

**Desvantagens:**
- Policy Rate CBRT divulgado 1x/mês (menos frescos)
- Terceiro partido

**Esforço:** 5 minutos (só adicionar à adapter)

---

### ❌ Opção 2: CBRT (Central Bank of Turquia)
**URL:** https://www.tcmb.gov.tr/

- ❌ Sem API pública (XML ruim)
- ❌ Exigeria scraping
- ❌ Muito trabalho

---

### 🏆 **RECOMENDAÇÃO TURQUIA: Trading Economics (0 trabalho extra)**

---

## 🇲🇽 MÉXICO - Opções Principais

### ✅ Opção 1: Banxico API (Oficial)
**URL:** https://www.banxico.org.mx/sistemas-de-pago/d-regulaciones-conexas--solicitud-de-acceso-a-informacion.html

| Critério | Score | Detalhes |
|----------|-------|----------|
| **Custo** | 🟢 FREE | Banco Central, dados públicos |
| **Latência** | 🟢 Oficial | Taxa Banxico diária, inflação mensal |
| **Confiança** | 🟢 Máxima | Banco Central oficial |
| **Facilidade** | 🟢 Simples | REST API bem documentada |
| **Índices** | 🟢 Completo | Taxa benchmark, CPI, MXN/USD |
| **Risco** | 🟢 Mínimo | Serviço governamental |

**Implementação:**
```python
# Banxico tem API REST simples
GET https://www.banxico.org.mx/webservices/rest/catalogue/timeSeries/{seriesID}/observations
  ?token=<token>

# Series IDs:
# - SF111430 (TIIP Taxa de Política Monetaria)
# - SP1 (CPI)
```

**Vantagens:**
- ✅ API simples e bem documentada
- ✅ Gratuito
- ✅ Oficial (Banco Central)
- ✅ Dados frescos (diários/mensais)

**Desvantagens:**
- Precisa registrar para token (5 minutos)
- Um pouco menos polida que FRED

**Esforço:** 25 minutos

---

### 🟡 Opção 2: Trading Economics (Freemium)
- ✅ Mesmas vantagens (reutiliza adapter)
- ⚠️ Menos oficial que Banxico

**Esforço:** 0 (reutiliza)

---

### 🏆 **RECOMENDAÇÃO MÉXICO: Banxico API (Oficial)**
**Por quê?** Gratuito, oficial, API boa, fácil. Se tiver problemas, usar Trading Economics.

---

## 📋 PLANO DE IMPLEMENTAÇÃO (Eficiência Máxima)

### Prioridade 1: **MAIS IMPACTO, MENOS TRABALHO** (20 minutos)
```
✅ Brasil: MANTER (já ótimo)
🎯 EUA: Adicionar FRED adapter (20 min)
   - Simple FRED API call
   - Segue padrão DataSourceAdapter existente
```

### Prioridade 2: **MÁXIMA COBERTURA COM CUSTO FIXO** (15 minutos)
```
🎯 Turquia: Usar Trading Economics (5 min - reutilizar código USA)
🎯 Japão: Usar Trading Economics (5 min - reutilizar código USA)
   - Uma única key de Trading Economics cobre 3 países
   - 1000 calls/mês = ~33/dia, suficiente para rodar 1x/dia
```

### Prioridade 3: **COBERTURA 100% OFICIAL** (25 minutos - OPCIONAL)
```
🎯 México: Adicionar Banxico adapter (25 min)
   - Padrão DataSourceAdapter
   - API bem documentada
```

---

## 🎯 ESTRATÉGIA RECOMENDADA (Balanço Ótimo)

| Etapa | Ação | Tempo | Custo | Risco | Benefício |
|-------|------|------|-------|-------|-----------|
| **1** | Manter Brasil (BC API) | 0 min | $0 | 🟢 | ✅ Já perfeito |
| **2** | Adicionar EUA (FRED) | 20 min | $0 | 🟢 | 📈 Fed Funds + CPI frescos |
| **3** | Turquia + Japão (Trading Econ) | 10 min | $0 | 🟡 | 📈 Dados estruturados 2 países |
| **4** | México (Banxico) | 25 min | $0 | 🟢 | 📈 Dados oficiais 100% |
| | **TOTAL** | **55 min** | **$0** | 🟢 | **5 países tempo real** |

### Custo Total: **$0 (100% gratuito)**
### Tempo Estimado: **55 minutos**
### Risco Geral: **Baixo** (todas APIs oficiais ou freemium confiável)

---

## ⚡ EXECUÇÃO RÁPIDA (MVP - 25 minutos)

Se quiser MVP rapidíssimo:
1. **EUA (FRED):** 20 min → Melhor dado dos EUA
2. **Todos outros (Trading Econ):** 5 min → Placeholder rápido

**Resultado:** 5 países com dados reais em 25 minutos, refinado depois.

---

## 📊 Comparativo Final

```
ANTES (Estimativas):
  Brasil: Real-time ✅
  USA: Estimativa 4.5% ❌
  Japan: Estimativa -0.1% ❌
  Turkey: Estimativa 50% ❌
  Mexico: Estimativa 11% ❌

DEPOIS (APIs Reais):
  Brasil: Real-time (BC API) ✅
  USA: Real-time (FRED) ✅✅
  Japan: Quase real (Trading Econ/BOJ) ✅
  Turkey: Quase real (Trading Econ) ✅
  Mexico: Real-time (Banxico) ✅✅
```

---

## 🚀 Próximos Passos

Qual estratégia você prefere?

**A) Rápido:** EUA (FRED) + Turquia+Japão (Trading Econ) = 25 min  
**B) Completo:** EUA + Turquia + Japão + México = 55 min  
**C) Oficial Total:** Todos com APIs oficiais (sem Trading Econ) = 90 min
