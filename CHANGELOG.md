# Arbitrage Project

Versão: 0.1.0  
Data de atualização: 05/03/2026

## Estrutura do Projeto

```
.
├── mapa_de_arbitragem.py       # Entrypoint - Executa o pipeline
├── coordinator.py              # Orquestrador multiagente
├── data_sources.py             # Adapters de dados por país
├── config.py                   # Configurações centralizadas
├── requirements.txt            # Dependências Python
├── README.md                   # Documentação principal
├── CHANGELOG.md                # Este arquivo
├── .gitignore                  # Configuração git
└── mapa_educacional.html       # Output (gerado dinamicamente)
```

## Changelog

### v0.1.0 (05/03/2026) - MVP Multiagente
✅ Implementado
- [x] Arquitetura multiagente com 4 agentes especializados
- [x] BrazilDataAdapter com dados reais do Banco Central
- [x] Cálculo de IPCA 12m a partir de série mensal
- [x] NarrativeAgent gerando análises didáticas com Gemini
- [x] Renderização de mapa interativo com Folium
- [x] Fallback adapters para demais países
- [x] Tratamento robusto de erros
- [x] Limpeza de código e arquivos obsoletos
- [x] Documentação README + CHANGELOG
- [x] .gitignore e requirements.txt

🔄 Em andamento
- [ ] FRED API com autenticação
- [ ] Implementar adapters reais (BOJ, CBRT, Banxico)
- [ ] Cache Redis

### Próximas versões
- [ ] v0.2.0 - APIs reais para todos os países
- [ ] v0.3.0 - Cache + performance
- [ ] v0.4.0 - Dashboard com histórico
- [ ] v1.0.0 - Produção pronta
