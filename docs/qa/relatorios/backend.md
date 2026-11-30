# Relatório de Testes — Backend

## 1. Identificação

- **Projeto:** Chatbot — PI2 2026.2 (Equipe 2)
- **Repositório:** `Doloradado/pi2-2026-2-equipe-2`
- **Branch analisada:** `dev` (inspeção estática e testes funcionais)
- **Ambiente testado:** API publicada no Render
- **URL do Swagger:** https://pi2-2026-2-equipe-2.onrender.com/swagger
- **Responsável pelos testes:** Lizandra (QA)
- **Data da execução:** 30/11/2026
- **Resultado final:** ⚠️ Validação parcial — funcionalidades principais aprovadas com ressalvas, com defeitos registrados

---

## 2. Objetivo

Validar o funcionamento do backend do Chatbot Personal Trainer, verificando os endpoints implementados, a autenticação, a autorização, o gerenciamento de clientes e sessões, o registro de mensagens, a persistência dos dados e a integração com o serviço Gemini.

Além dos testes funcionais, foi realizada inspeção estática do código-fonte para identificar defeitos de implementação, inconsistências e riscos que precisam de investigação complementar.

---

## 3. Escopo da validação

Foram avaliadas as seguintes funcionalidades:

- Autenticação e geração de token JWT;
- Autorização de acesso às rotas protegidas;
- Consulta e cadastro de clientes;
- Criação, consulta, atualização e exclusão de sessões;
- Registro, consulta e exclusão de mensagens;
- Envio de mensagens ao chatbot (integração com Gemini);
- Persistência da data de finalização da sessão no banco de dados;
- Validação das respostas da API.

**Fora do escopo desta rodada:** permissões por perfil diferente de ADMIN, recuperação de senha, paginação e filtros, bloqueio de login após tentativas consecutivas, requisitos não funcionais (desempenho) e testes automatizados.

---

## 4. Ambiente e preparação

- **Sistema operacional:** Windows
- **Backend:** .NET 8 (C#)
- **Banco de dados:** PostgreSQL com Entity Framework Core
- **Documentação da API:** Swagger
- **Hospedagem:** Render

Os testes funcionais foram realizados pelo Swagger da aplicação publicada, utilizando autenticação JWT quando necessário. A inspeção estática foi feita sobre os arquivos do backend disponíveis na branch `dev`.

**Observação:** a comparação com a branch `main` ainda não foi realizada.

---

## 5. Casos de Teste

### 5.1. Autenticação

### QA-AUTH-01 — Login com credenciais inválidas

**Objetivo:**
Verificar se a API rejeita tentativas de autenticação com credenciais incorretas.

**Procedimento:**
1. Acessar o Swagger.
2. Localizar `POST /api/Auth/login`.
3. Informar um e-mail e uma senha inválidos.
4. Executar a requisição.
5. Verificar o código HTTP e a mensagem retornada.

**Resultado esperado:**
A API deve rejeitar a autenticação e retornar HTTP 401.

**Resultado obtido:**
A API retornou HTTP 401, com a mensagem `Usuário ou senha inválidos.`

**Status:** ✅ Aprovado

**Evidência:**

![Login com credenciais inválidas](../evidencias/backend/QA-AUTH-01-login-invalido.png)

---

### QA-AUTH-02 — Login com credenciais válidas

**Objetivo:**
Verificar se a API autentica corretamente um administrador cadastrado.

**Procedimento:**
1. Acessar `POST /api/Auth/login`.
2. Informar as credenciais válidas.
3. Executar a requisição.
4. Verificar a resposta e a geração do token JWT.

**Resultado esperado:**
A API deve autenticar o usuário e retornar um token JWT.

**Resultado obtido:**
A API retornou HTTP 200 e disponibilizou o token JWT.

**Status:** ✅ Aprovado

**Evidência:**

![Login com credenciais válidas](../evidencias/backend/QA-AUTH-02-login-valido.png)

---

### QA-AUTH-03 — Login sem preenchimento dos campos obrigatórios

**Objetivo:**
Verificar se a API valida a presença dos campos obrigatórios durante a autenticação.

**Procedimento:**
1. Acessar `POST /api/Auth/login`.
2. Enviar a requisição sem e-mail e senha.
3. Verificar o código HTTP e a mensagem retornada.

**Resultado esperado:**
A API deve rejeitar a requisição com HTTP 400 e informar que os campos são obrigatórios.

**Resultado obtido:**
A API retornou HTTP 400, com a mensagem `E-mail e senha são obrigatórios.`

**Status:** ✅ Aprovado

**Evidência:**

![Login sem preenchimento dos campos obrigatórios](../evidencias/backend/QA-AUTH-03-login-sem-credenciais.png)

---

### QA-AUTH-04 — Login com variações do e-mail do administrador

**Objetivo:**
Verificar como a API trata o e-mail informado no login quando difere do cadastrado em maiúsculas ou com espaço no final.

**Procedimento:**
1. Acessar `POST /api/Auth/login` com o e-mail `ADMIN@PERSONAL.COM` e a senha correta.
2. Acessar `POST /api/Auth/login` com o e-mail `admin@personal.com ` (com espaço no final) e a senha correta.
3. Verificar o código HTTP e a mensagem retornada.

**Resultado esperado:**
Não há um comportamento definido nos requisitos. O resultado é registrado para decisão da equipe sobre a regra de e-mail.

**Resultado obtido:**
Nos dois casos, a API retornou HTTP 401, com a mensagem `Usuário ou senha inválidos.`. A comparação do e-mail é exata.

**Status:** ⚠️ Aprovado com observação

**Observação:** o comportamento é coerente com a comparação exata, mas um login com maiúsculas costuma ser esperado pelo usuário. Ver BE-17 na seção 7.

**Evidências:**

![Login com e-mail em maiúsculas (QA-AUTH-04)](../evidencias/backend/QA-AUTH-04A-login-email-maiusculas.png)

![Login com e-mail com espaço (QA-AUTH-04)](../evidencias/backend/QA-AUTH-04B-login-email-com-espaco.png)

---

### 5.2. Controle de acesso

### QA-ACL-01 — Acesso a endpoint protegido sem autenticação

**Objetivo:**
Verificar se a API impede o acesso de usuários não autenticados às rotas protegidas.

**Procedimento:**
1. Acessar `GET /api/Chatbot/clientes` sem informar token JWT.
2. Executar a requisição.
3. Verificar o código HTTP retornado.

**Resultado esperado:**
A API deve impedir o acesso e retornar HTTP 401.

**Resultado obtido:**
A API retornou HTTP 401.

**Status:** ✅ Aprovado

**Evidência:**

![Acesso a endpoint protegido sem autenticação](../evidencias/backend/QA-ACL-01-acesso-sem-token.png)

---

### QA-ACL-02 — Acesso a endpoint protegido com autenticação

**Objetivo:**
Verificar se um usuário autenticado acessa os dados protegidos da API.

**Procedimento:**
1. Realizar login e obter o token JWT.
2. Informar o token na opção Authorize do Swagger.
3. Executar `GET /api/Chatbot/clientes`.
4. Verificar a resposta.

**Resultado esperado:**
A API deve permitir o acesso e retornar os clientes cadastrados.

**Resultado obtido:**
A API retornou HTTP 200 e apresentou a lista de clientes com suas sessões.

**Status:** ✅ Aprovado

**Evidência:**

![Acesso a endpoint protegido com autenticação](../evidencias/backend/QA-ACL-02-acesso-com-token.png)

---

### QA-ACL-03 — Acesso com perfil diferente de ADMIN

**Objetivo:**
Verificar se a API diferencia as permissões conforme o perfil do usuário.

**Procedimento:**
Não executado. Não havia conta com perfil diferente de ADMIN disponível para o teste.

**Resultado esperado:**
A API deve permitir ou negar o acesso conforme a matriz de autorização.

**Resultado obtido:**
Não foi possível verificar o comportamento.

**Status:** ⏸️ Não executado

**Observação:** é necessário disponibilizar uma conta com perfil diferente de ADMIN para validar a matriz de autorização.

---

### QA-ACL-04 — Listagem de clientes sem autenticação

**Objetivo:**
Verificar se a API impede a consulta da lista de clientes por usuários não autenticados.

**Procedimento:**
1. Acessar `GET /api/Clientes`.
2. Não informar token JWT.
3. Executar a requisição.
4. Verificar o código HTTP retornado.

**Resultado esperado:**
A API deve impedir o acesso e retornar HTTP 401.

**Resultado obtido:**
A API retornou HTTP 401, impedindo o acesso sem autenticação.

**Status:** ✅ Aprovado

**Evidência:**

![Listagem de clientes sem token](../evidencias/backend/QA-ACL-04-listagem-clientes-sem-token.png)

---

### QA-ACL-05 — Consulta de cliente por ID sem autenticação

**Objetivo:**
Verificar se a API impede a consulta de um cliente específico sem autenticação.

**Procedimento:**
1. Acessar `GET /api/Chatbot/clientes/{id}`.
2. Informar o identificador de um cliente.
3. Não informar token JWT.
4. Executar a requisição.

**Resultado esperado:**
A API deve retornar HTTP 401.

**Resultado obtido:**
A API retornou HTTP 401, impedindo a consulta sem autenticação.

**Status:** ✅ Aprovado

**Evidência:**

![Consulta de cliente sem token](../evidencias/backend/QA-ACL-05-consulta-cliente-sem-token.png)

---

### QA-ACL-06 — Listagem de sessões sem autenticação

**Objetivo:**
Verificar se a API impede a listagem de sessões por usuários não autenticados.

**Procedimento:**
1. Acessar `GET /api/Chatbot/sessoes`.
2. Não informar token JWT.
3. Executar a requisição.

**Resultado esperado:**
A API deve retornar HTTP 401.

**Resultado obtido:**
A API retornou HTTP 401.

**Status:** ✅ Aprovado

**Evidência:**

![Listagem de sessões sem token](../evidencias/backend/QA-ACL-06-listagem-sessoes-sem-token.png)

---

### QA-ACL-07 — Listagem de sessões com autenticação

**Objetivo:**
Verificar se um usuário autenticado consegue consultar as sessões cadastradas.

**Procedimento:**
1. Realizar login e obter um token JWT.
2. Informar o token no Swagger.
3. Acessar `GET /api/Chatbot/sessoes`.
4. Executar a requisição.

**Resultado esperado:**
A API deve permitir o acesso e retornar HTTP 200.

**Resultado obtido:**
A API retornou HTTP 200 com a lista de sessões. A lista inclui sessões do seed com status `FINALIZADA` e `dataFim` nula (ver DEF-BE-05).

**Status:** ✅ Aprovado

**Evidência:**

![Listagem de sessões com token](../evidencias/backend/QA-ACL-07-listagem-sessoes-com-token.png)

---

### QA-ACL-08 — Consulta de mensagens sem autenticação

**Objetivo:**
Verificar se a API impede a consulta das mensagens de uma sessão por usuários não autenticados.

**Procedimento:**
1. Acessar `GET /api/Chatbot/sessoes/{sessaoId}/mensagens`.
2. Informar o identificador de uma sessão.
3. Não informar token JWT.
4. Executar a requisição.

**Resultado esperado:**
A API deve retornar HTTP 401.

**Resultado obtido:**
A API retornou HTTP 401.

**Status:** ✅ Aprovado

**Evidência:**

![Consulta de mensagens sem token](../evidencias/backend/QA-ACL-08-consulta-mensagens-sem-token.png)

---

### QA-ACL-09 — Consulta de mensagens com autenticação

**Objetivo:**
Verificar se um usuário autenticado consegue consultar as mensagens de uma sessão.

**Procedimento:**
1. Realizar login e obter um token JWT.
2. Informar o token no Swagger.
3. Acessar `GET /api/Chatbot/sessoes/{sessaoId}/mensagens`.
4. Informar o identificador da sessão.
5. Executar a requisição.

**Resultado esperado:**
A API deve permitir o acesso e retornar HTTP 200, apresentando as mensagens da sessão.

**Resultado obtido:**
A API retornou HTTP 200 e apresentou a mensagem cadastrada na sessão.

**Status:** ✅ Aprovado

**Evidência:**

![Consulta de mensagens com token](../evidencias/backend/QA-ACL-09-consulta-mensagens-com-token.png)

---

### QA-ACL-10 — Consulta de sessão por ID sem autenticação

**Objetivo:**
Verificar se a API impede a consulta de uma sessão específica por usuários não autenticados.

**Procedimento:**
1. Acessar `GET /api/Chatbot/sessoes/{id}`.
2. Informar o identificador de uma sessão.
3. Não informar token JWT.
4. Executar a requisição.

**Resultado esperado:**
A API deve retornar HTTP 401.

**Resultado obtido:**
A API retornou HTTP 401.

**Status:** ✅ Aprovado

**Evidência:**

![Consulta de sessão sem token](../evidencias/backend/QA-ACL-10-consulta-sessao-sem-token.png)

---

### QA-ACL-11 — Criação de sessão sem autenticação

**Objetivo:**
Verificar se a API impede a criação de sessões por usuários não autenticados.

**Procedimento:**
1. Acessar `POST /api/Chatbot/sessao`.
2. Informar o identificador de um cliente.
3. Não informar token JWT.
4. Executar a requisição.

**Resultado esperado:**
A API deve impedir a operação e retornar HTTP 401.

**Resultado obtido:**
A API retornou HTTP 401, impedindo a criação da sessão sem autenticação.

**Status:** ✅ Aprovado

**Evidência:**

![Criação de sessão sem token](../evidencias/backend/QA-ACL-11-criacao-sessao-sem-token.png)

---

### QA-ACL-12 — Registro de mensagem sem autenticação

**Objetivo:**
Verificar se a API impede o registro de mensagens por usuários não autenticados.

**Procedimento:**
1. Acessar `POST /api/Chatbot/mensagem`.
2. Informar os dados necessários para o registro.
3. Não informar token JWT.
4. Executar a requisição.

**Resultado esperado:**
A API deve impedir a operação e retornar HTTP 401.

**Resultado obtido:**
A API retornou HTTP 401.

**Status:** ✅ Aprovado

**Evidência:**

![Registro de mensagem sem token](../evidencias/backend/QA-ACL-12-registro-mensagem-sem-token.png)

---

### QA-ACL-13 — Envio de mensagem ao chatbot sem autenticação

**Objetivo:**
Verificar se a API impede o envio de mensagens ao chatbot por usuários não autenticados.

**Procedimento:**
1. Acessar `POST /api/Chatbot/enviar`.
2. Informar uma mensagem.
3. Não informar token JWT.
4. Executar a requisição.

**Resultado esperado:**
A API deve impedir a operação e retornar HTTP 401.

**Resultado obtido:**
A API retornou HTTP 401, impedindo o envio sem autenticação.

**Status:** ✅ Aprovado

**Evidência:**

![Envio de mensagem sem token](../evidencias/backend/QA-ACL-13-envio-mensagem-sem-token.png)

---

### 5.3. Clientes

### QA-API-01 — Consulta da lista de clientes

**Objetivo:**
Verificar se a API retorna os clientes cadastrados.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `GET /api/Clientes`.
3. Executar a requisição.
4. Verificar o código HTTP e os dados retornados.

**Resultado esperado:**
A API deve retornar HTTP 200 e a lista de clientes cadastrados.

**Resultado obtido:**
A API retornou HTTP 200.

**Status:** ✅ Aprovado

**Evidência:**

![Consulta da lista de clientes](../evidencias/backend/QA-API-01-listagem-clientes.png)

---

### QA-API-02 — Consulta de cliente por identificador

**Objetivo:**
Verificar se a API recupera um cliente específico pelo identificador.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `GET /api/Chatbot/clientes/{id}`.
3. Informar o identificador de um cliente existente.
4. Executar a requisição.

**Resultado esperado:**
A API deve retornar HTTP 200 e os dados do cliente informado.

**Resultado obtido:**
A API retornou HTTP 200.

**Status:** ✅ Aprovado

**Evidência:**

![Consulta de cliente por identificador](../evidencias/backend/QA-API-02-consulta-cliente-por-id.png)

---

### QA-API-09 — Cadastro de cliente pelo endpoint do Chatbot

**Objetivo:**
Verificar se a API cadastra um novo cliente pelo endpoint `POST /api/Chatbot/clientes`.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `POST /api/Chatbot/clientes`.
3. Informar os dados de um novo cliente.
4. Executar a requisição.
5. Verificar a resposta.

**Resultado esperado:**
A API deve aceitar os dados válidos e cadastrar o cliente com HTTP 201.

**Resultado obtido:**
O modelo inicial do Swagger apresentou erros de validação e desserialização, incluindo problemas relacionados ao objeto `sessoes`. Após ajustar o corpo da requisição, a API retornou HTTP 201 e cadastrou o cliente.

Dados do cadastro:
- **ID:** `a72f91c4-6b83-4d20-9e51-8c3f7a125b60`
- **Telefone:** `5588998765432`
- **Nome:** `Cliente Teste QA`

**Status:** ⚠️ Aprovado com observação

**Evidências:**

![Modelo original do Swagger](../evidencias/backend/QA-API-09A-swagger-modelo-original.png)

![Erro de desserialização](../evidencias/backend/QA-API-09B-cadastro-erro-desserializacao.png)

![Cadastro de cliente realizado](../evidencias/backend/QA-API-09C-cadastro-cliente-sucesso.png)

---

### QA-API-10A — Cadastro de cliente com telefone duplicado

**Objetivo:**
Verificar se a API impede o cadastro de clientes com telefone já cadastrado.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `POST /api/Chatbot/clientes`.
3. Informar um telefone já existente, com um identificador diferente.
4. Executar a requisição.
5. Verificar a resposta.

**Resultado esperado:**
A API deve impedir o cadastro e informar que o telefone já está em uso.

**Resultado obtido:**
A API retornou HTTP 400, com a mensagem `Já existe um cliente cadastrado com este telefone.`

**Status:** ✅ Aprovado

**Evidência:**

![Cadastro de cliente com telefone duplicado](../evidencias/backend/QA-API-10A-cadastro-telefone-duplicado.png)

---

### QA-API-10B — Cadastro de cliente com identificador duplicado

**Objetivo:**
Verificar a resposta da API ao tentar cadastrar um cliente com identificador já existente e telefone diferente.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `POST /api/Chatbot/clientes`.
3. Informar um ID já cadastrado e um telefone diferente.
4. Executar a requisição.
5. Verificar a resposta.

**Resultado esperado:**
A API deve impedir o cadastro por duplicidade de identificador e retornar mensagem compatível com a causa do conflito.

**Resultado obtido:**
A API retornou HTTP 400, com a mensagem `Já existe um cliente cadastrado com este telefone.`. O telefone informado era diferente do telefone do cliente existente, portanto a mensagem não corresponde à causa real do conflito.

**Status:** ❌ Reprovado

**Evidência:**

![Cadastro de cliente com identificador duplicado](../evidencias/backend/QA-API-10B-cadastro-id-duplicado.png)

**Defeito relacionado:** DEF-BE-02

---

### QA-API-15 — Cadastro de cliente pelo endpoint `/api/Clientes`

**Objetivo:**
Verificar se o endpoint alternativo de cadastro registra um novo cliente.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `POST /api/Clientes`.
3. Informar telefone e nome de um novo cliente.
4. Executar a requisição.
5. Verificar a resposta.

**Resultado esperado:**
A API deve cadastrar o cliente e retornar HTTP 201.

**Resultado obtido:**
A API retornou HTTP 201 e cadastrou o cliente.

Dados retornados:
- **ID:** `edc96e83-f76a-425c-b1fb-a1ecd4c10d04`
- **Telefone:** `5588998765498`
- **Nome:** `Cliente QA Endpoint`

**Status:** ✅ Aprovado

**Evidência:**

![Cadastro de cliente pelo endpoint Clientes](../evidencias/backend/QA-API-15-cadastro-cliente.png)

---

### 5.4. Sessões de atendimento

### QA-API-03 — Consulta de sessão por identificador

**Objetivo:**
Verificar se a API retorna os dados de uma sessão específica.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `GET /api/Chatbot/sessoes/{id}`.
3. Informar o identificador da sessão.
4. Executar a requisição.
5. Verificar os dados retornados.

**Resultado esperado:**
A API deve retornar os dados da sessão informada.

**Resultado obtido:**
A API retornou HTTP 200. A sessão consultada apresentou:

- **ID:** `196bf475-4f43-4fbf-b68e-c3a6fc53af4a`
- **Status:** `FINALIZADA`
- **DataFim:** `null`
- **ResumoTags:** `null`

**Status:** ⚠️ Aprovado com observação

**Evidência:**

![Consulta de sessão por identificador](../evidencias/backend/QA-API-03-consulta-sessao-por-id.png)

**Observação:** a sessão está com status `FINALIZADA` e sem `DataFim`, o que é inconsistente com a regra de finalização. A sessão foi iniciada em 27/11/2026 (`dataInicio` `2026-11-27T02:33:58Z`), antes desta rodada de testes. A origem não foi identificada: ela pode ter sido criada pelo seed ou antes da correção da gravação de `DataFim`. Não é possível concluir a causa a partir desta rodada. Ver DEF-BE-05.

---

### QA-API-04 — Criação de sessão de atendimento

**Objetivo:**
Verificar se a API cria uma sessão para um cliente existente e rejeita a criação para um cliente inexistente.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `POST /api/Chatbot/sessao`.
3. Informar o identificador de um cliente.
4. Executar a requisição.
5. Consultar os dados da sessão criada.

**Resultado esperado:**
A API deve criar a sessão com status `EM_ANDAMENTO`. Para cliente inexistente, deve informar que o cliente não foi encontrado.

**Resultado obtido:**
Na primeira tentativa, o Swagger enviou o identificador sem aspas, o que gerou erro de serialização. Após ajustar o corpo para uma string JSON válida, a sessão foi criada. Para um identificador inválido, a API retornou `Cliente não encontrado.`

Sessão criada:
- **ID:** `0911a2c3-f0ad-40bb-89c2-19a491a382c3`
- **Cliente:** `55066819-0434-482a-ad22-807c1772c6a7`
- **Status:** `EM_ANDAMENTO`

**Status:** ⚠️ Aprovado com observação

**Observação:** o Swagger não deixa claro o formato do corpo da requisição, exigindo ajuste manual. Ver DEF-BE-04.

**Evidências:**

![Erro de serialização no Swagger](../evidencias/backend/QA-API-04A-swagger-erro-serializacao.png)

![Erro com UUID de exemplo](../evidencias/backend/QA-API-04B-terminal-erro-uuid-exemplo.png)

![Criação de sessão](../evidencias/backend/QA-API-04C-terminal-criacao-sessao.png)

---

### QA-API-11 — Atualização do status de uma sessão

**Objetivo:**
Verificar se a API atualiza o status de uma sessão.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `PUT /api/Chatbot/sessoes/{sessaoId}/status`.
3. Informar o status `FINALIZADA`.
4. Executar a requisição.
5. Verificar a resposta.

**Resultado esperado:**
A API deve atualizar o status e confirmar a operação.

**Resultado obtido:**
A API retornou HTTP 200 e confirmou a atualização.

**Status:** ✅ Aprovado

**Evidência:**

![Atualização do status da sessão](../evidencias/backend/QA-API-11-atualizacao-status-sessao.png)

---

### QA-API-16 — Atualização do status de sessão com valor inválido

**Objetivo:**
Verificar se a API rejeita um status que não pertence aos estados válidos da sessão.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `PUT /api/Chatbot/sessoes/{id}/status`, com o identificador de uma sessão existente.
3. Informar o corpo `{ "status": "BANANA" }`.
4. Executar a requisição.
5. Consultar a sessão com `GET /api/Chatbot/sessoes/{id}`.

**Resultado esperado:**
A API deve rejeitar o status inválido com HTTP 400 e manter o status anterior da sessão.

**Resultado obtido:**
A API retornou HTTP 200 e confirmou a atualização. A consulta posterior apresentou o status `BANANA` gravado no banco.

**Status:** ❌ Reprovado

**Evidência:**

![Atualização do status de sessão com valor inválido](../evidencias/backend/QA-API-16-atualizacao-do-status-de-sessao-com-valor-invalido.png)

**Defeito relacionado:** DEF-BE-01

---

### QA-API-13 — Exclusão de sessão

**Objetivo:**
Verificar se a API exclui uma sessão de atendimento.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `DELETE /api/Chatbot/sessoes/{id}`.
3. Informar o identificador da sessão.
4. Executar a requisição.
5. Verificar a resposta.

**Resultado esperado:**
A API deve excluir a sessão e confirmar a operação.

**Resultado obtido:**
A API retornou HTTP 200.

**Status:** ✅ Aprovado

**Evidência:**

![Exclusão de sessão](../evidencias/backend/QA-API-13-exclusao-sessao.png)

---

### QA-BD-01 — Consulta de sessão em andamento

**Objetivo:**
Verificar se uma sessão em andamento apresenta status `EM_ANDAMENTO` e `DataFim` nula.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `GET /api/Chatbot/sessoes/{id}` com o identificador de uma sessão em andamento.
3. Verificar o status e o campo `DataFim`.

**Resultado esperado:**
Status `EM_ANDAMENTO` e `DataFim` nula.

**Resultado obtido:**
A API retornou HTTP 200 com a sessão `2cd8ba22-ed00-43b2-a903-f1b58847dc45` apresentando status `EM_ANDAMENTO` e `DataFim` nula.

**Status:** ✅ Aprovado

**Evidência:**

![Consulta de sessão em andamento](../evidencias/backend/QA-BD-01-consulta-sessao-em-andamento.png)

---

### QA-BD-02 — Persistência da data de finalização da sessão

**Objetivo:**
Verificar se a atualização para `FINALIZADA` grava a data de finalização no banco de dados.

**Procedimento:**
1. Realizar autenticação.
2. Criar uma sessão para um cliente existente.
3. Consultar os dados iniciais da sessão.
4. Atualizar o status para `FINALIZADA`.
5. Consultar novamente a sessão.
6. Verificar o campo `DataFim`.

**Resultado esperado:**
Status `FINALIZADA` e `DataFim` preenchida com a data e hora da operação.

**Resultado obtido:**
A sessão foi criada com status `EM_ANDAMENTO` e `DataFim` nula. Após a atualização, a API retornou HTTP 200. A consulta posterior apresentou:

- **ID:** `138efcc8-90fb-4d53-bd98-36dd763a6598`
- **Status:** `FINALIZADA`
- **DataInicio:** `2026-11-30T19:50:01.2053Z`
- **DataFim:** `2026-11-30T19:52:01.274714Z`

**Status:** ✅ Aprovado

**Evidências:**

![Criação da sessão](../evidencias/backend/QA-BD-02A-criacao-sessao.png)

![Finalização da sessão](../evidencias/backend/QA-BD-02B-finalizacao-sessao.png)

![Consulta da data de finalização](../evidencias/backend/QA-BD-02C-consulta-data-fim.png)

---

### QA-API-18 — Reabertura de sessão finalizada

**Objetivo:**
Verificar o comportamento da `dataFim` quando uma sessão finalizada volta para `EM_ANDAMENTO`.

**Procedimento:**
1. Realizar autenticação.
2. Criar uma sessão para um cliente existente.
3. Acessar `PUT /api/Chatbot/sessoes/{id}/status` com `{ "status": "FINALIZADA" }`.
4. Acessar `PUT /api/Chatbot/sessoes/{id}/status` com `{ "status": "EM_ANDAMENTO" }`.
5. Consultar a sessão com `GET /api/Chatbot/sessoes/{id}`.
6. Verificar `status` e `dataFim`.

**Resultado esperado:**
A sessão deve voltar para `EM_ANDAMENTO` com `dataFim` nula, já que o atendimento foi reaberto.

**Resultado obtido:**
A API retornou HTTP 200 na consulta final, com `status` `EM_ANDAMENTO` e `dataFim` preenchida (`2026-11-30T22:40:40.109474Z`). O status foi atualizado, mas a data de finalização não foi limpa.

**Status:** ❌ Reprovado

**Defeito relacionado:** DEF-BE-11

**Evidências:**

![Finalização da sessão (QA-API-18)](../evidencias/backend/QA-API-18A-finalizar-sessao-put.png)

![Reabertura da sessão (QA-API-18)](../evidencias/backend/QA-API-18B-reabrir-sessao-put.png)

![Consulta após reabertura (QA-API-18)](../evidencias/backend/QA-API-18C-consulta-apos-reabertura-get.png)

---

### QA-API-19 — Consulta de mensagens de sessão inexistente

**Objetivo:**
Verificar a resposta da API ao consultar as mensagens de uma sessão que não existe.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `GET /api/Chatbot/sessoes/{sessaoId}/mensagens` com o identificador `00000000-0000-0000-0000-000000000000`.
3. Executar a requisição.
4. Verificar o código HTTP e o corpo da resposta.

**Resultado esperado:**
A API deve retornar HTTP 404, informando que a sessão não foi encontrada.

**Resultado obtido:**
A API retornou HTTP 200 com o corpo `[]`, sem indicar que a sessão não existe.

**Status:** ❌ Reprovado

**Defeito relacionado:** DEF-BE-12

**Evidência:**

![Consulta de mensagens de sessão inexistente (QA-API-19)](../evidencias/backend/QA-API-19-mensagens-sessao-inexistente.png)

---

### 5.5. Mensagens

### QA-API-05 — Registro de mensagem em uma sessão

**Objetivo:**
Verificar se a API registra mensagens associadas a uma sessão existente.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `POST /api/Chatbot/mensagem`.
3. Informar os dados da mensagem.
4. Executar a requisição.
5. Verificar a resposta.

**Resultado esperado:**
A API deve aceitar a mensagem, associá-la à sessão e retornar os dados registrados.

**Resultado obtido:**
O modelo inicial do Swagger gerou erros de validação e desserialização. Após ajustar o corpo, a API retornou HTTP 200 e registrou a mensagem.

Dados utilizados:
- **Sessão:** `196bf475-4f43-4fbf-b68e-c3a6fc53af4a`
- **ID da mensagem WhatsApp:** `qa-mensagemm`
- **Conteúdo:** `Segunda mensagem de teste QA`
- **Remetente:** `USUARIO`
- **Tipo de mídia:** `TEXTO`

**Status:** ⚠️ Aprovado com observação

**Observação:** o modelo de exemplo do Swagger não é compatível com o envio inicial. Ver DEF-BE-04.

**Evidências:**

![Modelo inicial da mensagem no Swagger](../evidencias/backend/QA-API-05A-swagger-erro-modelo-mensagem.png)

![Registro de mensagem realizado com sucesso](../evidencias/backend/QA-API-05B-swagger-registro-mensagem-sucesso.png)

---

### QA-API-12 — Exclusão de mensagem

**Objetivo:**
Verificar se a API exclui uma mensagem cadastrada.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `DELETE /api/Chatbot/mensagens/{id}`.
3. Informar o identificador da mensagem.
4. Executar a requisição.
5. Verificar a resposta.

**Resultado esperado:**
A API deve excluir a mensagem e confirmar a operação.

**Resultado obtido:**
A API retornou HTTP 200.

**Status:** ✅ Aprovado

**Evidência:**

![Exclusão de mensagem](../evidencias/backend/QA-API-12-exclusao-mensagem.png)

---

### QA-API-17 — Registro de mensagem com ID do WhatsApp duplicado

**Objetivo:**
Verificar se a API trata a tentativa de registrar uma mensagem com `IdMensagemWhatsapp` já existente.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `POST /api/Chatbot/mensagem`.
3. Informar o corpo `{ "sessaoId": "1edc2597-4124-474a-a70e-a0ac6ceea91e", "idMensagemWhatsapp": "qa-msg-dup-01", "remetente": "USUARIO", "conteudo": "Teste de duplicidade QA", "tipoMidia": "TEXTO" }`, usando um `idMensagemWhatsapp` já registrado anteriormente.
4. Executar a requisição.
5. Verificar o código HTTP e a mensagem retornada.

**Resultado esperado:**
A API deve recusar a mensagem duplicada com HTTP 400 ou 409 e informar que o registro já existe.

**Resultado obtido:**
A API retornou HTTP 500.

**Status:** ❌ Reprovado

**Defeito relacionado:** DEF-BE-09

**Evidência:**

![Registro de mensagem com ID do WhatsApp duplicado](../evidencias/backend/QA-API-17-mensagem-id-whatsapp-duplicado.png)

---

### 5.6. Chatbot (integração com Gemini)

### QA-API-06 — Envio de mensagem válida ao chatbot

**Objetivo:**
Verificar se a API recebe a mensagem e realiza a integração com o serviço Gemini.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `POST /api/Chatbot/enviar`.
3. Informar uma mensagem válida.
4. Executar a requisição.
5. Verificar a resposta retornada.

**Resultado esperado:**
A API deve processar a mensagem e retornar uma resposta gerada pelo Gemini.

**Resultado obtido:**
A API retornou HTTP 200, mas com uma resposta de contingência informando indisponibilidade por pico de acessos.

**Status:** ⚠️ Aprovado parcialmente

**Evidência:**

![Envio de mensagem válida ao chatbot](../evidencias/backend/QA-API-06-envio-mensagem-chatbot.png)

**Observação:** o endpoint respondeu, mas não foi possível confirmar a geração de uma resposta real pelo Gemini. Ver DEF-BE-06.

---

### QA-API-07 — Envio de mensagem vazia ao chatbot

**Objetivo:**
Verificar se a API rejeita mensagens vazias.

**Procedimento:**
1. Realizar autenticação.
2. Acessar `POST /api/Chatbot/enviar`.
3. Enviar uma mensagem vazia.
4. Executar a requisição.
5. Verificar a resposta.

**Resultado esperado:**
A API deve rejeitar a mensagem com HTTP 400.

**Resultado obtido:**
A API retornou HTTP 400.

**Status:** ✅ Aprovado

**Evidência:**

![Envio de mensagem vazia ao chatbot](../evidencias/backend/QA-API-07-envio-mensagem-vazia.png)

---


### 5.7. Diversos

### QA-API-14 — Consulta à rota raiz da API

**Objetivo:**
Verificar se a aplicação responde na rota raiz.

**Procedimento:**
1. Acessar a URL raiz da aplicação.
2. Verificar o conteúdo apresentado.

**Resultado esperado:**
A aplicação deve apresentar uma resposta indicando seu funcionamento.

**Resultado obtido:**
Foi apresentada a mensagem `API do Chatbot do Personal Trainer rodando com sucesso!`. A rota retorna HTTP 200 por padrão, conforme o `MapGet` do `Program.cs`.

**Status:** ✅ Aprovado

**Evidência:**

![Consulta à rota raiz da API](../evidencias/backend/QA-API-14-endpoint-raiz.png)


---

## 6. Resumo dos Resultados

- **Casos executados:** 37
- **Casos não executados:** 1 (de 38 previstos)
- **Aprovados:** 26
- **Aprovados com observação:** 5
- **Aprovados parcialmente:** 1
- **Reprovados:** 5
- **Defeitos registrados:** 12

| Caso | Descrição | Resultado |
|---|---|---|
| QA-AUTH-01 | Login com credenciais inválidas | ✅ Aprovado |
| QA-AUTH-02 | Login com credenciais válidas | ✅ Aprovado |
| QA-AUTH-03 | Login sem campos obrigatórios | ✅ Aprovado |
| QA-AUTH-04 | Login com variações do e-mail | ⚠️ Aprovado com observação |
| QA-ACL-01 | Acesso sem autenticação | ✅ Aprovado |
| QA-ACL-02 | Acesso com autenticação | ✅ Aprovado |
| QA-ACL-03 | Acesso com perfil diferente de ADMIN | ⏸️ Não executado |
| QA-ACL-04 | Listagem de clientes sem autenticação | ✅ Aprovado |
| QA-ACL-05 | Consulta de cliente sem autenticação | ✅ Aprovado |
| QA-ACL-06 | Listagem de sessões sem autenticação | ✅ Aprovado |
| QA-ACL-07 | Listagem de sessões com autenticação | ✅ Aprovado |
| QA-ACL-08 | Consulta de mensagens sem autenticação | ✅ Aprovado |
| QA-ACL-09 | Consulta de mensagens com autenticação | ✅ Aprovado |
| QA-ACL-10 | Consulta de sessão sem autenticação | ✅ Aprovado |
| QA-ACL-11 | Criação de sessão sem autenticação | ✅ Aprovado |
| QA-ACL-12 | Registro de mensagem sem autenticação | ✅ Aprovado |
| QA-ACL-13 | Envio de mensagem sem autenticação | ✅ Aprovado |
| QA-API-01 | Consulta da lista de clientes | ✅ Aprovado |
| QA-API-02 | Consulta de cliente por identificador | ✅ Aprovado |
| QA-API-03 | Consulta de sessão por identificador | ⚠️ Aprovado com observação |
| QA-API-04 | Criação de sessão | ⚠️ Aprovado com observação |
| QA-API-05 | Registro de mensagem | ⚠️ Aprovado com observação |
| QA-API-06 | Envio de mensagem ao chatbot | ⚠️ Aprovado parcialmente |
| QA-API-07 | Envio de mensagem vazia | ✅ Aprovado |
| QA-API-09 | Cadastro pelo endpoint Chatbot | ⚠️ Aprovado com observação |
| QA-API-10A | Cadastro com telefone duplicado | ✅ Aprovado |
| QA-API-10B | Cadastro com identificador duplicado | ❌ Reprovado |
| QA-API-11 | Atualização de status da sessão | ✅ Aprovado |
| QA-API-12 | Exclusão de mensagem | ✅ Aprovado |
| QA-API-13 | Exclusão de sessão | ✅ Aprovado |
| QA-API-14 | Consulta à rota raiz | ✅ Aprovado |
| QA-API-15 | Cadastro pelo endpoint Clientes | ✅ Aprovado |
| QA-API-16 | Status de sessão inválido | ❌ Reprovado |
| QA-API-17 | Mensagem com ID do WhatsApp duplicado | ❌ Reprovado |
| QA-API-18 | Reabertura de sessão finalizada | ❌ Reprovado |
| QA-API-19 | Mensagens de sessão inexistente | ❌ Reprovado |
| QA-BD-01 | Consulta de sessão em andamento | ✅ Aprovado |
| QA-BD-02 | Persistência da data de finalização | ✅ Aprovado |

---

## 7. Defeitos e Observações

### DEF-BE-01 — Status de sessão aceita valores inválidos

**Descrição:**
O método de atualização de status aceita qualquer valor não vazio, sem verificar se corresponde a um estado permitido. Na execução do QA-API-16, o status `BANANA` foi aceito e gravado no banco.

**Impacto:**
O frontend deriva a situação do atendimento de três valores: `EM_ANDAMENTO`, `AGUARDANDO_RETORNO` e `FINALIZADA` (`frontend/src/pages/Dashboard.jsx`). Um status fora desse conjunto não corresponde a nenhum deles. Com uma única sessão `BANANA`, o cliente aparece no painel como `NOVO`, mesmo com um atendimento em andamento.

Além disso, a API responde HTTP 200 para uma operação que deveria ser recusada.

**Severidade:** Média.

**Origem:** teste funcional (QA-API-16), análise estática de `SessaoService.cs` e do `Dashboard.jsx`.

**Evidência:**

![Atualização do status de sessão com valor inválido](../evidencias/backend/QA-API-16-atualizacao-do-status-de-sessao-com-valor-invalido.png)

**Recomendação:** validar o status recebido contra a lista de estados permitidos (`EM_ANDAMENTO`, `FINALIZADA`, e demais definidos na matriz de requisitos) e retornar HTTP 400 para valores fora dessa lista.

---

### DEF-BE-02 — Mensagem de duplicidade incorreta para identificador duplicado

**Descrição:**
Ao cadastrar um cliente com identificador já existente e telefone diferente, a API retorna `Já existe um cliente cadastrado com este telefone.`. Essa mensagem não corresponde à causa do conflito.

**Impacto:**
O cliente da API recebe uma informação incorreta sobre o motivo da recusa.

**Severidade:** Baixa.

**Origem:** teste funcional (QA-API-10B) e análise estática de `ClienteService.cs`. O serviço trata todas as violações de unicidade (código 23505) como duplicidade de telefone.

**Evidência:**

![Mensagem incorreta para ID duplicado (QA-API-10B)](../evidencias/backend/QA-API-10B-cadastro-id-duplicado.png)

**Recomendação:** identificar a constraint violada (chave primária ou telefone) e retornar mensagem específica para cada caso.

---

### DEF-BE-03 — Contratos de cadastro de clientes divergentes

**Descrição:**
Existem dois endpoints para cadastro de clientes, com comportamentos diferentes:

- `POST /api/Chatbot/clientes` retorna HTTP 400 para telefone duplicado (QA-API-10A);
- `POST /api/Clientes` retorna HTTP 409 para telefone duplicado, segundo a análise estática do código.

**Impacto:**
O frontend pode precisar tratar respostas diferentes para a mesma regra de negócio.

**Severidade:** Baixa.

**Origem:** análise estática de `ChatbotController.cs` e `ClientesController.cs`.

**Recomendação:** definir um único endpoint de referência para cadastro de clientes e padronizar o código de resposta para duplicidade.

---

### DEF-BE-04 — Modelos de requisição do Swagger incompatíveis com o contrato

**Descrição:**
Nos endpoints `POST /api/Chatbot/sessao`, `POST /api/Chatbot/mensagem` e `POST /api/Chatbot/clientes`, o modelo de exemplo gerado pelo Swagger não pode ser enviado sem ajuste manual. Em `POST /sessao`, o identificador do cliente precisa ser enviado como string JSON. Em `POST /mensagem` e `POST /clientes`, o modelo exibido inclui campos que não devem ser enviados pelo cliente, como `sessoes`.

**Impacto:**
A documentação da API não representa o contrato real, dificultando a integração do frontend e os testes.

**Severidade:** Média.

**Origem:** testes funcionais (QA-API-04, QA-API-05 e QA-API-09).

**Recomendação:** usar DTOs específicos para entrada de dados e ajustar os exemplos do Swagger para refletir o contrato.

**Evidências:**

![Modelo original do Swagger](../evidencias/backend/QA-API-09A-swagger-modelo-original.png)

---

### DEF-BE-05 — Sessão finalizada sem data de finalização

**Descrição:**
A sessão `196bf475-4f43-4fbf-b68e-c3a6fc53af4a` está com status `FINALIZADA` e `DataFim` nula (QA-API-03).

O teste QA-BD-02 confirmou que uma sessão finalizada recebe `DataFim` na operação de atualização.

A origem foi confirmada por código: `Data/SeedData.cs` cria as sessões de demonstração já com `Status = "FINALIZADA"` e sem `DataFim`. A sessão observada no QA-API-03 é uma dessas sessões, iniciada em 27/11/2026. A listagem do QA-ACL-07 mostra outras sessões do seed no mesmo padrão.

**Impacto:**
Dados de duração de atendimento podem ficar incompletos para sessões finalizadas antigas.

**Severidade:** Média.

**Origem:** teste funcional (QA-API-03) e análise de `SeedData.cs`.

**Evidência:**

![Sessão finalizada sem DataFim (QA-API-03)](../evidencias/backend/QA-API-03-consulta-sessao-por-id.png)

**Recomendação:** ajustar o seed para gravar `DataFim` nas sessões finalizadas e corrigir os registros já existentes.

---

### DEF-BE-06 — Resposta de contingência retornada com HTTP 200

**Descrição:**
Quando o serviço Gemini retorna os erros 429 (limite de requisições) ou 503 (pico de acessos), o `GeminiService` devolve um texto de contingência como resposta normal. O endpoint `POST /api/Chatbot/enviar` responde HTTP 200 nesses casos.

No QA-API-06, não foi possível confirmar uma resposta real do Gemini.

**Impacto:**
Um cliente que consome a API não consegue diferenciar uma resposta gerada pela IA de uma mensagem de indisponibilidade só pelo código HTTP.

**Severidade:** Média.

**Origem:** testes funcionais (QA-API-06) e análise estática de `GeminiService.cs`.

**Evidência:**

![Resposta de contingência do Gemini (QA-API-06)](../evidencias/backend/QA-API-06-envio-mensagem-chatbot.png)

**Recomendação:** retornar um código de erro apropriado (por exemplo, 429 ou 503) para essas situações, com um campo que identifique a resposta de contingência, e validar uma resposta real do Gemini em nova execução.

---

### DEF-BE-07 — Segredos e configurações sensíveis no código-fonte

**Descrição:**
A análise estática da branch `dev` identificou:

- credenciais padrão do administrador definidas em `DbInitializer.cs`, criadas automaticamente quando não existe administrador cadastrado;
- chave de assinatura do JWT fixa em `Program.cs` e duplicada em `AuthController.cs`;
- senha do banco de dados fixa em `appsettings.json` e `docker-compose.yml`;
- chave da API Gemini enviada como parâmetro na URL (`GeminiService.cs`), o que aumenta o risco de exposição em registros de requisições;
- Swagger habilitado em todos os ambientes e política CORS que aceita qualquer origem, cabeçalho e método.

Os valores dos segredos não são reproduzidos neste relatório.

**Impacto:**
Se o ambiente publicado usa esses mesmos valores, um terceiro com acesso ao repositório poderia autenticar como administrador ou forjar tokens válidos.

**Severidade:** Alta.

**Origem:** análise estática da branch `dev`.

**Situação:** os itens foram identificados por análise estática. Ainda não foi verificado se o ambiente publicado usa essas configurações.

**Recomendação:** mover todos os segredos para variáveis de ambiente, trocar as credenciais e a chave JWT em todos os ambientes, restringir o Swagger e a política CORS ao ambiente de desenvolvimento, e enviar a chave Gemini em cabeçalho.

---

### DEF-BE-08 — Falha na inicialização do banco não interrompe a aplicação

**Descrição:**
Erros durante a execução das migrations e da carga inicial de dados são capturados e apenas registrados no console. A aplicação continua iniciando mesmo com o banco indisponível ou com migrations pendentes.

**Impacto:**
A aplicação pode aparentar estar saudável sem que o banco esteja pronto, dificultando o diagnóstico.

**Severidade:** Média.

**Origem:** análise estática de `Program.cs`.

**Recomendação:** interromper a inicialização quando a migração falhar, ou expor um endpoint de saúde que verifique a conexão com o banco.

---

### DEF-BE-09 — Mensagem com ID do WhatsApp duplicado retorna HTTP 500

**Descrição:**
O índice único de `id_mensagem_whatsapp` impede o registro de duplicidade, mas a exceção do banco não é tratada em `RegistrarMensagemAsync`. A requisição termina em erro interno em vez de uma resposta de conflito.

**Impacto:**
O cliente da API recebe erro interno para uma situação previsível, o que pode mascarar falhas reais do servidor.

**Severidade:** Média.

**Origem:** teste funcional (QA-API-17) e análise estática de `SessaoService.cs` e `ChatbotController.cs`.

**Evidência:**

![Registro de mensagem com ID do WhatsApp duplicado (QA-API-17)](../evidencias/backend/QA-API-17-mensagem-id-whatsapp-duplicado.png)

**Recomendação:**
Capturar `DbUpdateException` com código `23505` e retornar HTTP 409 com mensagem específica.

---

### DEF-BE-10 — Chave Gemini não chega ao container Docker

**Descrição:**
O `docker-compose.yml` não repassa `Gemini__ApiKey` ao serviço `api`, e não há `env_file`. O `appsettings.Development.json` tem o valor vazio, e o compose define `ASPNETCORE_ENVIRONMENT=Development`. Assim, o container usa chave vazia, e chamadas ao Gemini falham.

O `.env` descrito no README só serve para substituição de variáveis no compose. Ele não entra no ambiente do container.

**Impacto:**
No ambiente Docker, o endpoint `POST /api/Chatbot/enviar` não consegue gerar resposta real. Isso afeta a entrega da Sprint 6, que exige o sistema funcionando só com Docker.

**Severidade:** Média.

**Origem:** análise estática de `docker-compose.yml`, `appsettings.Development.json` e do README.

**Situação:** confirmado por código. Falta confirmar com `docker compose up --build` a partir de clone novo.

**Recomendação:** passar a chave pelo compose (`environment` ou `env_file`) e documentar a variável corretamente no README.

---

### DEF-BE-11 — Data de finalização não é limpa ao reabrir a sessão

**Descrição:**
Ao voltar uma sessão `FINALIZADA` para `EM_ANDAMENTO`, o método `AtualizarStatusSessaoAsync` altera apenas o status. A `dataFim` anterior permanece preenchida. Confirmado no QA-API-18: a sessão está `EM_ANDAMENTO` com `dataFim` `2026-11-30T22:40:40Z`.

**Impacto:**
Uma sessão em atendimento aparece com data de encerramento, o que distorce a duração dos atendimentos e pode confundir quem consulta o histórico.

**Severidade:** Média.

**Origem:** teste funcional (QA-API-18) e análise estática de `SessaoService.cs`.

**Evidência:**

![Consulta após reabertura (QA-API-18)](../evidencias/backend/QA-API-18C-consulta-apos-reabertura-get.png)

**Recomendação:**
Limpar `DataFim` quando o status não for `FINALIZADA`.

---

### DEF-BE-12 — Consulta de mensagens de sessão inexistente retorna lista vazia

**Descrição:**
`GET /api/Chatbot/sessoes/{sessaoId}/mensagens` filtra o histórico pelo identificador, sem verificar se a sessão existe. Para uma sessão inexistente, a API retorna HTTP 200 com `[]`. Confirmado no QA-API-19.

**Impacto:**
Quem consome a API não consegue diferenciar "sessão sem mensagens" de "sessão que não existe". Um identificador digitado errado parece um atendimento vazio.

**Severidade:** Baixa.

**Origem:** teste funcional (QA-API-19) e análise estática de `SessaoService.cs`.

**Evidência:**

![Consulta de mensagens de sessão inexistente (QA-API-19)](../evidencias/backend/QA-API-19-mensagens-sessao-inexistente.png)

**Recomendação:**
Verificar a existência da sessão antes de consultar o histórico e retornar HTTP 404 quando ela não existir.

---

### Observações

Itens levantados na análise estática ou no relatório de apoio.

- **Endpoints ausentes (BE-05):** confirmado por código. Não existem rotas para recuperação de senha, perfil, transferência e assumir atendimento.
- **Ausência de testes automatizados (BE-06):** confirmado por código. A estrutura do repositório não tem projeto de testes.
- **Bloqueio após tentativas de login (BE-07):** confirmado por código. Não há contador nem bloqueio no `AuthController`. Pendente de teste rápido.
- **Expiração por inatividade (BE-07):** confirmado por código. O token expira em 2 horas fixas e não há renovação.
- **Matriz de permissões (BE-08):** confirmado por código, com ressalva. O único perfil existente é ADMIN, então a matriz não pode ser verificada.
- **Paginação e filtros (BE-10):** confirmado por código. Nenhuma rota de consulta recebe parâmetros de paginação ou filtro.
- **Dados de seed (BE-15):** confirmado por código. O seed cria 10 clientes, 10 sessões `FINALIZADA` sem `DataFim` e mensagens sintéticas. Não há sessões em andamento de demonstração.

---

## 8. Pendências

1. Bloqueio de login (BE-07): cinco tentativas com senha errada, depois uma com a senha correta. Se o login correto funcionar, o bloqueio está ausente.
2. Credenciais padrão (BE-03): login com as credenciais do seed no ambiente publicado. Só fazer com autorização da equipe. Registrar o resultado sem reproduzir a senha no relatório.
3. Docker (DEF-BE-10): `docker compose up --build` a partir de clone novo, seguido de `POST /api/Chatbot/enviar`.

---

## 9. Considerações Finais

Os testes funcionais de autenticação, controle de acesso, clientes, sessões, mensagens e persistência da data de finalização apresentaram, na maioria dos casos, o comportamento esperado. As rotas protegidas recusam acesso sem token, e os principais erros de validação são tratados corretamente.

Foram identificados defeitos relevantes: aceitação de status de sessão inválido (DEF-BE-01), mensagem incorreta para duplicidade de identificador (DEF-BE-02), sessão finalizada sem data de finalização (DEF-BE-05) resposta de contingência retornada com HTTP 200 (DEF-BE-06) e registro de mensagem com ID duplicado retornando HTTP 500 (DEF-BE-09). Os problemas de segurança levantados na análise estática (DEF-BE-07) exigem atenção antes da entrega, independentemente da validação funcional. A chave Gemini não chega ao container Docker (DEF-BE-10), o que pode impedir a entrega da Sprint 6 se não for corrigida.

Os resultados não representam a conclusão da auditoria integral do backend. As pendências listadas na seção 8 devem ser executadas antes da validação final.

**Resultado final: ⚠️ Validação parcial — funcionalidades principais aprovadas com ressalvas; 5 casos reprovados, 12 defeitos registrados, 1 caso não executado.**
