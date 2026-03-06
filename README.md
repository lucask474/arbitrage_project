# Arbitrage Project - Mapa Educacional Macroeconomômico

Aplicação multiagente que coleta dados macroeconômicos de **5 países** (Brasil, EUA, Japão, Turquia, México) e renderiza um mapa interativo com análises didáticas sobre juros, inflação e juro real.

## 🏗️ Arquitetura

```
DataSourceAgent (coleta)
├─ BrazilDataAdapter      → Banco Central (API SGS) - DADOS REAIS
├─ USADataAdapter         → FRED/Trading Economics - Estimativa
└─ FallbackAdapters       → Japão, Turquia, México

↓

NarrativeAgent (análise)  → Gemini 2.5 (análises didáticas)

↓

AnalysisAgent (processamento) → Validação e cálculos

↓

MapAgent (renderização)    → Folium + HTML interativo

↓

Coordinator (orquestração) → Executa pipeline completo
```

## 📦 Instalação

```bash
# Criar virtual environment
python3 -m venv venv
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt

# Definir variável de ambiente (API key do Gemini)
export GEMINI_API_KEY="sua_chave_aqui"
```

## 🚀 Como usar

```bash
python3 mapa_de_arbitragem.py
```

**Output:**
- `mapa_educacional.html` - Mapa interativo com dados e análises

## 🌐 Rodar modo interativo com endpoints

Depois de gerar o mapa, suba o servidor HTTP da API:

```bash
python3 api_server.py
```

Abra:
- `http://localhost:8000`

Endpoints disponíveis:
- `/papelnaeconomiamundial/brasil`
- `/riscopais/brasil`
- `/cambio/brasil`
- `/cenariomacroeconomico/brasil`

## 📊 Dados coletados

| País | Taxa de Juros | Inflação 12m | Fonte | Lag |
|------|----------------|-------------|-------|-----|
| **Brasil** | Selic (BC) | IPCA mensal calc. | API SGS | < 1 dia |
| **EUA** | Fed Funds | CPI | Estimativa | - |
| **Japão** | Policy Rate | CPI | Fallback | - |
| **Turquia** | Policy Rate | CPI | Fallback | - |
| **México** | Reference Rate | INPC | Fallback | - |

## 🔧 Estrutura de arquivos

```
arbitrage_project/
├── coordinator.py           # Orquestrador principal
├── data_sources.py          # Adapters de dados por país
├── mapa_de_arbitragem.py    # Entrypoint
├── mapa_educacional.html    # Output (gerado)
├── requirements.txt         # Dependências
├── README.md               # Este arquivo
└── .gitignore              # Configuração git
```

## 🔄 Próximas melhorias

- [ ] Implementar FRED API com autenticação
- [ ] Adicionar adapters reais para Japão (BOJ), Turquia (CBRT), México (Banxico)
- [ ] Cache Redis (1 hora)
- [ ] Testes unitários
- [ ] CI/CD com GitHub Actions
- [ ] Dashboard com histórico
- [ ] Notificações de mudanças de policy rate

## 📝 Notas

- Dados do Brasil são **em tempo real** (Selic atualiza diariamente)
- IPCA é calculado a partir de 12 últimos meses de dados mensais (menos lag que série pura)
- Demais países ainda usam fallback/estimativas (implementar adapters reais em produção)

## 🤝 Contribuindo

Desenvolvimento em progresso. Focus: dados reais e confiáveis.
