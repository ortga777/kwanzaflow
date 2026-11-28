# KwanzaFlow

Sistema de gestão para pequenos negócios angolanos. A primeira entrega inclui uma API funcional para produtos e saúde do serviço, mais uma interface React inicial.

## Stack
- Frontend: React + TypeScript + Vite
- Backend: FastAPI + SQLAlchemy 2
- Base de dados: PostgreSQL
- Testes: Pytest
- Ambiente local: Docker Compose

## Requisitos
- Docker Desktop com Docker Compose, ou Python 3.12+ e Node.js 20+

## Executar com Docker
1. Copie `.env.example` para `.env`.
2. Altere `POSTGRES_PASSWORD` e `SECRET_KEY` para valores fortes e privados.
3. Execute `docker compose up --build`.
4. API: http://localhost:8000
5. Documentação da API: http://localhost:8000/docs
6. Frontend: http://localhost:5173

## Executar sem Docker

### Backend
```bash
cd backend
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Por omissão, o backend usa SQLite local para facilitar o arranque. Para PostgreSQL, defina `DATABASE_URL`.

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Estado da implementação
- [x] API de verificação de saúde
- [x] CRUD básico de produtos
- [x] Validação de preço e stock
- [x] Interface inicial do dashboard
- [x] Testes básicos da API
- [ ] Autenticação e isolamento por empresa
- [ ] Vendas e itens de venda com transação de stock
- [ ] Despesas e relatórios
- [ ] Migrações Alembic e deploy

**Nota de segurança:** este é o início da implementação, não uma versão pronta para produção. Não publique credenciais, não use os valores de exemplo em produção e implemente autenticação/isolamento de dados antes de alojar dados reais.
