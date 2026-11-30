# KwanzaFlow

**Plataforma de gestão empresarial multiempresa para pequenos negócios angolanos.**

O KwanzaFlow reúne ferramentas para organizar empresas, utilizadores, produtos, inventário e contactos comerciais. A plataforma está a ser construída com uma API FastAPI e uma interface React, com suporte para várias empresas por utilizador e isolamento dos dados por empresa.

> **Estado actual:** a fundação multiempresa, autenticação, gestão de produtos e interface principal integrada com a API estão implementadas. A API também disponibiliza operações de stock, clientes e fornecedores. Os módulos de vendas, despesas, relatórios e a interface dedicada a clientes, fornecedores e movimentos de stock continuam no roadmap. O projecto ainda está em desenvolvimento e não deve ser considerado pronto para produção.

## Funcionalidades

### Autenticação e utilizadores
- Registo e início de sessão.
- Palavras-passe protegidas com Argon2.
- Autenticação por tokens JWT.
- Validação de utilizadores activos.
- Sessão da interface mantida em `sessionStorage`.

### Empresas e arquitectura multiempresa
- Criar e listar empresas associadas ao utilizador.
- Associar um utilizador a várias empresas.
- Atribuir automaticamente a função `owner` ao criador da empresa.
- Funções suportadas: `owner`, `admin`, `manager`, `employee` e `accountant`.
- Verificar a associação activa e as permissões antes de aceder aos recursos.
- Isolar consultas e operações pelo identificador da empresa.

### Produtos e inventário
- Criar e listar produtos por empresa.
- Gerar automaticamente um SKU único para cada produto.
- Actualizar produtos através de `PATCH`, mantendo o SKU.
- Validar preços e quantidades.
- Registar o stock inicial como movimento de abertura.
- Registar entradas e saídas de stock através da API.
- Consultar o histórico de movimentos, incluindo o utilizador responsável e os saldos anterior e posterior.
- Impedir saídas superiores ao stock disponível.
- Impedir a eliminação de produtos com histórico de movimentos.

### Clientes e fornecedores
- Criar e listar clientes e fornecedores por empresa.
- Validar a unicidade do NIF dentro de cada empresa, quando indicado.
- Pesquisar por nome, NIF ou email.
- Filtrar por estado activo e paginar resultados.
- Actualizar e desactivar registos através da API.

### Interface web actualmente integrada
- Registo e início de sessão.
- Criação e selecção de empresas.
- Carregamento dos produtos da empresa seleccionada.
- Criação e edição de produtos.
- Painel com total de produtos, valor estimado em stock e indicador de stock baixo.
- Formatação monetária em kwanzas (`AOA`).
- Tratamento de erros de comunicação e respostas da API.

> A interface já está ligada à API para autenticação, empresas e operações principais de produtos. As operações de stock, clientes e fornecedores estão disponíveis no backend, mas ainda não têm módulos completos na interface.

## Tecnologias

| Área | Tecnologia |
|---|---|
| Backend/API | Python 3.12, FastAPI |
| ORM | SQLAlchemy 2 |
| Validação | Pydantic |
| Autenticação | JWT (PyJWT) |
| Hash de palavras-passe | pwdlib com Argon2 |
| Base de dados de desenvolvimento | SQLite |
| Base de dados para ambiente com contentores | PostgreSQL 16 |
| Migrações | Alembic |
| Testes | Pytest e HTTPX |
| Frontend | React 18, TypeScript e Vite |
| Ícones | Lucide React |
| Contentores | Docker Compose |

## Estrutura do projecto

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
│   │   └── lib/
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

Para executar os serviços definidos no Compose:
- Docker Engine ou Docker Desktop.
- Docker Compose.

## Instalação e execução local

### 1. Clonar o repositório

```bash
git clone https://github.com/ortga777/kwanzaflow.git
cd kwanzaflow
```

### 2. Preparar o backend

A partir da raiz do projecto:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

No Windows PowerShell, activa o ambiente virtual com:

```powershell
.venv\Scripts\Activate.ps1
```

Por omissão, o backend utiliza SQLite e cria a base de dados local conforme a configuração da aplicação.

### 3. Aplicar migrações e iniciar a API

Ainda dentro de `backend/`:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

Endereços locais:
- API: http://localhost:8000
- Documentação OpenAPI: http://localhost:8000/docs
- Verificação de saúde: http://localhost:8000/health

### 4. Preparar e iniciar o frontend

Noutro terminal, a partir da raiz do projecto:

```bash
cd frontend
npm install
npm run dev
```

Interface: http://localhost:5173

A interface utiliza por omissão `http://localhost:8000/api/v1` como endereço da API. Para alterar esse endereço durante a compilação, define a variável `VITE_API_URL`.

## Docker Compose

O repositório inclui uma configuração Compose para desenvolvimento com PostgreSQL, API e interface web.

Na raiz do projecto:

```bash
cp .env.example .env
```

Edita o ficheiro `.env` e define valores fortes e privados para `POSTGRES_PASSWORD` e `SECRET_KEY`. Mantém a mesma palavra-passe PostgreSQL na variável `DATABASE_URL`.

Para iniciar os serviços:

```bash
docker compose up --build
```

Serviços configurados:
- PostgreSQL: porta interna 5432.
- API: http://localhost:8000
- Documentação da API: http://localhost:8000/docs
- Interface Vite: http://localhost:5173

Para parar os serviços:

```bash
docker compose down
```

Os dados do PostgreSQL são persistidos no volume `postgres_data`. A configuração actual do Compose destina-se a desenvolvimento: o frontend utiliza o servidor de desenvolvimento Vite e as migrações da base de dados não são executadas automaticamente. Esta configuração não constitui, por si só, um processo de implantação de produção.

## API

O prefixo das rotas é `/api/v1`. As rotas protegidas exigem um token Bearer e uma associação activa à empresa correspondente.

| Método | Endpoint | Descrição |
|---|---|---|
| GET | `/health` | Estado do serviço |
| POST | `/api/v1/auth/register` | Registar utilizador |
| POST | `/api/v1/auth/login` | Iniciar sessão |
| POST | `/api/v1/organizations` | Criar empresa |
| GET | `/api/v1/organizations` | Listar empresas do utilizador |
| GET | `/api/v1/organizations/{organization_id}/products` | Listar produtos |
| POST | `/api/v1/organizations/{organization_id}/products` | Criar produto |
| PATCH | `/api/v1/organizations/{organization_id}/products/{product_id}` | Actualizar produto |
| DELETE | `/api/v1/organizations/{organization_id}/products/{product_id}` | Eliminar produto, quando permitido |
| POST | `/api/v1/organizations/{organization_id}/products/{product_id}/stock-movements` | Registar entrada ou saída de stock |
| GET | `/api/v1/organizations/{organization_id}/products/{product_id}/stock-movements` | Consultar histórico de stock |
| GET / POST | `/api/v1/organizations/{organization_id}/customers` | Listar ou criar clientes |
| PATCH | `/api/v1/organizations/{organization_id}/customers/{customer_id}` | Actualizar cliente |
| GET / POST | `/api/v1/organizations/{organization_id}/suppliers` | Listar ou criar fornecedores |
| PATCH | `/api/v1/organizations/{organization_id}/suppliers/{supplier_id}` | Actualizar fornecedor |

A documentação interactiva em `/docs` apresenta os contratos e parâmetros das rotas disponíveis.

## Testes e verificações

A partir de `backend/`, com o ambiente virtual activo:

```bash
python -m pytest -q
```

Verificações adicionais:

```bash
python -m py_compile app/main.py
alembic check
```

Na versão actualmente registada no repositório, a suite do backend passou com **67 testes aprovados** e a compilação de produção do frontend com `npm run build` foi concluída com sucesso.

Os testes cobrem autenticação, isolamento entre empresas, permissões, produtos, SKU automático, movimentos de stock, clientes e fornecedores.

## Roadmap

- [x] Fundação da API e configuração do projecto
- [x] Registo e autenticação de utilizadores
- [x] Gestão de empresas e associações multiempresa
- [x] Autorização por empresa e função
- [x] Gestão de produtos na API
- [x] Criação, listagem e edição de produtos na interface
- [x] Integração da interface com autenticação e contexto multiempresa
- [x] Movimentos e histórico de stock na API
- [x] Gestão de clientes na API
- [x] Gestão de fornecedores na API
- [ ] Interface para movimentos de stock
- [ ] Interface para clientes e fornecedores
- [ ] Vendas e documentos comerciais ligados ao stock
- [ ] Despesas e gestão financeira
- [ ] Relatórios e indicadores de negócio
- [ ] Auditoria e reforço de segurança
- [ ] Preparação operacional e implantação de produção
- [ ] Planos, subscrições e gestão SaaS

## Segurança

- Define uma `SECRET_KEY` forte, privada e diferente em cada ambiente.
- Em produção, configura `ENVIRONMENT=production`; a aplicação rejeita a chave de desenvolvimento ou uma chave com menos de 32 caracteres.
- Não publiques ficheiros `.env`, palavras-passe ou tokens.
- Configura origens CORS específicas para cada ambiente.
- Utiliza HTTPS em ambientes públicos.
- Mantém dependências e imagens de contentores actualizadas.
- Executa os testes e revê as migrações antes de integrar alterações.
- Não introduzas dados empresariais reais até os controlos, backups, monitorização e operação de produção estarem devidamente validados.

## Licença

A licença do projecto será definida antes de qualquer distribuição pública.
