# KwanzaFlow

**Plataforma de gestão empresarial multiempresa para pequenos negócios angolanos.**

O KwanzaFlow está a ser desenvolvido para apoiar a gestão diária de pequenos negócios em Angola, reunindo catálogo de produtos, controlo de stock, clientes, fornecedores e operações empresariais numa única plataforma.

> **Estado:** desenvolvimento activo. O backend já inclui autenticação, gestão de empresas, controlo de acesso por associação e módulos de inventário e contactos comerciais. A interface React ainda está numa fase inicial e não está totalmente integrada com a API multiempresa.

## Funcionalidades implementadas

### Utilizadores e autenticação
- Registo de utilizadores e início de sessão.
- Palavras-passe protegidas com Argon2.
- Tokens de acesso JWT.
- Validação de utilizadores activos.
- Normalização e validação de endereços de email.

### Empresas e acesso multiempresa
- Criação e listagem das empresas a que o utilizador pertence.
- Um utilizador pode estar associado a várias empresas.
- Associação inicial do criador como `owner`.
- Funções disponíveis: `owner`, `admin`, `manager`, `employee` e `accountant`.
- Verificação da associação activa e do estado da empresa antes do acesso aos recursos.
- Consultas de produtos, stock, clientes e fornecedores limitadas à empresa indicada.

### Produtos e inventário
- Criação e listagem de produtos por empresa.
- SKU único dentro de cada empresa.
- Validação de preço e quantidade.
- Registo automático do movimento de stock inicial.
- Movimentos de entrada e saída.
- Histórico de movimentos com utilizador responsável e saldo anterior/posterior.
- Bloqueio de saídas superiores ao stock disponível.
- Protecção contra eliminação de produtos com histórico de movimentos.

### Clientes e fornecedores
- Registo e listagem por empresa.
- NIF único por empresa, quando indicado.
- Nome, telefone, email, endereço e pessoa de contacto.
- Pesquisa por nome, NIF ou email.
- Filtro por estado activo.
- Paginação com limites definidos.
- Actualização e desactivação de registos.
- Controlo de permissões para criação e actualização.

## Tecnologias

| Área | Tecnologia |
|---|---|
| API | Python, FastAPI |
| ORM | SQLAlchemy 2 |
| Validação | Pydantic |
| Autenticação | PyJWT (JWT) |
| Hash de palavras-passe | pwdlib com Argon2 |
| Base de dados local | SQLite |
| Base de dados em Docker | PostgreSQL 16 |
| Migrações | Alembic |
| Testes | Pytest e HTTPX |
| Interface | React 18, TypeScript e Vite |
| Ícones | Lucide React |
| Ambiente de execução | Docker Compose |

## Estrutura principal

```text
kwanzaflow/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── routers/
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   └── db.py
│   ├── migrations/
│   │   └── versions/
│   ├── tests/
│   ├── alembic.ini
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
├── .env.example
└── README.md
```

## Requisitos

Para desenvolvimento local:
- Python 3.12 ou superior.
- Node.js 20 ou superior.
- Git.

Para executar com contentores:
- Docker Desktop ou Docker Engine.
- Docker Compose.

## Configuração local

### 1. Obter o projecto

```bash
git clone https://github.com/ortga777/kwanzaflow.git
cd kwanzaflow
```

### 2. Configurar o backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

No Windows PowerShell, a activação do ambiente virtual é:

```powershell
.venv\Scripts\Activate.ps1
```

O backend usa SQLite por omissão em desenvolvimento. A configuração pode ser feita através das variáveis de ambiente ou de um ficheiro `.env`.

### 3. Aplicar migrações e iniciar a API

A partir da pasta `backend/`:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

Endereços locais:
- API: http://localhost:8000
- Documentação interactiva: http://localhost:8000/docs
- Verificação de saúde: http://localhost:8000/health

### 4. Iniciar a interface

Noutro terminal, a partir da raiz do projecto:

```bash
cd frontend
npm install
npm run dev
```

Interface local: http://localhost:5173

> A interface actual é uma base visual inicial. A API já utiliza rotas autenticadas e organizadas por empresa; a integração completa da interface com autenticação e contexto multiempresa ainda está por concluir.

## Executar com Docker Compose

Na raiz do projecto:

```bash
cp .env.example .env
```

Edita o ficheiro `.env` e define valores privados e fortes para `POSTGRES_PASSWORD` e `SECRET_KEY`. Confirma também que `DATABASE_URL` usa a mesma palavra-passe configurada para o PostgreSQL.

Depois executa:

```bash
docker compose up --build
```

Serviços:
- API: http://localhost:8000
- Documentação: http://localhost:8000/docs
- Interface: http://localhost:5173

Para parar os serviços:

```bash
docker compose down
```

Os dados do PostgreSQL são guardados no volume Docker `postgres_data`. Não uses credenciais de exemplo num ambiente público.

## API

O prefixo actual da API é `/api/v1`.

| Método | Endpoint | Descrição |
|---|---|---|
| GET | `/health` | Estado do serviço |
| POST | `/api/v1/auth/register` | Registar utilizador |
| POST | `/api/v1/auth/login` | Iniciar sessão |
| POST | `/api/v1/organizations` | Criar empresa |
| GET | `/api/v1/organizations` | Listar empresas do utilizador |
| GET | `/api/v1/organizations/{organization_id}/products` | Listar produtos |
| POST | `/api/v1/organizations/{organization_id}/products` | Criar produto |
| DELETE | `/api/v1/organizations/{organization_id}/products/{product_id}` | Eliminar produto, quando permitido |
| POST | `/api/v1/organizations/{organization_id}/products/{product_id}/stock-movements` | Registar entrada ou saída |
| GET | `/api/v1/organizations/{organization_id}/products/{product_id}/stock-movements` | Consultar histórico de stock |
| GET/POST | `/api/v1/organizations/{organization_id}/customers` | Consultar ou criar clientes |
| PATCH | `/api/v1/organizations/{organization_id}/customers/{customer_id}` | Actualizar cliente |
| GET/POST | `/api/v1/organizations/{organization_id}/suppliers` | Consultar ou criar fornecedores |
| PATCH | `/api/v1/organizations/{organization_id}/suppliers/{supplier_id}` | Actualizar fornecedor |

As rotas protegidas exigem um token Bearer obtido no início de sessão e uma associação activa à empresa. A documentação OpenAPI em `/docs` apresenta os contratos disponíveis.

## Testes e verificações

A partir de `backend/`, com o ambiente virtual activo:

```bash
python -m pytest -q
```

Verificações adicionais:

```bash
python -m py_compile app/main.py
alembic check
git diff --check
```

Os testes cobrem autenticação, isolamento entre empresas, permissões, inventário, movimentos de stock, clientes e fornecedores.

## Roadmap

- [x] Fundação da API e configuração do projecto
- [x] Registo e autenticação de utilizadores
- [x] Gestão de empresas e associações
- [x] Autorização por empresa e função
- [x] Gestão de produtos
- [x] Movimentos e histórico de stock
- [x] Gestão de clientes
- [x] Gestão de fornecedores
- [ ] Integração da interface com autenticação e API multiempresa
- [ ] Vendas, documentos comerciais e ligação transaccional ao stock
- [ ] Despesas e gestão financeira
- [ ] Relatórios e indicadores de negócio
- [ ] Auditoria e reforço de segurança
- [ ] Preparação operacional para produção
- [ ] Planos, subscrições e gestão SaaS

## Segurança

- Define uma `SECRET_KEY` forte, privada e diferente em cada ambiente.
- Em produção, configura `ENVIRONMENT=production` e não uses a chave de desenvolvimento.
- Não publiques ficheiros `.env`, palavras-passe ou tokens.
- Usa HTTPS e configura origens CORS específicas no ambiente público.
- Mantém dependências e imagens de contentores actualizadas.
- Executa testes e revê migrações antes de cada integração.
- Não introduzas dados empresariais reais até os controlos e a operação de produção estarem devidamente validados.

## Licença

A licença do projecto será definida antes de qualquer distribuição pública.
