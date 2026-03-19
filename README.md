# RADIUS AAA Sistemi — NAC Projesi

FreeRADIUS + PostgreSQL + Redis + FastAPI tabanlı Network Access Control sistemi.

## Kurulum
```bash
cp .env.example .env
sudo docker compose up -d
```

## Test
```bash
# Auth testi
sudo docker exec radius-freeradius radtest testuser sifre123 localhost 0 testing123

# API
curl http://localhost:8000/health
```
