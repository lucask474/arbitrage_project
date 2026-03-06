# 🎯 FRED API - Quick Start Guide

## ⚡ 3 Passos para Ativar FRED

### 1️⃣ Registre (2 minutos)
```bash
# Acesse:
open https://fred.stlouisfed.org/docs/api/

# Clique em "Request API Key"
# Preencha nome, email, senha
# Confirme email
```

### 2️⃣ Copie a Chave (1 minuto)
```bash
# Vá para: https://fred.stlouisfed.org/docs/api/api_key.html
# Copie sua API Key (começa com letras/números)
```

### 3️⃣ Configure no Projeto (1 minuto)
```bash
# Opção A: Variável de Ambiente (Recomendado)
export FRED_API_KEY="sua_chave_copiada_aqui"
python3 mapa_de_arbitragem.py

# Opção B: Arquivo .env
echo "FRED_API_KEY=sua_chave_aqui" > .env
bash test_fred_adapter.sh
```

---

## ✅ Verificar Sucesso

### Teste Rápido
```bash
bash test_fred_adapter.sh
```

Você verá:
```
✓ Taxa Fed Funds: 4.33%
✓ Inflação 12m: 3.45%
✓ Confiança: 0.98
✓ Fonte: FRED (Federal Reserve Economic Data) - Oficial
```

### Teste Completo
```bash
python3 mapa_de_arbitragem.py
```

Verificar que USA mostra:
```
Fonte: FRED (Federal Reserve Economic Data) - Oficial
Confiança: 0.98  ← Mudou de 0.7!
```

---

## 📊 Dados que Você Terá

| Métrica | Antes | Depois | Atualização |
|---------|-------|--------|------------|
| Fed Funds | 4.5% (fixo) | Real (FRED) | Diária |
| Inflação 12m | 3.2% (fixo) | Real (CPI) | Mensal (~14d) |
| Confiança | 0.7 | 0.98 | N/A |
| Fonte | Estimativa | Oficial Fed | N/A |

---

## 🆘 Se der erro...

### ❌ "FRED_API_KEY não configurada"
```bash
# Verifique se setou:
echo $FRED_API_KEY

# Se vazio, execute:
export FRED_API_KEY="sua_chave_aqui"
```

### ❌ "Not Found" (erro 404)
- ❌ Chave inválida? Verifique em https://fred.stlouisfed.org/docs/api/api_key.html
- ❌ Chave expirada? Gere uma nova

### ❌ "Connection refused"
- ✅ Sem problema - vai usar estimativa automaticamente
- O app tem fallback inteligente!

---

## 📚 Documentos Relacionados

- **[FRED_IMPLEMENTATION.md](FRED_IMPLEMENTATION.md)** - Detalhes técnicos da implementação
- **[FRED_REFERENCE.md](FRED_REFERENCE.md)** - Referência de séries disponíveis
- **[API_ANALYSIS.md](API_ANALYSIS.md)** - Análise de todas as opções de APIs

---

## 🚀 Próximas APIs (After FRED)

```
FRED USA          ← ✅ AGORA
    ↓
Trading Econ (Japan + Turkey)  ← 5 minutos
    ↓
Banxico Mexico    ← 25 minutos
    ↓
100% Cobertura Real-Time 🎉
```

---

**Pronto?** Vamos a isso! 🎯
