# PetHope
Projeto Anual de POAS e PDSI

## Equipe do Projeto: 
- Amanda Alves de Souza
- Fernanda Erika Brito da Silva
- Maria Cristiani Gomes Oliveira
- Priscylla Beatriz Alves de Araújo

## Descrição do Tema:
O PetHope é um sistema focado em ajudar ONGs de proteção de animais e protetores independentes que necessitam de ferramentas eficientes e organizadas para o gerenciamento de suas atividades, oferencendo uma experiência moderna, rápida e intuitiva para os usuários.

## Tecnologias:
- **Backend:** FastAPI (Python)
- **Frontend:** VueJS

## Como rodar o projeto:

**Backend (FastAPI)**
```bash
cd backend
pip install -r requirements.txt
cd ..
uvicorn backend.main:app --reload --port 8000
```
API disponível em `http://localhost:8000` (documentação automática em `/docs`).

**Frontend (Vue.js)**
```bash
cd frontend
npm install
npm run dev
```
Aplicação disponível em `http://localhost:5173`.

## Usando o Alembic:

```bash
pip install alembic
alembic init alembic
```

**1. Depois de alterar backend/models.py, gerar a migração:**
```bash
alembic revision --autogenerate -m "descricao da mudanca"
```

**2. Aplicar as migrações pendentes no banco:**
```bash
alembic upgrade head
```

**3. Subir a API:**
```bash
uvicorn backend.main:app --reload --port 8000
```

## Arquitetura em camadas (backend):

O backend segue uma arquitetura em 4 camadas. Cada camada só conversa com a de baixo:

```
routers/       Camada de apresentação (HTTP): recebe a requisição, chama o serviço e devolve a resposta
   |
servicos/      Camada de regras de negócio: validações, permissões, fluxos (ex.: aprovar adoção)
   |
repositorios/  Camada de acesso a dados: todas as consultas (select, add, commit, delete)
   |
models.py      Camada de modelos e banco: tabelas (SQLModel), schemas.py e database.py
```

- `backend/routers/`: um `APIRouter` por assunto (usuários, autenticação, ONGs, animais, adoções, voluntariado e doações).
- `backend/servicos/`: classes `*Servico` com as regras de negócio, mais o salvamento de imagens (`armazenamento.py`) e o pagamento simulado (`pagamento.py`). Não conhecem HTTP nem SQL.
- `backend/repositorios/`: classes `*Repositorio`, as únicas que falam com o banco.
- `backend/excecoes.py`: erros de negócio lançados pelos serviços e convertidos em respostas HTTP no `main.py`.
- `backend/dependencias.py`: autenticação (JWT) e montagem dos serviços e repositórios por injeção de dependência.
- `backend/auth.py`: criação e validação do token JWT.

## Endpoints:
```markdown
| Método | Endpoint                     | Descrição                           |
|--------|------------------------------|-------------------------------------|
| POST   | /api/users                   | Cadastrar usuário                   |
| POST   | /api/auth/login              | Login de usuário                    |
| POST   | /api/auth/logout             | Logout                              |
| GET    | /api/auth/me                 | Sessão atual (usuário ou ONG)       |
| POST   | /api/ongs                    | Cadastrar ONG                       |
| POST   | /api/ongs/login              | Login de ONG                        |
| POST   | /api/animals                 | Cadastrar animal (ONG autenticada)  |
| GET    | /api/animals                 | Listar animais (filtros opcionais)  |
| GET    | /api/animals/{id}            | Detalhes do animal                  |
| PUT    | /api/animals/{id}            | Editar animal (dono)                |
| DELETE | /api/animals/{id}            | Excluir animal (dono)               |
| POST   | /api/animals/{id}/adopt      | Solicitar adoção                    |
| GET    | /api/adoptions/mine          | Minhas solicitações (usuário)       |
| GET    | /api/adoptions/requests      | Solicitações recebidas (ONG)        |
| POST   | /api/adoptions/{id}/approve  | Aprovar solicitação                 |
| POST   | /api/adoptions/{id}/reject   | Recusar solicitação                 |
```

## Documento V1:
https://docs.google.com/document/d/1RB4fP2UmctnbEGBAA-88CDeRxlwhdnB0u1H9pY4OUws/edit?usp=sharing

## Cronograma do Projeto dividido por Requisitos Funcionais:

### Cadastrar Usuário 
- Backend (21/04/26 - 26/05/26)
- Frontend (05/06/26 - 09/06/26)
  
### Cadastrar ONG
- Backend (24/05/26 - 28/05/26)
- Frontend (05/06/26 - 09/06/26)

### Cadastrar Animais 
- Backend (14/06/26 - 27/06/26)
- Frontend (21/06/26 - 27/06/26)

### Gerenciar Adoções
- Backend (28/06/26 - 11/07/26)
- Frontend (05/07/26 - 11/07/26)

### Gerenciar Doações
- Backend (12/07/26 - 25/07/26)
- Frontend (19/07/26 - 25/07/26)

### Implementar busca e filtros
- Backend (26/07/26 - 08/08/26)
- Frontend (02/08/26 - 08/08/26)

### Validação de Formulários
- Backend (09/08/26 - 22/08/26)
- Frontend (16/08/26 - 22/08/26)

### Integração entre telas
- Backend (23/08/26 - 05/09/26)
- Frontend (30/08/26 - 05/09/26)

### Integração completa com backend
- Backend (06/09/26 - 19/09/26)
- Frontend (13/09/26 - 19/09/26)

### Testes funcionais e correção de bugs
- Backend (20/09/26 - 03/10/26)
- Frontend (27/09/26 - 03/10/26)
