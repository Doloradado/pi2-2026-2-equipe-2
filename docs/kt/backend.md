# Transferência de Conhecimento (KT) — Backend (v1.0)

## 1. Arquitetura e Estrutura de Pastas

O backend é uma API REST desenvolvida em **C# (.NET 8.0)** utilizando **Entity Framework Core** com banco de dados **PostgreSQL** (Supabase), autenticação via **JWT Bearer**, integração com a API **Google Gemini** e empacotamento em **Docker** para hospedagem no **Render**.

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


## 2. Onde Está Cada Regra de Negócio no Código

* **Especificação funcional geral:** `ChatbotBackend/regrasDeNegocio.md` documenta as regras conceituais do domínio.
* **Autenticação e controle de acesso (RBAC):** `Controllers/AuthController.cs` verifica o e-mail e valida a senha criptografada (`PasswordHasher<Administrador>`) para emitir um token JWT com expiração de 2 horas e claim `Role = "ADMIN"`. Rotas destrutivas (`DELETE /api/Chatbot/sessoes/{id}` e `DELETE /api/Chatbot/mensagens/{id}`) exigem `[Authorize(Roles = "ADMIN")]` em `Controllers/ChatbotController.cs`.
* **Comunicação com a IA Generativa (Gemini):** `Services/GeminiService.cs` monta o payload JSON, envia requisições `POST` para a API Generative Language (`gemini-3.8-flash`), trata falhas de comunicação/cota e extrai o texto gerado para o endpoint `POST /api/Chatbot/enviar`.
* **Gestão de Clientes e Prevenção de Duplicidade:** `Services/ClienteService.cs` e `Controllers/ClientesController.cs` validam a unicidade do `TelefoneWhatsapp` antes de persistir novos registros no banco.
* **Gestão de Sessões e Histórico de Mensagens:** `Services/SessaoService.cs` controla a abertura de atendimentos (`Status = "EM_ANDAMENTO"`), atualização de status (ex.: `FINALIZADA`), vínculo de mensagens à sessão e consulta cronológica do histórico.
* **Migração Automática e Carga Inicial (Seed):** `Program.cs` executa `context.Database.Migrate()` na inicialização da API, seguido de `DbInitializer.Initialize(context)` (criação do administrador padrão) e `SeedData.Initialize(context)` (inserção de dados sintéticos).

---

## 3. Como Rodar a Aplicação e os Testes

### Pré-requisitos
* **SDK do .NET 8.0** instalado.
* Instância **PostgreSQL** acessível (local via Docker ou nuvem).

### Variáveis de Ambiente Necessárias
Configure no `appsettings.Development.json` (local) ou nas variáveis de ambiente do servidor (produção):
* `ConnectionStrings__DefaultConnection`: String de conexão com o PostgreSQL.
* `Gemini__ApiKey`: Chave de API do Google Gemini (`generativelanguage.googleapis.com`).
* `PORT`: Porta HTTP de escuta (padrão `8080` se omitida).

### Execução Local
1. Acesse a pasta do backend e suba a aplicação (as tabelas e o seed são criados automaticamente):
   ```bash
   cd ChatbotBackend
   dotnet restore
   dotnet run
   ```
2. Acesse a documentação interativa em `http://localhost:8080/swagger` (ou `https://pi2-2026-2-equipe-2.onrender.com/swagger` em produção).

### Execução dos Testes
* **Testes automatizados (quando houver projeto de testes na solução):**
  ```bash
  dotnet test
  ```
* **Testes de integração de endpoints (Swagger ou `ChatbotBackend.http`):**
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