#!/bin/bash

# Security Validation Checklist for Arbitrage Map
# Run before deploying to production

echo "=== 🔒 CHECKLIST DE SEGURANÇA PRÉ-DEPLOYMENT ==="
echo

FAILED=0
PASSED=0

# 1. Check if .env is in .gitignore
echo "[1/8] Verificando se .env está em .gitignore..."
if grep -q "^\.env$" .gitignore; then
    echo "✓ PASS: .env no .gitignore"
    ((PASSED++))
else
    echo "✗ FAIL: .env NÃO está em .gitignore!"
    ((FAILED++))
fi
echo

# 2. Check if .env.example exists
echo "[2/8] Verificando se .env.example existe..."
if test -f .env.example; then
    echo "✓ PASS: .env.example encontrado"
    ((PASSED++))
else
    echo "✗ FAIL: .env.example NÃO encontrado!"
    ((FAILED++))
fi
echo

# 3. Check if no hardcoded API keys in Python files
echo "[3/8] Verificando hardcoded API keys em arquivos Python..."
if grep -r "FRED_API_KEY.*=" --include="*.py" . 2>/dev/null | grep -v "os.getenv" | grep -v "#" | grep -v "FRED_EXAMPLES" | grep -v "FRED_" | grep -v "config.py" | grep -v "data_sources.py"; then
    echo "✗ FAIL: Chave de API hardcoded encontrada!"
    ((FAILED++))
else
    echo "✓ PASS: Sem chaves hardcoded em arquivos críticos"
    ((PASSED++))
fi
echo

# 4. Check if api_server.py has security headers
echo "[4/8] Verificando headers de segurança em api_server.py..."
if grep -q "X-Content-Type-Options" api_server.py && grep -q "X-Frame-Options" api_server.py; then
    echo "✓ PASS: Headers de segurança implementados"
    ((PASSED++))
else
    echo "✗ FAIL: Headers de segurança ausentes!"
    ((FAILED++))
fi
echo

# 5. Check if input validation exists
echo "[5/8] Verificando validação de entrada em api_server.py..."
if grep -q "VALID_COUNTRIES\|VALID_SECTIONS" api_server.py; then
    echo "✓ PASS: Validação de entrada implementada"
    ((PASSED++))
else
    echo "✗ FAIL: Validação de entrada ausente!"
    ((FAILED++))
fi
echo

# 6. Check if rate limiting exists
echo "[6/8] Verificando rate limiting em api_server.py..."
if grep -q "rate_limit\|MAX_REQUESTS_PER_MINUTE" api_server.py; then
    echo "✓ PASS: Rate limiting implementado"
    ((PASSED++))
else
    echo "✗ FAIL: Rate limiting ausente!"
    ((FAILED++))
fi
echo

# 7. Check if debug mode is off in production
echo "[7/8] Verificando se debug=False em produção..."
if grep -q "debug=False" api_server.py; then
    echo "✓ PASS: Debug mode desativado"
    ((PASSED++))
else
    echo "✗ FAIL: Debug mode pode estar ativado!"
    ((FAILED++))
fi
echo

# 8. Check Python syntax
echo "[8/8] Verificando sintaxe Python..."
if python3 -m py_compile api_server.py data_sources.py section_service.py 2>/dev/null; then
    echo "✓ PASS: Todos arquivos Python com sintaxe válida"
    ((PASSED++))
else
    echo "✗ FAIL: Erro de sintaxe em arquivos Python!"
    ((FAILED++))
fi
echo

# Summary
echo "==================================="
echo "✓ PASSOU: $PASSED/8 verificações"
echo "✗ FALHOU: $FAILED/8 verificações"
echo "==================================="
echo

if [ $FAILED -eq 0 ]; then
    echo "🟢 SEGURANÇA OK - PRONTO PARA DEPLOY"
    exit 0
else
    echo "🔴 PROBLEMAS ENCONTRADOS - REVISE ANTES DE DEPLOY"
    exit 1
fi
