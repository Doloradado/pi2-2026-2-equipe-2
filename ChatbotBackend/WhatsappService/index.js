import makeWASocket, {
  useMultiFileAuthState,
  DisconnectReason,
} from "@whiskeysockets/baileys";

import qrcode from "qrcode-terminal";
import { Boom } from "@hapi/boom";
import pino from "pino";
import { timingSafeEqual, randomUUID } from "node:crypto";
import { createServer } from "node:http";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";

const logger = pino({ level: "silent" });

const API_CHATBOT =
  process.env.CHATBOTIA_URL || "http://chatbotia:8000/api/chat";

const BACKEND_API_URL = process.env.BACKEND_API_URL || "http://api:8080";

const BACKEND_API_KEY = process.env.BACKEND_API_KEY || "";

const DIRETORIO_AUTENTICACAO = "auth_info_baileys";
const ARQUIVO_SESSAO_ATIVA = path.join(
  DIRETORIO_AUTENTICACAO,
  ".active_auth_session",
);

let diretorioAutenticacaoAtivo = DIRETORIO_AUTENTICACAO;

let socketWhatsApp = null;
let reinicioConexaoEmAndamento = false;

// Estado temporário da conexão, consultado pelo Backend para disponibilizar
// o QR Code e informar ao frontend se o WhatsApp já está conectado.
let estadoConexaoWhatsApp = "INICIANDO";
let qrCodeAtual = null;
let conexaoAtualizadaEm = new Date().toISOString();

function atualizarEstadoConexao(estado, qrCode = null) {
  estadoConexaoWhatsApp = estado;
  qrCodeAtual = estado === "AGUARDANDO_QR" ? qrCode : null;
  conexaoAtualizadaEm = new Date().toISOString();
}

function obterMensagemEstadoConexao() {
  const mensagens = {
    INICIANDO: "Serviço iniciado; aguardando o estado do WhatsApp.",
    CONECTANDO: "Conectando ao WhatsApp.",
    AGUARDANDO_QR: "QR Code disponível para leitura.",
    CONECTADO: "WhatsApp conectado com sucesso.",
    RECONECTANDO: "Conexão com o WhatsApp perdida. Tentando reconectar.",
    DESCONECTADO:
      "WhatsApp desconectado. É necessário realizar uma nova autenticação.",
    ERRO: "Não foi possível iniciar a conexão com o WhatsApp.",
  };

  return mensagens[estadoConexaoWhatsApp] || "Estado de conexão desconhecido.";
}

// Recupera o diretório de autenticação utilizado anteriormente.
// Isso permite que uma nova autenticação continue válida após reiniciar
// o container ou o processo Node.js.
async function carregarDiretorioAutenticacao() {
  try {
    const nomeDiretorio = (await readFile(ARQUIVO_SESSAO_ATIVA, "utf8")).trim();

    // Aceita somente nomes de diretórios gerados internamente.
    if (!/^sessao_[a-zA-Z0-9_-]+$/.test(nomeDiretorio)) {
      throw new Error("Identificador de sessão de autenticação inválido.");
    }

    diretorioAutenticacaoAtivo = path.join(
      DIRETORIO_AUTENTICACAO,
      nomeDiretorio,
    );

    console.log(
      "Diretório de autenticação recuperado:",
      diretorioAutenticacaoAtivo,
    );
  } catch (erro) {
    if (erro.code !== "ENOENT") {
      throw erro;
    }

    // Compatibilidade com a autenticação antiga, que utilizava
    // diretamente a pasta auth_info_baileys.
    diretorioAutenticacaoAtivo = DIRETORIO_AUTENTICACAO;

    console.log(
      "Utilizando diretório de autenticação existente:",
      diretorioAutenticacaoAtivo,
    );
  }
}

// Cria um novo diretório de autenticação sem remover ou renomear
// auth_info_baileys, que pode ser um volume montado pelo Docker.
async function prepararNovaAutenticacao() {
  const nomeDiretorio = `sessao_${Date.now()}_${randomUUID()}`;

  const novoDiretorio = path.join(DIRETORIO_AUTENTICACAO, nomeDiretorio);

  await mkdir(novoDiretorio, {
    recursive: true,
  });

  // Persiste a identificação da nova sessão para os próximos reinícios.
  await writeFile(ARQUIVO_SESSAO_ATIVA, nomeDiretorio, "utf8");

  diretorioAutenticacaoAtivo = novoDiretorio;

  console.log(
    "Novo diretório de autenticação preparado:",
    diretorioAutenticacaoAtivo,
  );
}

const filas = new Map();

function responder(res, status, mensagem) {
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
  });

  res.end(JSON.stringify({ mensagem }));
}

function responderJson(res, status, dados) {
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store, no-cache, must-revalidate",
    Pragma: "no-cache",
  });

  res.end(JSON.stringify(dados));
}

function validarChaveBackend(req) {
  const chaveRecebida = req.headers["x-chatbotia-key"];

  if (!BACKEND_API_KEY || typeof chaveRecebida !== "string") {
    return false;
  }

  const recebida = Buffer.from(chaveRecebida);
  const esperada = Buffer.from(BACKEND_API_KEY);

  return (
    recebida.length === esperada.length && timingSafeEqual(recebida, esperada)
  );
}

async function lerCorpo(req, limite = 10240) {
  let corpo = "";

  for await (const parte of req) {
    corpo += parte;

    if (Buffer.byteLength(corpo, "utf8") > limite) {
      throw new Error("REQUISICAO_MUITO_GRANDE");
    }
  }

  try {
    return JSON.parse(corpo);
  } catch {
    throw new Error("JSON_INVALIDO");
  }
}

function normalizarTelefone(telefone) {
  return String(telefone || "").replace(/\D/g, "");
}

async function requisicaoBackend(caminho, opcoes = {}) {
  const resposta = await fetch(`${BACKEND_API_URL}${caminho}`, {
    ...opcoes,
    headers: {
      "Content-Type": "application/json",
      "X-ChatbotIA-Key": BACKEND_API_KEY,
      ...opcoes.headers,
    },
    signal: AbortSignal.timeout(15000),
  });

  let dados = {};

  try {
    dados = await resposta.json();
  } catch {
    dados = {};
  }

  if (!resposta.ok) {
    const mensagem =
      dados.mensagem ||
      `Erro HTTP ${resposta.status} ao comunicar com o Backend.`;

    const erro = new Error(mensagem);
    erro.status = resposta.status;
    erro.dados = dados;

    throw erro;
  }

  return dados;
}

// Localiza ou cria a sessão pelo telefone no PostgreSQL.
async function obterSessao(telefone) {
  const telefoneNormalizado = normalizarTelefone(telefone);

  if (telefoneNormalizado.length < 10 || telefoneNormalizado.length > 15) {
    throw new Error("Telefone inválido para localizar o atendimento.");
  }

  const dados = await requisicaoBackend("/api/WhatsApp/sessao", {
    method: "POST",
    body: JSON.stringify({
      telefone: telefoneNormalizado,
    }),
  });

  if (!dados.sessionId) {
    throw new Error("O Backend não retornou o ID da sessão.");
  }

  return dados;
}

async function consultarStatusSessao(sessionId) {
  return await requisicaoBackend(
    `/api/WhatsApp/sessao/${encodeURIComponent(sessionId)}/status`,
    {
      method: "GET",
    },
  );
}

async function consultarContatoSessao(sessionId) {
  return await requisicaoBackend(
    `/api/WhatsApp/sessao/${encodeURIComponent(sessionId)}/contato`,
    {
      method: "GET",
    },
  );
}

// Registra mensagens e identifica duplicidades.
async function registrarMensagemNoBackend({
  sessionId,
  idMensagemWhatsapp,
  remetente,
  conteudo,
  tipoMidia = "TEXTO",
}) {
  try {
    const dados = await requisicaoBackend("/api/WhatsApp/mensagem", {
      method: "POST",
      body: JSON.stringify({
        sessionId,
        idMensagemWhatsapp: idMensagemWhatsapp || null,
        remetente,
        conteudo,
        tipoMidia,
      }),
    });

    if (dados.duplicada) {
      console.log(
        `Mensagem duplicada ignorada: ${remetente} - ${
          idMensagemWhatsapp || "sem ID"
        }`,
      );

      return {
        sucesso: true,
        duplicada: true,
      };
    }

    console.log(
      `Mensagem registrada no histórico: ${remetente} - ${
        idMensagemWhatsapp || "sem ID"
      }`,
    );

    return {
      sucesso: true,
      duplicada: false,
    };
  } catch (erro) {
    console.error(`Falha ao registrar mensagem (${remetente}):`, erro.message);

    return {
      sucesso: false,
      duplicada: false,
    };
  }
}

const servidor = createServer(async (req, res) => {
  // Solicita uma nova autenticação do WhatsApp.
  // Esta rota só pode ser acessada pelo Backend.
  if (req.method === "POST" && req.url === "/conexao/reiniciar") {
    if (!validarChaveBackend(req)) {
      return responder(res, 401, "Chave de acesso inválida.");
    }

    if (reinicioConexaoEmAndamento) {
      return responderJson(res, 409, {
        mensagem: "Já existe uma reinicialização em andamento.",
        status: estadoConexaoWhatsApp,
      });
    }

    if (estadoConexaoWhatsApp === "AGUARDANDO_QR") {
      return responderJson(res, 200, {
        mensagem: "Já existe um QR Code aguardando leitura.",
        status: estadoConexaoWhatsApp,
        conectado: false,
        qrCode: qrCodeAtual,
      });
    }

    if (
      estadoConexaoWhatsApp !== "DESCONECTADO" &&
      estadoConexaoWhatsApp !== "ERRO"
    ) {
      return responderJson(res, 409, {
        mensagem:
          "A conexão não está em um estado que permita reinicialização.",
        status: estadoConexaoWhatsApp,
      });
    }

    reinicioConexaoEmAndamento = true;

    try {
      console.log("Solicitada nova autenticação do WhatsApp.");

      // Encerra o socket anterior, se ainda existir.
      // O evento de encerramento não poderá iniciar outra reconexão
      // enquanto a reinicialização estiver em andamento.
      const socketAnterior = socketWhatsApp;
      socketWhatsApp = null;

      if (socketAnterior) {
        try {
          socketAnterior.end(
            new Error("Conexão encerrada para iniciar nova autenticação."),
          );
        } catch (erro) {
          console.error("Erro ao encerrar socket anterior:", erro.message);
        }
      }

      // Não apaga nem renomeia auth_info_baileys.
      // Cria uma nova pasta interna para evitar EBUSY em volumes Docker.
      await prepararNovaAutenticacao();

      atualizarEstadoConexao("CONECTANDO");

      await iniciarWhatsApp();

      console.log("Nova tentativa de conexão iniciada.");

      return responderJson(res, 202, {
        mensagem:
          "Nova tentativa de conexão iniciada. Aguarde a geração do QR Code.",
        status: estadoConexaoWhatsApp,
        conectado: false,
      });
    } catch (erro) {
      atualizarEstadoConexao("ERRO");

      console.error("Erro ao reiniciar conexão do WhatsApp:", erro.message);

      return responder(res, 500, "Não foi possível reiniciar a conexão.");
    } finally {
      reinicioConexaoEmAndamento = false;
    }
  }

  // Disponibiliza o QR Code e o estado da conexão somente para o Backend.
  // O frontend deverá consultar o endpoint autenticado do Backend, nunca esta rota diretamente.
  if (req.method === "GET" && req.url === "/conexao/status") {
    if (!validarChaveBackend(req)) {
      return responder(res, 401, "Chave de acesso inválida.");
    }

    return responderJson(res, 200, {
      status: estadoConexaoWhatsApp,
      conectado: estadoConexaoWhatsApp === "CONECTADO",
      qrCode: estadoConexaoWhatsApp === "AGUARDANDO_QR" ? qrCodeAtual : null,
      atualizadoEm: conexaoAtualizadaEm,
      mensagem: obterMensagemEstadoConexao(),
    });
  }

  if (req.method === "POST" && req.url === "/atendimentos/enviar-mensagem") {
    try {
      if (!validarChaveBackend(req)) {
        return responder(res, 401, "Chave de acesso inválida.");
      }

      const dados = await lerCorpo(req);
      const { sessionId, mensagem } = dados;

      if (
        typeof sessionId !== "string" ||
        !sessionId.trim() ||
        typeof mensagem !== "string" ||
        !mensagem.trim()
      ) {
        return responder(
          res,
          400,
          "Informe o ID da sessão e o conteúdo da mensagem.",
        );
      }

      if (!socketWhatsApp) {
        return responder(res, 503, "WhatsApp não está conectado.");
      }

      const contato = await consultarContatoSessao(sessionId);
      const telefone = normalizarTelefone(contato.telefone);

      if (!telefone) {
        return responder(
          res,
          404,
          "Não foi possível identificar o telefone do cliente.",
        );
      }

      const jid = `${telefone}@s.whatsapp.net`;
      const conteudo = mensagem.trim();

      const resultado = await socketWhatsApp.sendMessage(jid, {
        text: conteudo,
      });

      const idMensagemWhatsapp = resultado?.key?.id;

      if (!idMensagemWhatsapp) {
        return responder(
          res,
          502,
          "O WhatsApp não retornou o identificador da mensagem.",
        );
      }

      // O ChatbotController registra essa mensagem no histórico.
      // Não registrar novamente aqui.

      console.log("Mensagem administrativa enviada:", telefone);

      return responderJson(res, 200, {
        mensagem: "Mensagem enviada pelo WhatsApp com sucesso.",
        sessionId,
        idMensagemWhatsapp,
      });
    } catch (erro) {
      if (erro.message === "REQUISICAO_MUITO_GRANDE") {
        return responder(res, 413, "Requisição muito grande.");
      }

      if (erro.message === "JSON_INVALIDO") {
        return responder(res, 400, "JSON inválido.");
      }

      console.error("Erro ao enviar mensagem administrativa:", erro.message);

      return responder(
        res,
        erro.status || 500,
        erro.message || "Não foi possível enviar a mensagem.",
      );
    }
  }

  if (req.method === "POST" && req.url === "/atendimentos/retomar") {
    try {
      if (!validarChaveBackend(req)) {
        return responder(res, 401, "Chave de acesso inválida.");
      }

      const dados = await lerCorpo(req);
      const sessionId = dados.sessionId;

      if (typeof sessionId !== "string" || !sessionId.trim()) {
        return responder(
          res,
          400,
          "Informe o ID da sessão para retomar o atendimento.",
        );
      }

      const resultado = await requisicaoBackend(
        `/api/WhatsApp/sessao/${encodeURIComponent(sessionId)}/retomar`,
        {
          method: "PUT",
          body: JSON.stringify({}),
        },
      );

      console.log("Atendimento retomado:", sessionId);

      return responderJson(res, 200, resultado);
    } catch (erro) {
      if (erro.message === "REQUISICAO_MUITO_GRANDE") {
        return responder(res, 413, "Requisição muito grande.");
      }

      if (erro.message === "JSON_INVALIDO") {
        return responder(res, 400, "JSON inválido.");
      }

      console.error("Erro ao retomar atendimento:", erro.message);

      return responder(
        res,
        erro.status || 500,
        erro.message || "Não foi possível retomar o atendimento.",
      );
    }
  }

  if (req.method === "POST" && req.url === "/enviar-codigo") {
    try {
      if (!validarChaveBackend(req)) {
        return responder(res, 401, "Chave de acesso inválida.");
      }

      const dados = await lerCorpo(req);
      const { telefone, codigo } = dados;

      const telefoneNormalizado = normalizarTelefone(telefone);

      if (
        telefoneNormalizado.length < 10 ||
        telefoneNormalizado.length > 15 ||
        typeof codigo !== "string" ||
        !/^\d{6}$/.test(codigo)
      ) {
        return responder(
          res,
          400,
          "Informe um telefone válido e um código de seis dígitos.",
        );
      }

      if (!socketWhatsApp) {
        return responder(res, 503, "WhatsApp não está conectado.");
      }

      const telefoneComDDI = `55${telefoneNormalizado}`;
      const jid = `${telefoneComDDI}@s.whatsapp.net`;

      await socketWhatsApp.sendMessage(jid, {
        text: `Seu código de recuperação de senha é: ${codigo}\n\nEste código expira em 5 minutos. Não compartilhe com ninguém.`,
      });

      return responder(res, 200, "Código enviado pelo WhatsApp.");
    } catch (erro) {
      if (erro.message === "REQUISICAO_MUITO_GRANDE") {
        return responder(res, 413, "Requisição muito grande.");
      }

      if (erro.message === "JSON_INVALIDO") {
        return responder(res, 400, "JSON inválido.");
      }

      console.error("Erro ao enviar código:", erro.message);

      return responder(res, 500, "Não foi possível enviar o código.");
    }
  }

  responder(res, 404, "Rota não encontrada.");
});

// Aceita somente conversas individuais.
function ehMensagemPrivada(mensagem) {
  const jid = mensagem?.key?.remoteJid;

  if (!jid || mensagem.key.fromMe) {
    return false;
  }

  if (
    jid === "status@broadcast" ||
    jid.endsWith("@g.us") ||
    jid.endsWith("@newsletter") ||
    jid.endsWith("@broadcast")
  ) {
    return false;
  }

  return jid.endsWith("@s.whatsapp.net") || jid.endsWith("@lid");
}

async function resolverJidTelefone(socket, mensagem) {
  const jid = mensagem.key.remoteJid;

  if (!jid) return null;

  const jidAlternativo = mensagem.key.remoteJidAlt;

  if (jidAlternativo?.endsWith("@s.whatsapp.net")) {
    return jidAlternativo;
  }

  if (jid.endsWith("@s.whatsapp.net")) {
    return jid;
  }

  if (jid.endsWith("@lid")) {
    try {
      const mapeamento = socket.signalRepository?.lidMapping;

      if (typeof mapeamento?.getPNForLID === "function") {
        const jidResolvido = await mapeamento.getPNForLID(jid);

        if (jidResolvido?.endsWith("@s.whatsapp.net")) {
          return jidResolvido;
        }
      }
    } catch (erro) {
      console.error("Erro ao resolver número do remetente:", erro.message);
    }
  }

  return null;
}

function extrairTexto(mensagem) {
  const conteudo = mensagem.message;

  return (
    conteudo?.conversation ||
    conteudo?.extendedTextMessage?.text ||
    conteudo?.imageMessage?.caption ||
    conteudo?.videoMessage?.caption ||
    ""
  ).trim();
}

async function processarMensagem(socket, mensagem) {
  if (!ehMensagemPrivada(mensagem)) {
    return;
  }

  const jidOriginal = mensagem.key.remoteJid;
  const texto = extrairTexto(mensagem);

  if (!texto) {
    return;
  }

  try {
    const jidTelefone = await resolverJidTelefone(socket, mensagem);

    const telefone = jidTelefone
      ? normalizarTelefone(jidTelefone.split("@")[0])
      : null;

    if (!telefone) {
      throw new Error(
        `Não foi possível identificar o número real do remetente. JID: ${jidOriginal}`,
      );
    }

    console.log(`Mensagem recebida de: ${telefone}`);
    console.log(`Mensagem: ${texto}`);

    // Localiza ou cria a sessão no PostgreSQL.
    const sessao = await obterSessao(telefone);
    const sessionId = sessao.sessionId;

    // Registra a mensagem antes de qualquer processamento.
    const registro = await registrarMensagemNoBackend({
      sessionId,
      idMensagemWhatsapp: mensagem.key?.id,
      remetente: "CLIENTE",
      conteudo: texto,
      tipoMidia: "TEXTO",
    });

    // Não processa mensagens que não foram persistidas.
    if (!registro.sucesso) {
      console.error("Mensagem não foi persistida. Processamento interrompido.");
      return;
    }

    // Impede respostas duplicadas.
    if (registro.duplicada) {
      console.log("Mensagem já processada anteriormente. Ignorando.");
      return;
    }

    // O PostgreSQL é a fonte de verdade do estado do atendimento.
    const status = await consultarStatusSessao(sessionId);

    if (
      status.statusAtendimento === "AGUARDANDO_HUMANO" ||
      status.statusAtendimento === "EM_ATENDIMENTO_HUMANO"
    ) {
      console.log(
        "Atendimento sob responsabilidade humana. Bot não responderá.",
      );

      return;
    }

    if (status.statusAtendimento !== "BOT") {
      console.log(
        "Estado de atendimento não reconhecido:",
        status.statusAtendimento,
      );

      return;
    }

    if (status.status !== "EM_ANDAMENTO") {
      console.log("Sessão não está em andamento.");
      return;
    }

    // Chama a ChatbotIA somente quando o atendimento pertence ao bot.
    const respostaApi = await fetch(API_CHATBOT, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        session_id: sessionId,
        mensagem: texto,
      }),
      signal: AbortSignal.timeout(190000),
    });

    let dados = {};

    try {
      dados = await respostaApi.json();
    } catch {
      throw new Error("A ChatbotIA retornou uma resposta inválida.");
    }

    if (!respostaApi.ok) {
      throw new Error(
        `ChatbotIA HTTP ${respostaApi.status}: ${JSON.stringify(dados)}`,
      );
    }

    if (dados.resposta) {
      const resultadoEnvio = await socket.sendMessage(jidTelefone, {
        text: dados.resposta,
      });

      // Registra a resposta enviada pelo bot.
      const registroBot = await registrarMensagemNoBackend({
        sessionId,
        idMensagemWhatsapp: resultadoEnvio?.key?.id,
        remetente: "BOT",
        conteudo: dados.resposta,
        tipoMidia: "TEXTO",
      });

      if (!registroBot.sucesso) {
        console.error(
          "A resposta foi enviada, mas não foi persistida no histórico.",
        );
      }

      console.log("Resposta automática enviada.");
    } else {
      console.error("A ChatbotIA retornou uma resposta vazia:", dados);
    }

    if (
      dados.transferencia_humana ||
      dados.status_atendimento === "AGUARDANDO_HUMANO"
    ) {
      console.log(
        "Atendimento transferido para intervenção humana no PostgreSQL.",
      );
    }
  } catch (erro) {
    console.error("Erro ao processar mensagem:", erro.message);
  }
}

function enfileirarMensagem(socket, mensagem) {
  if (!ehMensagemPrivada(mensagem)) {
    return;
  }

  const jid = mensagem.key.remoteJid;
  const anterior = filas.get(jid) || Promise.resolve();

  const atual = anterior
    .then(() => processarMensagem(socket, mensagem))
    .catch((erro) => {
      console.error("Erro na fila:", erro.message);
    });

  filas.set(jid, atual);

  atual.finally(() => {
    if (filas.get(jid) === atual) {
      filas.delete(jid);
    }
  });
}

async function iniciarWhatsApp() {
  atualizarEstadoConexao("CONECTANDO");

  // Utiliza o diretório de autenticação ativo, que pode ser o antigo
  // ou um novo diretório criado durante uma solicitação de reinicialização.
  const { state, saveCreds } = await useMultiFileAuthState(
    diretorioAutenticacaoAtivo,
  );

  const socket = makeWASocket({
    auth: state,
    logger,
    printQRInTerminal: false,
    browser: ["PI2 Chatbot", "Chrome", "1.0.0"],
  });

  socketWhatsApp = socket;

  socket.ev.on("creds.update", saveCreds);

  socket.ev.on("connection.update", (update) => {
    const { connection, lastDisconnect, qr } = update;

    // Ignora eventos de sockets antigos que já foram substituídos.
    if (socketWhatsApp !== socket) {
      return;
    }

    if (qr) {
      atualizarEstadoConexao("AGUARDANDO_QR", qr);

      console.log("\nEscaneie o QR Code com seu WhatsApp:\n");
      qrcode.generate(qr, { small: true });
    }

    if (connection === "open") {
      atualizarEstadoConexao("CONECTADO");
      console.log("WhatsApp conectado com sucesso.");
    }

    if (connection === "close") {
      socketWhatsApp = null;

      const statusCode = new Boom(lastDisconnect?.error)?.output?.statusCode;

      console.log("WhatsApp desconectado. Código:", statusCode);

      // Durante uma reinicialização solicitada pelo Backend,
      // não inicia uma reconexão automática com a autenticação antiga.
      if (reinicioConexaoEmAndamento) {
        console.log(
          "Socket anterior encerrado durante a preparação da nova autenticação.",
        );

        return;
      }

      if (statusCode !== DisconnectReason.loggedOut) {
        atualizarEstadoConexao("RECONECTANDO");
        console.log("Tentando reconectar...");

        iniciarWhatsApp().catch((erro) => {
          atualizarEstadoConexao("ERRO");
          console.error("Erro ao reconectar WhatsApp:", erro.message);
        });
      } else {
        atualizarEstadoConexao("DESCONECTADO");
        console.log("Sessão encerrada. Será necessário autenticar novamente.");
      }
    } else if (
      connection === "connecting" &&
      !qr &&
      estadoConexaoWhatsApp !== "AGUARDANDO_QR"
    ) {
      atualizarEstadoConexao("CONECTANDO");
    }
  });

  socket.ev.on("messages.upsert", ({ messages, type }) => {
    if (type !== "notify") {
      return;
    }

    for (const mensagem of messages) {
      if (!ehMensagemPrivada(mensagem)) {
        continue;
      }

      enfileirarMensagem(socket, mensagem);
    }
  });
}

async function main() {
  if (!BACKEND_API_KEY) {
    throw new Error("BACKEND_API_KEY não configurada.");
  }

  console.log("Iniciando serviço WhatsApp...");

  await mkdir(DIRETORIO_AUTENTICACAO, {
    recursive: true,
  });

  await carregarDiretorioAutenticacao();

  servidor.listen(3001, "0.0.0.0", () => {
    console.log(
      "API de conexão, envio de mensagens, códigos e retomada disponível na porta 3001.",
    );
  });

  await iniciarWhatsApp();
}

main().catch((erro) => {
  atualizarEstadoConexao("ERRO");
  console.error("Erro ao iniciar serviço:", erro.message);
});
