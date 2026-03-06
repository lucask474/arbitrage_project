# Deploy Mínimo: VPS + Docker + GitHub Backup

## Objetivo
Deploy educacional em VPS barato (R$30-50/mês) com:
- Containerização Docker
- Cache local + snapshot backup automático
- Health check + logging
- Zero falha nas APIs (modo offline)

---

## Opção 1: Deploy Rápido (5 min)

### Pré-requisitos
- VPS Linux (Ubuntu 22.04 LTS)
- Docker + Docker Compose instalados
- Git + GitHub Deploy Key (para backup automático)

### Passos

**1. SSH e prepare VPS**
```bash
ssh root@<seu-ip-vps>

# Update sistema
apt update && apt upgrade -y

# Install Docker
apt install -y docker.io docker-compose git curl

# Add user ao grupo docker (se não for root)
usermod -aG docker $USER
newgrp docker
```

**2. Clone repositório**
```bash
cd /opt
git clone https://github.com/seu-repo/arbitrage_project.git
cd arbitrage_project

# Criar .env com secrets (NUNCA commitar!)
cat > .env << 'EOF'
GEMINI_API_KEY=sk-proj-seu-key-aqui
FRED_API_KEY=sua-chave-aqui
PORT=8000
EOF

chmod 600 .env
```

**3. Build e start**
```bash
docker-compose build
docker-compose up -d

# Verificar status
docker-compose logs -f web
# Pressione Ctrl+C para sair

# Health check
curl http://127.0.0.1:8000/health
```

**4. Setup backup automático (cron)**
```bash
# Gerar SSH key para GitHub (sem passphrase para cron)
ssh-keygen -t ed25519 -N "" -f /root/.ssh/id_deploy

# Adicionar pub key ao GitHub:
# Settings > Deploy keys > Add deploy key
# Cole conteúdo de: cat /root/.ssh/id_deploy.pub

# Testar SSH connection
ssh -i /root/.ssh/id_deploy git@github.com

# Configure cron para rodar backup 2x diárias (02:00 e 14:00)
crontab -e
# Adicione:
# 0 2 * * * cd /opt/arbitrage_project && bash backup_snapshots.sh >> logs/backup.log 2>&1
# 0 14 * * * cd /opt/arbitrage_project && bash backup_snapshots.sh >> logs/backup.log 2>&1
```

**5. HTTPS com Nginx + Let's Encrypt (recomendado)**
```bash
apt install -y nginx certbot python3-certbot-nginx

# Criar vhost
cat > /etc/nginx/sites-available/seu-dominio.com << 'EOF'
server {
    listen 80;
    server_name seu-dominio.com;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
    }
}
EOF

# Enable site
ln -s /etc/nginx/sites-available/seu-dominio.com /etc/nginx/sites-enabled/
nginx -t
systemctl restart nginx

# SSL automático
certbot --nginx -d seu-dominio.com

# Renovação automática
systemctl enable certbot.timer
```

**6. Verificar tudo**
```bash
# Health check
curl https://seu-dominio.com/health

# Ver logs
docker-compose logs web

# Snapshot backup log
tail -50 logs/backup.log
```

---

## Opção 2: Deploy via GitHub Actions CI/CD (opcional)

Crie `.github/workflows/deploy.yml` no repo:
```yaml
name: Deploy to VPS

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Build Docker image
        run: docker build -t arbitrage:latest .
      
      - name: Deploy to VPS
        env:
          DEPLOY_KEY: ${{ secrets.DEPLOY_KEY }}
          VPS_HOST: ${{ secrets.VPS_HOST }}
        run: |
          mkdir -p ~/.ssh
          echo "$DEPLOY_KEY" > ~/.ssh/id_deploy
          chmod 600 ~/.ssh/id_deploy
          ssh -i ~/.ssh/id_deploy -o StrictHostKeyChecking=no root@$VPS_HOST << 'ENDSSH'
            cd /opt/arbitrage_project
            git pull origin main
            docker-compose pull
            docker-compose up -d
          ENDSSH
```

---

## Monitoramento em Produção

### Logs
```bash
# API logs
docker-compose logs -f web

# Backup logs
tail -f logs/backup.log

# Nginx logs
tail -f /var/log/nginx/access.log
```

### Health
```bash
# Verificar health a cada 5 min via cron
crontab -e
# */5 * * * * curl -s https://seu-dominio.com/health || mail -s "ALERTA: App down" admin@seu-dominio.com
```

### Atualizar código
```bash
# Pull novo código
cd /opt/arbitrage_project
git pull origin main

# Regenerar mapa (se dados mudaram)
docker-compose exec web python3 mapa_de_arbitragem.py

# Reiniciar container
docker-compose restart web
```

---

## Troubleshooting

**Container não sobe?**
```bash
docker-compose logs web
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

**Snapshots não salvando?**
```bash
ls -la data/macro_snapshots.json
docker-compose exec web cat logs/api.log | tail -20
```

**FRED/BC API offline?**
```bash
# App deve entrar em modo fallback automático
curl https://seu-dominio.com/cenariomacroeconomico/brasil | jq .metricas
# Verificar se "confidence" < 0.7 (modo offline ativo)
```

**Backup cron não rodando?**
```bash
# Testar manualmente
bash /opt/arbitrage_project/backup_snapshots.sh

# Ver cron log
grep CRON /var/log/syslog | tail -20

# Verificar permissões SSH
ssh -i /root/.ssh/id_deploy git@github.com
```

---

## Custos (estimado)

| Item | Custo |
|------|-------|
| VPS (1 core, 512MB, 10GB SSD) | R$ 30-50/mês |
| Domínio (.com) | R$ 40-60/ano |
| SSL (Let's Encrypt) | **Grátis** |
| GitHub Free | **Grátis** |
| **TOTAL** | **R$ 30-50/mês** |

---

## Próximos Passos Opcionais

1. **Escalar para N cores** (se >50 req/seg)
   - Aumentar workers Gunicorn: `-w 8` (Dockerfile)
   - Aumentar RAM do VPS

2. **Redis cache** (se cache local insuficiente)
   - Adicionar serviço Redis em docker-compose.yml
   - Migrar snapshots/news para Redis

3. **Monitoring profissional**
   - Datadog, New Relic, ou Grafana + Prometheus
   - Alertas automáticos de downtime

4. **CDN para HTML** (se múltiplos países)
   - Cloudflare front-end (grátis)
   - Distribuir mapas gerados por região

---

## Suporte

Para issues, abra uma issue no GitHub ou contacte o time de dev.
