# Transferência de Conhecimento (KT) — Backend (v1.1)

## 1. Arquitetura e Estrutura de Pastas

O backend é uma API REST desenvolvida em **C# (.NET 8.0)** utilizando **Entity Framework Core** com banco de dados **PostgreSQL** (Supabase/Docker), autenticação via **JWT Bearer**, integração com a API **Google Gemini** e empacotamento em **Docker** para hospedagem no **Render**.

```text
pi2-2026-2-equipe-2/
├── ChatbotBackend/
│   ├── Controllers/               # Camada de entrada HTTP (rotas REST, validação e status codes)
│   │   ├── AuthController.cs      # Autenticação e emissão de token JWT
│   │   ├── ChatbotController.cs   # Atendimento, sessões, histórico e integração com IA
│   │   └── ClientesController.cs  # Cadastro e consulta de clientes via DTOs
│   ├── Data/
│   │   └── AppDbContext.cs        # Contexto do Entity Framework Core e mapeamento das tabelas
│   ├── DTOs/                      # Objetos de transferência de dados (Request/Response)
│   ├── Migrations/                # Histórico de migrações do banco PostgreSQL
│   ├── Models/                    # Entidades do domínio (Administrador, Cliente, SessaoAtendimento, HistoricoMensagem)
│   ├── Repositories/              # Camada de acesso a dados (padrão Repository)
│   │   ├── AdministradorRepository.cs
│   │   ├── ClienteRepository.cs
│   │   ├── MensagemRepository.cs
│   │   └── SessaoRepository.cs
│   ├── Services/                  # Regras de negócio e comunicação externa
│   │   ├── ClienteService.cs
│   │   ├── GeminiService.cs
│   │   └── SessaoService.cs
│   ├── DbInitializer.cs           # Seed do administrador padrão com hash seguro
│   ├── SeedData.cs                # Seed de clientes e mensagens sintéticas para demonstração
│   ├── Program.cs                 # Injeção de dependência, JWT, CORS, Swagger e auto-migrate
│   ├── ChatbotBackend.http        # Coleção de requisições HTTP para testes locais no VS Code
│   └── Dockerfile                 # Imagem multi-stage para deploy em produção
├── docs/
│   └── kt/
│       └── backend.md             # Este documento de transferência de conhecimento
└── frontend/                      # Aplicação cliente
```

---

## 2. Onde Está Cada Regra de Negócio no Código

- **Especificação funcional geral:** `ChatbotBackend/regrasDeNegocio.md` documenta as regras conceituais do domínio.
- **Autenticação e controle de acesso (RBAC):** `Controllers/AuthController.cs` verifica o e-mail e valida a senha criptografada (`PasswordHasher<Administrador>`) para emitir um token JWT com expiração de 2 horas e claim `Role = "ADMIN"`. Rotas destrutivas (`DELETE /api/Chatbot/sessoes/{id}` e `DELETE /api/Chatbot/mensagens/{id}`) exigem `[Authorize(Roles = "ADMIN")]` em `Controllers/ChatbotController.cs`.
- **Comunicação com a IA Generativa (Gemini):** `Services/GeminiService.cs` monta o payload JSON, envia requisições `POST` para a API Generative Language (`gemini-3.8-flash`), trata falhas de comunicação/cota e extrai o texto gerado para o endpoint `POST /api/Chatbot/enviar`.
- **Gestão de Clientes e Prevenção de Duplicidade:** `Services/ClienteService.cs` e `Controllers/ClientesController.cs` validam a unicidade do `TelefoneWhatsapp` antes de persistir novos registros no banco.
- **Gestão de Sessões e Histórico de Mensagens:** `Services/SessaoService.cs` controla a abertura de atendimentos (`Status = "EM_ANDAMENTO"`), atualização de status (ex.: `FINALIZADA`), vínculo de mensagens à sessão e consulta cronológica do histórico.
- **Migração Automática e Carga Inicial (Seed):** `Program.cs` executa `context.Database.Migrate()` na inicialização da API, seguido de `DbInitializer.Initialize(context)` (criação do administrador padrão) e `SeedData.Initialize(context)` (inserção de dados sintéticos).

---

## 3. Como Rodar a Aplicação e os Testes

### Pré-requisitos
- **SDK do .NET 8.0** instalado.
- Instância **PostgreSQL** acessível (local via Docker ou nuvem).

### Variáveis de Ambiente Necessárias
Configure no `appsettings.Development.json` (local) ou nas variáveis de ambiente do servidor (produção):
- `ConnectionStrings__DefaultConnection`: String de conexão com o PostgreSQL.
- `Gemini__ApiKey`: Chave de API do Google Gemini (`generativelanguage.googleapis.com`).
- `PORT`: Porta HTTP de escuta (padrão `8080` se omitida).

### Execução Local
1. Acesse a pasta do backend e suba a aplicação (as tabelas e o seed são criados automaticamente):
   ```bash
   cd ChatbotBackend
   dotnet restore
   dotnet run
   ```
2. Acesse a documentação interativa em `http://localhost:8080/swagger` (ou `https://pi2-2026-2-equipe-2.onrender.com/swagger` em produção).

### Execução dos Testes
- **Testes automatizados (quando houver projeto de testes na solução):**
  ```bash
  dotnet test
  ```
- **Testes de integração de endpoints (Swagger ou `ChatbotBackend.http`):**
  1. Envie uma requisição `POST /api/Auth/login` com as credenciais sintéticas do seed:
     ```json
     {
       "email": "admin@personal.com",
       "senha": "Admin123@Seguro"
     }
     ```
  2. Copie o valor do campo `token` retornado.
  3. No Swagger, clique em **Authorize**, informe `Bearer <seu_token>` e clique em **Authorize**.
  4. Execute `POST /api/Chatbot/enviar` com `{"mensagem": "Olá, sugira um alongamento."}` e confirme o retorno HTTP `200`.

---

## 4. Como Adicionar uma Nova Rota (Passo a Passo)

Para criar um novo recurso mantendo a arquitetura em camadas do projeto:

1. **Model (`Models/`):** Crie a classe da entidade (ex.: `Treino.cs`) e adicione o `DbSet<Treino>` em `Data/AppDbContext.cs`. Em seguida, gere a migração:
   ```bash
   dotnet ef migrations add AdicionaTabelaTreinos
   ```
2. **DTO (`DTOs/`):** Crie os contratos de entrada (`TreinoCreateDTO.cs`) e saída (`TreinoResponseDTO.cs`) para não expor diretamente as entidades do banco.
3. **Repository (`Repositories/`):** Crie a interface `ITreinoRepository.cs` e a implementação `TreinoRepository.cs` com as consultas ao `AppDbContext`. Registre no `Program.cs`:
   ```csharp
   builder.Services.AddScoped<ITreinoRepository, TreinoRepository>();
   ```
4. **Service (`Services/`):** Crie `ITreinoService.cs` e `TreinoService.cs` contendo as regras de negócio e validações. Registre no `Program.cs`:
   ```csharp
   builder.Services.AddScoped<ITreinoService, TreinoService>();
   ```
5. **Controller (`Controllers/`):** Crie `TreinosController.cs` herdando de `ControllerBase`, com `[ApiController]`, `[Route("api/[controller]")]` e `[Authorize]`. Implemente os métodos HTTP (`[HttpGet]`, `[HttpPost]`, etc.) decorados com comentários XML (`/// <summary>`) e atributos `[ProducesResponseType]` para atualizar o Swagger automaticamente.

---

## 5. Banco de Dados, Migrações e Contingência (PostgreSQL)

### 5.1. Estrutura Relacional e Entidades (`AppDbContext.cs`)
O banco de dados relacional (`chatbot_db`) é gerenciado via **Entity Framework Core (Npgsql)** e composto pelas seguintes tabelas principais:

| Tabela | Descrição | Chaves e Restrições Principais |
| :--- | :--- | :--- |
| `administradores` | Credenciais e dados de contato dos administradores do sistema. | `Id` (PK), índice único em `Email`, campo `Telefone` adicionado via migração. |
| `clientes` | Cadastro de alunos/clientes atendidos pelo chatbot. | `Id` (PK), índice único em `TelefoneWhatsapp`. |
| `sessoes_atendimento` | Sessões de conversa vinculadas a cada cliente (`EM_ANDAMENTO`, `FINALIZADA`). | `Id` (PK), `ClienteId` (FK -> `clientes.Id`). |
| `historico_mensagens` | Mensagens trocadas (usuário e assistente IA) dentro de uma sessão. | `Id` (PK), `SessaoId` (FK -> `sessoes_atendimento.Id`). |
| `__EFMigrationsHistory` | Tabela interna de controle de versão do schema do EF Core. | `MigrationId` (PK). |

### 5.2. Histórico de Migrações (`Migrations/`)
Todas as alterações estruturais do banco são versionadas em código e aplicadas automaticamente na inicialização (`context.Database.Migrate()`). O histórico consolidado conta com as seguintes migrações:
1. `InitialCreate`: Criação da estrutura base (`clientes`, `sessoes_atendimento`, `historico_mensagens`).
2. `CorrecaoEntidadesMER`: Ajustes de relacionamentos, tipos de colunas e chaves estrangeiras conforme o MER.
3. `AdicionarTabelaAdministrador`: Criação da tabela `administradores` para controle de autenticação RBAC.
4. `AjusteIndiceEmailAdministrador`: Criação de restrição de unicidade (`UNIQUE INDEX`) no campo `Email` do administrador.
5. `AdicionarTelefoneAdministrador`: Inclusão da coluna de telefone no cadastro de administradores.

### 5.3. Carga Inicial de Dados (Seeds)
- **`DbInitializer.cs`:** Garante a existência do administrador padrão (`admin@personal.com`) com senha hasheada via `PasswordHasher` caso a tabela esteja vazia.
- **`SeedData.cs`:** Popula automaticamente a base de desenvolvimento/demonstração com **15 clientes fictícios**, sessões de atendimento e históricos de mensagens para validar paginação, filtros e relatórios.

### 5.4. Procedimento de Backup e Restauração (Disaster Recovery)
Para garantir a integridade dos dados em ambiente local (Docker) ou antes de atualizações críticas, utiliza-se o utilitário nativo `pg_dump` em formato customizado comprimido (`-F c`) e `pg_restore`.

#### 1. Gerar Backup (`pg_dump`)
Com o container do PostgreSQL (`chatbotbackend-db-1`) em execução, execute:
```bash
docker exec -t chatbotbackend-db-1 pg_dump -U postgres -d chatbot_db -F c -f /tmp/backup_chatbot.dump
docker cp chatbotbackend-db-1:/tmp/backup_chatbot.dump ./backup_chatbot.dump
```

#### 2. Restaurar Backup em Base de Recuperação (`pg_restore`)
Para testar ou recuperar os dados sem sobrescrever diretamente a base ativa, crie um banco limpo e importe o arquivo `.dump`:
```bash
# Criar banco de destino limpo
docker exec -it chatbotbackend-db-1 psql -U postgres -c "CREATE DATABASE chatbot_db_restore;"

# Copiar dump para o container e restaurar
docker cp ./backup_chatbot.dump chatbotbackend-db-1:/tmp/backup_chatbot.dump
docker exec -it chatbotbackend-db-1 pg_restore -U postgres -d chatbot_db_restore --clean --if-exists --no-owner /tmp/backup_chatbot.dump
```

#### 3. Validação Pós-Restauração
Confirme via SQL se as tabelas, os registros do seed e o histórico de migrações do Entity Framework foram restaurados integralmente:
```bash
docker exec -it chatbotbackend-db-1 psql -U postgres -d chatbot_db_restore -c 'SELECT COUNT(*) AS total_clientes FROM clientes; SELECT * FROM "__EFMigrationsHistory";'
```
*(O retorno esperado deve exibir os 15 registros de clientes e as 5 migrações aplicadas).*
