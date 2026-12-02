# Relatório de Testes — Issue #139: Perfil do administrador

## 1. Identificação

- **Issue:** #139 — [Backend] Finalizando correções no perfil adm
- **Branch testada:** `refactor/139-atualização-perfil-adm`
- **Commit testado:** (preencher com `git rev-parse --short HEAD`)
- **Ambiente:** Docker local (`docker compose up --build` em `ChatbotBackend`), Windows
- **Responsável pelos testes:** QA
- **Data da execução:** 02/12/2026
- **Resultado final:** 6 casos aprovados e 2 reprovados.

---

## 2. Objetivo

Validar as alterações de perfil do administrador da issue #139, verificando a consulta e atualização dos dados, a persistência de e-mail e telefone, a conexão com o PostgreSQL e a aplicação da migration correspondente.

---

## 3. Critérios de aceitação da issue

- [x] Conexão com o PostgreSQL e migrations aplicadas.
- [x] Rotas de perfil do administrador atualizadas e testadas via Swagger.

**Nota:** a persistência dos dados também foi verificada por meio do QA-PER-03, que valida a permanência do telefone após a reinicialização dos containers. Embora não apareça como critério formal de aceite, essa verificação está relacionada ao objetivo da issue de resolver a persistência dos dados do administrador.

**Observação da issue:** "Desenvolvimento inicial concluído localmente via Docker. Resolve um requisito faltante RF25." O requisito corresponde ao RF025 do Documento de Requisitos.

---

## 4. Requisitos de referência

| Requisito | O que define | Casos relacionados |
|---|---|---|
| RF025 | Perfil do administrador com nome, e-mail e telefone, que ele pode visualizar e editar | QA-PER-01 a 06 e QA-PER-08 |
| RF018 | Login por e-mail e senha | QA-PER-04 e QA-PER-06 |
| RNF014 | Controle de acesso | QA-PER-07 |

---

## 5. Escopo

Foram testadas as rotas `GET /api/Auth/perfil` e `PUT /api/Auth/perfil`, o campo `Telefone` da entidade `Administrador` e a migration `AdicionarTelefoneAdministrador`.

---

## 6. Casos de Teste

### QA-PER-01 — Consulta do perfil atual

**Objetivo:** verificar se o perfil do administrador autenticado é retornado.

**Procedimento:**

1. `POST /api/Auth/login` com o e-mail e a senha do administrador.
2. Clicar em **Authorize** no Swagger e informar `Bearer <token>`.
3. Executar `GET /api/Auth/perfil`.

**Resultado esperado:** HTTP 200, com `id`, `nome`, `email`, `telefone` (nulo) e `dataCriacao`.

**Resultado obtido:** HTTP 200, com o corpo:

```json
{
  "id": "18d69988-db99-4745-b657-0df2452fcec8",
  "nome": "Administrador Master",
  "email": "admin@personal.com",
  "telefone": null,
  "dataCriacao": "2026-12-02T14:45:30.033904Z"
}
```

**Status:** ✅ Aprovado

**Evidência:**

![QA-PER-01 — Consulta do perfil](../evidencias/issue-139/QA-PER-01-consulta-perfil.png)

---

### QA-PER-02 — Atualização do telefone

**Objetivo:** verificar se o telefone é aceito pelo `PUT /api/Auth/perfil`.

**Procedimento:**

1. Executar `PUT /api/Auth/perfil` com `nome`, `email` (os mesmos atuais) e `telefone: "11999998888"`.
2. Executar `GET /api/Auth/perfil`.

**Resultado esperado:** HTTP 200 no `PUT`. No `GET`, o telefone aparece.

**Resultado obtido:**

- `PUT`: HTTP 200, com a mensagem `Perfil atualizado com sucesso!` e `telefone: "11999998888"`.
- `GET` de confirmação: HTTP 200, com o corpo abaixo.

```json
{
  "id": "18d69988-db99-4745-b657-0df2452fcec8",
  "nome": "Administrador Master",
  "email": "admin@personal.com",
  "telefone": "11999998888",
  "dataCriacao": "2026-12-02T14:45:30.033904Z"
}
```

**Status:** ✅ Aprovado

**Evidências:**

![QA-PER-02 — Atualização do telefone](../evidencias/issue-139/QA-PER-02-atualizacao-telefone.png)

![QA-PER-02 — Confirmação pelo GET](../evidencias/issue-139/QA-PER-02-confirmacao-get.png)

---

### QA-PER-03 — Persistência após reinício do container

**Objetivo:** verificar se o telefone permanece gravado no banco após reinício dos containers.

**Procedimento:**

1. Com o telefone gravado (QA-PER-02), executar `docker compose down`.
2. Executar `docker compose up`.
3. Fazer login e executar `GET /api/Auth/perfil`.

**Resultado esperado:** o login funciona e o telefone continua preenchido.

**Resultado obtido:** HTTP 200, com o telefone `11999998888` preservado após o reinício.

```json
{
  "id": "18d69988-db99-4745-b657-0df2452fcec8",
  "nome": "Administrador Master",
  "email": "admin@personal.com",
  "telefone": "11999998888",
  "dataCriacao": "2026-12-02T14:45:30.033904Z"
}
```

**Status:** ✅ Aprovado

**Evidência:**

![QA-PER-03 — Persistência após reinício](../evidencias/issue-139/QA-PER-03-persistencia-reinicio.png)

---

### QA-PER-04 — Atualização com e-mail vazio

**Objetivo:** verificar se a API impede a gravação de e-mail vazio.

**Procedimento:**

1. Executar `PUT /api/Auth/perfil` com `email: ""`.
2. Verificar o código HTTP.
3. Tentar login com o e-mail anterior.

**Resultado esperado:** HTTP 400. O login com o e-mail anterior deve continuar válido.

**Resultado obtido:**

- `PUT`: HTTP 200. A API gravou o e-mail vazio (`"email": ""` na resposta).
- Login com `email: ""`: HTTP 400, com a mensagem `E-mail e senha são obrigatórios.`.
- Login com o e-mail anterior (`admin@personal.com`) e a senha correta: HTTP 401, com a mensagem `Usuário ou senha inválidos.`. Confirma que o administrador ficou sem acesso com o e-mail cadastrado.
- Restauração: o e-mail original foi regravado por `PUT` e o login voltou a retornar HTTP 200.

**Status:** ❌ Reprovado

**Defeito relacionado:** DEF-139-01

**Evidências:**

![QA-PER-04 — E-mail vazio](../evidencias/issue-139/QA-PER-04-email-vazio.png)

![QA-PER-04 — Login bloqueado](../evidencias/issue-139/QA-PER-04-login-bloqueado.png)

---

### QA-PER-05 — Atualização com telefone acima do limite

**Objetivo:** verificar a validação do tamanho do telefone (máximo de 20 caracteres no banco).

**Procedimento:**

1. Executar `PUT /api/Auth/perfil` com `telefone` de 30 caracteres: `"123456789012345678901234567890"`.
2. Verificar o código HTTP e a mensagem.

**Resultado esperado:** HTTP 400, informando o limite de caracteres.

**Resultado obtido:** HTTP 500. O DTO não valida o tamanho, então o valor chegou ao PostgreSQL e foi rejeitado com `22001: value too long for type character varying(20)`, em `AuthController.AtualizarPerfil` (`AuthController.cs`, linha 134). O erro não foi tratado e o cliente recebeu a falha do servidor, e não uma mensagem de validação.

**Status:** ❌ Reprovado

**Defeito relacionado:** DEF-139-02

**Evidência:**

![QA-PER-05 — Telefone acima do limite](../evidencias/issue-139/QA-PER-05-telefone-longo.png)

---

### QA-PER-06 — Login com e-mail alterado

**Objetivo:** verificar se o login usa o e-mail novo após a alteração e deixa de aceitar o antigo.

**Procedimento:**

1. Executar `PUT /api/Auth/perfil` com o e-mail `admin.teste@personal.com`.
2. Fazer login com o e-mail novo.
3. Fazer login com o e-mail antigo (`admin@personal.com`).
4. Restaurar o e-mail original com outro `PUT`.

**Resultado esperado:** o login com o e-mail novo retorna 200 e o login com o antigo retorna 401.

**Resultado obtido:**

- Login com `admin.teste@personal.com`: HTTP 200, com a mensagem `Login realizado com sucesso!`.
- Login com `admin@personal.com`: HTTP 401.
- E-mail original restaurado ao final do teste.

**Status:** ✅ Aprovado

**Evidências:**

![QA-PER-06 — Login com e-mail novo](../evidencias/issue-139/QA-PER-06-login-email-novo.png)

![QA-PER-06 — Login com e-mail antigo](../evidencias/issue-139/QA-PER-06-login-email-antigo.png)

---

### QA-PER-07 — Acesso ao perfil sem token

**Objetivo:** verificar se as rotas de perfil exigem autenticação.

**Procedimento:**

1. No Swagger, remover o token (**Authorize** e depois **Logout**).
2. Executar `GET /api/Auth/perfil`.
3. Executar `PUT /api/Auth/perfil` com um corpo válido.

**Resultado esperado:** HTTP 401 nos dois casos.

**Resultado obtido:**

- `GET /api/Auth/perfil`: HTTP 401 — Unauthorized.
- `PUT /api/Auth/perfil`: HTTP 401 — Unauthorized.

As duas requisições foram bloqueadas pela API por ausência de autenticação.

**Status:** ✅ Aprovado

**Evidências:**

![QA-PER-07 — GET sem token](../evidencias/issue-139/QA-PER-07-get-perfil-sem-token.png)

![QA-PER-07 — PUT sem token](../evidencias/issue-139/QA-PER-07-put-perfil-sem-token.png)

---

### QA-PER-08 — Migration aplicada

**Objetivo:** verificar se a coluna `Telefone` existe na tabela de administradores.

**Procedimento:**

1. Executar `docker exec -it chatbotbackend-db-1 psql -U postgres -d chatbot_db -c '\d "Administradores"'`.
2. Verificar a coluna `Telefone` (`character varying(20)`, nullable).
3. Verificar nos logs do `api` a aplicação da migration.

**Resultado esperado:** a coluna existe, e não há erro durante a aplicação da migration.

**Resultado obtido:**

- A tabela `Administradores` apresenta a coluna `Telefone`.
- Tipo: `character varying(20)`.
- Nullable: sim.
- Os logs confirmam a aplicação da migration `20261202030048_AdicionarTelefoneAdministrador`.
- Foi executado o comando `ALTER TABLE "Administradores" ADD "Telefone" character varying(20);`.
- Em uma inicialização posterior, o Entity Framework informou: `No migrations were applied. The database is already up to date.`
- Não foram identificados erros durante a aplicação da migration.

**Status:** ✅ Aprovado

**Evidências:**

![QA-PER-08 — Coluna Telefone no banco](../evidencias/issue-139/QA-PER-08-coluna-telefone-no-banco.png)

![QA-PER-08 — Logs da migration](../evidencias/issue-139/QA-PER-08-logs-migration.png)

---

## 7. Defeitos

### DEF-139-01 — E-mail vazio aceito no perfil

- **Caso:** QA-PER-04
- **Requisitos violados:** RF025 (edição do perfil) e RF018 (login por e-mail e senha)
- **Descrição:** `PUT /api/Auth/perfil` aceita `email: ""` e grava o valor. O DTO não tem validação de obrigatoriedade.
- **Impacto:** o administrador fica sem conseguir autenticar pelo e-mail cadastrado (login com o e-mail antigo retorna 401). Só é possível recuperar o acesso com o token que já estava válido, ou alterando o banco.
- **Severidade:** Alta
- **Status:** confirmado
- **Recomendação:** validar `Nome` e `Email` no DTO (`[Required]`, `[EmailAddress]`) e retornar 400 quando vierem vazios.

### DEF-139-02 — Telefone acima do limite gera erro não tratado

- **Caso:** QA-PER-05
- **Requisito violado:** RF025 (edição do perfil)
- **Descrição:** `PUT /api/Auth/perfil` com telefone de mais de 20 caracteres retorna HTTP 500. A coluna é `varchar(20)`, o DTO não limita o tamanho e a exceção do banco (`DbUpdateException`) não é tratada.
- **Impacto:** o usuário recebe uma falha do servidor em vez de uma mensagem clara. Em ambiente de desenvolvimento, a resposta expõe a pilha de execução.
- **Severidade:** Média
- **Status:** confirmado
- **Recomendação:** limitar o tamanho no DTO (`[MaxLength(20)]`) e devolver 400 com a mensagem do limite. Vale também validar o formato do telefone.

---

## 8. Observações

- **Token em log:** o log colado durante o QA-PER-05 trazia o cabeçalho `Authorization` com o token completo. O ambiente é local e o token expira em 2 horas, mas logs e prints não devem ser compartilhados com o token visível.
- **Pilha de execução exposta:** a resposta do erro 500 mostra a pilha completa. Isso é esperado em desenvolvimento, mas deve ser verificado se o ambiente de produção utiliza uma configuração diferente de `ASPNETCORE_ENVIRONMENT=Development`.
- **Evidências:** as capturas dos testes estão organizadas em `docs/qa/evidencias/issue-139/`, utilizando os nomes indicados em cada caso. Tokens de autenticação devem ser ocultados antes de compartilhar as imagens.

---

## 9. Resumo

- **Casos executados:** 8 de 8
- **Aprovados:** 6 (QA-PER-01, QA-PER-02, QA-PER-03, QA-PER-06, QA-PER-07, QA-PER-08)
- **Reprovados:** 2 (QA-PER-04, QA-PER-05)
- **Não executados:** 0
- **Defeitos confirmados:** 2 (DEF-139-01, severidade alta; DEF-139-02, severidade média)

## 10. Conclusão

Os testes demonstraram que as funcionalidades de consulta e atualização do perfil do administrador estão operacionais, incluindo a persistência do telefone após a reinicialização dos containers, a autenticação após alteração do e-mail, o controle de acesso às rotas protegidas e a aplicação da migration correspondente.

Entretanto, foram identificados dois defeitos de validação no endpoint `PUT /api/Auth/perfil`:

- A API permite a atualização do perfil com e-mail vazio, o que pode impedir o administrador de realizar login com o endereço anteriormente cadastrado.
- A API não valida adequadamente o limite de caracteres do telefone, provocando erro HTTP 500 em vez de uma resposta de validação.

Portanto, seis dos oito casos foram aprovados e dois foram reprovados. A issue permanece pendente de correção dos defeitos DEF-139-01 e DEF-139-02.
