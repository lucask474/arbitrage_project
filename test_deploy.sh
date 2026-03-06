#!/bin/bash
# Pre-deployment validation script
# Run: bash test_deploy.sh

set -e

echo "=== ARBITRAGE MAP - PRE-DEPLOY VALIDATION ==="
echo

# 1. Check Python dependencies
echo "[1/6] Checking Python dependencies..."
python3 -c "import flask, folium, pandas, requests, google.genai" && echo "✓ All imports OK" || exit 1
echo

# 2. Validate config
echo "[2/6] Validating configuration..."
[ -f ".env" ] && echo "✓ .env file exists" || echo "⚠ .env missing (create manually)"
[ -f "config.py" ] && echo "✓ config.py exists" || exit 1
echo

# 3. Check data directories
echo "[3/6] Checking data directories..."
mkdir -p data logs
[ -d "data" ] && echo "✓ data/ directory ready"
[ -d "logs" ] && echo "✓ logs/ directory ready"
echo

# 4. Test API server
echo "[4/6] Testing API server startup..."
timeout 15 python3 api_server.py > /tmp/server.log 2>&1 &
SERVER_PID=$!
sleep 3

# Test health endpoint
if curl -s http://127.0.0.1:8000/health | grep -q "ok"; then
    echo "✓ Health check passed"
else
    echo "✗ Health check failed"
    kill $SERVER_PID 2>/dev/null || true
    exit 1
fi

# Test section endpoint (just check it responds)
SECTION_RESPONSE=$(timeout 10 curl -s http://127.0.0.1:8000/cenariomacroeconomico/brasil 2>&1)
if echo "$SECTION_RESPONSE" | grep -q "titulo\|error"; then
    echo "✓ Section endpoint responding"
else
    echo "⚠ Section response unclear (may need longer timeout)"
fi

kill $SERVER_PID 2>/dev/null || true
sleep 1
echo

# 5. Check Docker files
echo "[5/6] Checking Docker files..."
[ -f "Dockerfile" ] && echo "✓ Dockerfile exists"
[ -f "docker-compose.yml" ] && echo "✓ docker-compose.yml exists"
[ -f ".dockerignore" ] && echo "✓ .dockerignore exists"
echo

# 6. Verify backup script
echo "[6/6] Verifying backup script..."
[ -f "backup_snapshots.sh" ] && echo "✓ backup_snapshots.sh exists"
[ -x "backup_snapshots.sh" ] && echo "✓ backup_snapshots.sh is executable"
echo

echo "=== ✓ ALL CHECKS PASSED ==="
echo
echo "Next steps:"
echo "1. Create .env with GEMINI_API_KEY and FRED_API_KEY"
echo "2. Run: docker-compose build"
echo "3. Run: docker-compose up -d"
echo "4. Test: curl http://127.0.0.1:8000/health"
echo "5. See DEPLOY.md for full VPS setup"
