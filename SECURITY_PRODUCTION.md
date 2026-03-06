# 🔐 Guia de Boas Práticas de Segurança para Produção

**Para:** Time de Operações / VPS Manager  
**Aplicação:** Mapa Educacional de Arbitragem  
**Última Atualização:** 6 de março de 2026

---

## 1. Configuração Segura em Produção

### 1.1 Variáveis de Ambiente

```bash
# .env (NUNCA commitar!)
# Fazer backup seguro em local separado (password manager, vault)

FRED_API_KEY=<sua_chave_nova_aqui>
GEMINI_API_KEY=<sua_chave_aqui>
PORT=8000
FLASK_ENV=production
```

**Permissões Seguras:**
```bash
chmod 600 .env          # Apenas owner pode ler
chown app:app .env      # Propriedade do usuário da aplicação
```

---

### 1.2 Docker Security

```yaml
# docker-compose.yml - Melhorias de segurança

services:
  web:
    image: arbitrage-map:latest
    
    # Rodar como usuário não-root (Python image já faz isso)
    user: "1000:1000"
    
    # Limitar recursos
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 512M
        reservations:
          cpus: '0.5'
          memory: 256M
    
    # Volumes read-only quando possível
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
      - ./mapa_educacional.html:/app/mapa_educacional.html:ro
    
    # Healthcheck (monitoramento)
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 5s
    
    # Restart automático
    restart: unless-stopped
```

---

### 1.3 Nginx Reverse Proxy (SSL/TLS)

```nginx
# /etc/nginx/sites-available/arbitrage-map

upstream arbitrage_app {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name seu-dominio.com;
    
    # Redirecionar HTTP para HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name seu-dominio.com;

    # SSL Certificates (Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/seu-dominio.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/seu-dominio.com/privkey.pem;

    # Security Headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline' cdn.jsdelivr.net; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:" always;

    # Rate Limiting
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;
    limit_req /cenariomacroeconomico/ zone=api_limit burst=20 nodelay;

    # Proxy settings
    proxy_pass http://arbitrage_app;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header Connection "upgrade";
    
    # Timeouts
    proxy_connect_timeout 10s;
    proxy_send_timeout 30s;
    proxy_read_timeout 30s;

    # Logging
    access_log /var/log/nginx/arbitrage_access.log;
    error_log /var/log/nginx/arbitrage_error.log;
}
```

**Ativar Nginx:**
```bash
sudo ln -s /etc/nginx/sites-available/arbitrage-map /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

## 2. Monitoramento & Alertas

### 2.1 Health Check Automático

```bash
# /etc/cron.d/arbitrage-health-check
*/5 * * * * root curl -f https://seu-dominio.com/health >/dev/null 2>&1 || echo "Health check failed at $(date)" | mail -s "Arbitrage Map Down" admin@email.com
```

### 2.2 Monitorar Logs

```bash
# Tail logs em tempo real
docker compose logs -f web

# Verificar erros dos últimos 10 minutos
docker compose exec web tail -f logs/api.log | grep -i error

# Monitorar rate limiting (429 responses)
docker compose exec web grep " 429 " logs/access.log
```

### 2.3 Alertas de Segurança

```bash
# /usr/local/bin/security-check.sh
#!/bin/bash

# Verificar se há muitas requisições bloqueadas
BLOCKED=$(grep " 400 " /var/lib/docker/containers/*/logs.log 2>/dev/null | wc -l)
if [ $BLOCKED -gt 100 ]; then
    echo "⚠️  Muitas requisições bloqueadas (validação falhou)" | mail -s "Security Alert" admin@email.com
fi

# Verificar se .env foi modificado
if [ -f /root/.env-checksum ]; then
    sha256sum /opt/arbitrage_project/.env | diff - /root/.env-checksum || \
    echo "⚠️  .env foi modificado!" | mail -s "Security Alert" admin@email.com
else
    sha256sum /opt/arbitrage_project/.env > /root/.env-checksum
fi
```

---

## 3. Backup & Recuperação

### 3.1 Backup Automatizado (Git)

```bash
# /opt/arbitrage_project/backup_snapshots.sh
# (já incluído no projeto, executar via cron)

# Adicionar ao crontab:
0 2 * * * cd /opt/arbitrage_project && bash backup_snapshots.sh >> logs/backup.log 2>&1
```

### 3.2 Backup de Configurações

```bash
#!/bin/bash
# /usr/local/bin/backup-config.sh

BACKUP_DIR="/backups/arbitrage"
mkdir -p $BACKUP_DIR

# Backup de .env (encriptado)
gpg --symmetric --cipher-algo AES256 /opt/arbitrage_project/.env \
    -o $BACKUP_DIR/.env.gpg

# Backup do docker-compose
cp /opt/arbitrage_project/docker-compose.yml $BACKUP_DIR/

# Backup de dados
tar -czf $BACKUP_DIR/data-$(date +%Y%m%d).tar.gz \
    /opt/arbitrage_project/data/

# Manter apenas últimos 30 dias
find $BACKUP_DIR -mtime +30 -delete

echo "✓ Backup completo em $BACKUP_DIR"
```

**Adicionar ao crontab:**
```bash
# Backup diário às 3am
0 3 * * * /usr/local/bin/backup-config.sh
```

---

## 4. Incidentes de Segurança

### Se a Chave FRED for Comprometida:

```bash
# 1. Revogar chave antiga
# Link: https://fred.stlouisfed.org/docs/api/key

# 2. Gerar nova chave
# Copiar para .env e fazer deploy:
nano /opt/arbitrage_project/.env
FRED_API_KEY=<nova_chave>

# 3. Redeployar
cd /opt/arbitrage_project
docker compose down
docker compose up -d

# 4. Verificar se está funcionando
curl https://seu-dominio.com/health
```

### Se Houver Muitos Erros 400 (Tentativas de Ataque):

```bash
# 1. Identificar IPs suspeitos
grep " 400 " /opt/arbitrage_project/logs/access.log | awk '{print $1}' | sort | uniq -c | sort -rn

# 2. Bloquear IPs no Nginx (firewall)
sudo ufw insert 1 deny from <IP-SUSPEITO>

# 3. Aumentar rate limiting temporariamente
# Editar docker-compose.yml:
environment:
  - RATE_LIMIT_STRICT=true  # Reduz para 5 req/min

# 4. Redeployar
docker compose down && docker compose up -d
```

---

## 5. Rotina de Manutenção Segura

### Semanal
```bash
# Verificar atualizações de segurança
sudo apt update && sudo apt list --upgradable | grep -i security

# Revisar logs de erro
docker compose logs web | grep ERROR | tail -20
```

### Mensal
```bash
# Renovar certificados SSL (automático com certbot)
sudo certbot renew

# Atualizar imagem Docker
docker pull python:3.11-slim
docker compose build --no-cache
docker compose down && docker compose up -d

# Verificar integridade de dados
cd /opt/arbitrage_project
git status
ls -la data/ logs/
```

### Trimestral
```bash
# Teste de recuperação de backup
# Simular restauração em VM separada
cd /backups/arbitrage
gpg --decrypt .env.gpg > /tmp/.env.test

# Verificar git history (sem secrets)
git log --oneline | head -20
git grep "API_KEY" HEAD~5..HEAD  # Não deve retornar nada
```

---

## 6. Checklist Pré-Deploy Seguro

- [ ] Chave FRED foi regenerada (antiga revogada)
- [ ] `.env` preenchido com chaves reais (NÃO commitar!)
- [ ] `.env` tem permissões 600 (chmod 600 .env)
- [ ] Certificado SSL válido em Nginx
- [ ] HSTS headers configurados em Nginx
- [ ] Rate limiting habilitado em Nginx
- [ ] Backup automático configurado (cron)
- [ ] Monitoramento de health check ativo
- [ ] Logs de acesso/erro redirecionados
- [ ] Docker containers rodando com usuário não-root
- [ ] Firewall/WAF habilitado
- [ ] Teste de recuperação de backup OK
- [ ] Script `check_security.sh` passou (8/8)

---

## 7. Referências & Recursos

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Docker Security Best Practices](https://docs.docker.com/engine/security/)
- [Nginx SSL Configuration](https://nginx.org/en/docs/http/ngx_http_ssl_module.html)
- [Let's Encrypt](https://letsencrypt.org/)
- [CertBot](https://certbot.eff.org/)
- [SECURITY_AUDIT.md](SECURITY_AUDIT.md) - Auditoria completa
- [DEPLOY.md](DEPLOY.md) - Guia de deployment

---

**Última Revisão:** 6 de março de 2026  
**Próxima Revisão:** 6 de junho de 2026 (trimestral)
