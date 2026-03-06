# Setup FRED API para EUA

## 1. Registrar na FRED API

1. Acesse https://fred.stlouisfed.org/docs/api/
2. Clique em "Create Account" (canto superior direito)
3. Preencha os dados (nome, email, senha)
4. Confirme o email
5. Vá para https://fred.stlouisfed.org/docs/api/api_key.html
6. Copie sua API Key

## 2. Configurar a Chave

Existem 3 formas:

### Opção A: Variável de Ambiente (Recomendado)
```bash
export FRED_API_KEY="sua_chave_aqui"
python3 mapa_de_arbitragem.py
```

### Opção B: Arquivo .env (Produção)
Crie um arquivo `.env` na raiz do projeto:
```
FRED_API_KEY=sua_chave_aqui
```

Depois execute:
```bash
set -a
source .env
set +a
python3 mapa_de_arbitragem.py
```

### Opção C: Hardcode em config.py (NÃO recomendado)
Edit [config.py](config.py#L8):
```python
FRED_API_KEY = "sua_chave_aqui"
```

## 3. Testar a Integração

```bash
# Com a chave configurada na env var:
export FRED_API_KEY="sua_chave_aqui"

# Teste direto:
python3 -c "
from data_sources import DataSourceAgent
agent = DataSourceAgent()
usa = agent.adapters['USA'].fetch()
print(f'✓ Fed Funds: {usa.interest_rate}%')
print(f'✓ Inflação 12m: {usa.inflation_12m}%')
print(f'✓ Confiança: {usa.confidence}')
print(f'✓ Fonte: {usa.source}')
"

# Ou rode o pipeline completo:
python3 mapa_de_arbitragem.py
```

## 4. Dados que o FRED Fornecerá

Quando configurado, você terá:
- **Fed Funds Rate:** Atualizado diariamente durante dias úteis
- **CPI (Inflação 12m):** Calculado de forma oficial

### Diferença Antes vs Depois:

**ANTES (Estimativa):**
```
Taxa: 4.5%, Inflação: 3.2%, Confiança: 0.7
Fonte: Estimativa (FRED indisponível - configure FRED_API_KEY)
```

**DEPOIS (FRED Real):**
```
Taxa: 4.33%, Inflação: 3.45%, Confiança: 0.98
Fonte: FRED (Federal Reserve Economic Data) - Oficial
```

## 5. Troubleshooting

### Erro: "API key não configurada"
```bash
# Verifique se a variável está setada:
echo $FRED_API_KEY

# Se vazio, execute:
export FRED_API_KEY="sua_chave_aqui"
```

### Erro: "Not Found" (API key inválida)
- Verifique se copiou corretamente a chave
- Tente regenerar em https://fred.stlouisfed.org/docs/api/api_key.html

### Erro: "Rate Limit Exceeded"
- FRED permite ~120 requisições/minuto
- O app só faz 1 requisição por execução, então não será problema

## 6. Próximos Passos

Após configurar FRED, o próximo passo será:
- [ ] Implementar Trading Economics para Japão + Turquia
- [ ] Implementar Banxico API para México

Veja [API_ANALYSIS.md](API_ANALYSIS.md) para detalhes.
