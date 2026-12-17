# Transferência de Conhecimento (KT) — Frontend (v1.0)

## 1. Arquitetura e Estrutura

O frontend é uma aplicação web administrativa desenvolvida com **React 19**, **JavaScript**, **Vite** e **Tailwind CSS 4**. A navegação utiliza **React Router DOM**, e as chamadas ao backend ficam centralizadas em `src/services/api.js`.

```text
frontend/
├── public/imagens/          # Logos, ícones e imagens
├── src/
│   ├── components/          # Componentes reutilizáveis
│   ├── layouts/             # Estruturas compartilhadas das páginas
│   ├── pages/               # Páginas da aplicação
│   ├── services/api.js      # Comunicação com a API
│   ├── App.jsx              # Rotas
│   ├── main.jsx             # Inicialização do React e BrowserRouter
│   └── index.css            # Estilos globais e fontes
├── package.json             # Dependências e scripts
├── vite.config.js           # Configuração do Vite
└── vercel.json              # Regras de navegação do SPA
```

A interface utiliza classes responsivas do Tailwind CSS para adaptar as páginas a diferentes tamanhos de tela.

## 2. Páginas e Rotas

As rotas são configuradas em `src/App.jsx`. O `BrowserRouter` é inicializado em `src/main.jsx`.

| Rota | Página | Função principal |
|---|---|---|
| `/login` | `Login.jsx` | Autentica o administrador e inicia a sessão no painel. |
| `/dashboard` | `Dashboard.jsx` | Exibe indicadores, lista clientes e oferece ações sobre cada cadastro. |
| `/atendimento/:id` | `AtendimentoDetalhe.jsx` | Exibe os dados da sessão e o histórico; permite assumir o atendimento quando disponível. |
| `/perfil` | `Perfil.jsx` | Consulta e atualiza o e-mail e o telefone do administrador. |
| `/esqsenha` | `Esq-Senha.jsx` | Conduz a recuperação de senha por telefone, código e nova senha. |
| `/conexao-whatsapp` | `ConexaoWhatsApp.jsx` | Exibe o estado da conexão, o QR Code e a opção de reiniciar a conexão. |
| `/` | — | Redireciona para `/login`. |

Rotas não reconhecidas exibem uma mensagem de página não encontrada.

### Fluxos principais

- **Dashboard:** os indicadores são calculados a partir dos clientes retornados pela API. A lista permite abrir o histórico, acessar o WhatsApp do cliente e solicitar sua exclusão.
- **Atendimento:** a tela consulta a sessão e suas mensagens. Quando o estado é `AGUARDANDO_HUMANO`, permite solicitar a transferência para atendimento humano.
- **Perfil:** os formulários validam e enviam alterações de e-mail e telefone, exibindo o resultado retornado pela API.
- **Recuperação de senha:** o usuário informa o telefone, valida o código de seis dígitos e cadastra uma nova senha com pelo menos oito caracteres.
- **Conexão WhatsApp:** o estado é consultado a cada cinco segundos. Quando há um QR Code disponível e o estado é `AGUARDANDO_QR`, a biblioteca `qrcode` gera a imagem para leitura no celular.

## 3. Componentes Reutilizáveis

Os componentes compartilhados estão em `src/components/`.

| Componente | Responsabilidade |
|---|---|
| `BaseHeader.jsx` | Cabeçalho administrativo, saudação e menu de navegação. |
| `BaseBackButton.jsx` | Botão de retorno para a rota configurada. |
| `BaseButton.jsx` | Botão reutilizável com variantes visuais. |
| `BaseInput.jsx` | Campo de entrada reutilizável. |
| `BaseClientCard.jsx` | Cartão de cliente com ações de consulta, WhatsApp e exclusão. |
| `BaseStatCard.jsx` | Apresentação de indicadores do dashboard. |

Ao implementar novas telas, reutilize esses componentes quando o comportamento e a apresentação forem compatíveis.

## 4. Comunicação com a API

As chamadas HTTP ficam em `src/services/api.js`. A URL base é definida por `VITE_API_URL`; quando a variável não está configurada, o serviço utiliza o hostname atual na porta `8080`.

O arquivo organiza as chamadas pelos seguintes grupos:

| Grupo | Prefixo | Operações utilizadas ou disponibilizadas pelo serviço |
|---|---|---|
| Chatbot | `/api/Chatbot` | Consulta de clientes, sessões e mensagens; criação de sessão e envio de mensagem. |
| Autenticação | `/api/Auth` | Login, consulta e atualização de perfil, solicitação e validação de recuperação e redefinição de senha. |
| Sessões | `/api/Sessao` | Solicitação para assumir um atendimento. |
| Clientes | `/api/Clientes` | Exclusão de cliente. |
| WhatsApp | `/api/WhatsApp` | Consulta do estado da conexão e solicitação de reinicialização. |

O serviço `getHeaders()` inclui o token armazenado no `localStorage` no cabeçalho `Authorization` quando disponível. A função `tratarResposta()` centraliza o tratamento de erros HTTP e, em caso de resposta `401`, remove o token e redireciona para `/login`.

## 5. Execução e Verificação

### Pré-requisitos

- Node.js e npm instalados.
- Git instalado.
- Backend em execução e acessível pelo frontend.

### Executar localmente

Na raiz do repositório:

```bash
cd frontend
npm install
npm run dev
```

Para apontar o frontend para um backend em outro endereço, configure `VITE_API_URL` com a URL base da API.

### Verificar e gerar o build

```bash
npm run lint
npm run build
npm run preview
```

O build de produção é gerado na pasta `dist/`. O `package.json` não define um script `test`; a verificação automatizada disponível por script é o ESLint (`npm run lint`).

## 6. Manutenção e Evolução

Para adicionar uma funcionalidade que envolva uma nova página:

1. Crie o componente da página em `src/pages/`.
2. Registre a rota em `src/App.jsx`.
3. Se houver comunicação com o backend, implemente a chamada correspondente em `src/services/api.js`, reutilizando o tratamento de respostas existente.
4. Reutilize componentes de `src/components/` quando forem adequados.
5. Execute `npm run lint` e `npm run build` e valide o fluxo com o backend disponível.
