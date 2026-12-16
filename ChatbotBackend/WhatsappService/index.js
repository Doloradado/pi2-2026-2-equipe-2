import makeWASocket, {
  useMultiFileAuthState,
  DisconnectReason,
} from "@whiskeysockets/baileys";

import qrcode from "qrcode-terminal";
import { Boom } from "@hapi/boom";
import pino from "pino";
import { timingSafeEqual } from "node:crypto";
import { createServer } from "node:http";

const logger = pino({ level: "silent" });

const API_CHATBOT =
  process.env.CHATBOTIA_URL || "http://chatbotia:8000/api/chat";

const BACKEND_API_URL = process.env.BACKEND_API_URL || "http://api:8080";

const BACKEND_API_KEY = process.env.BACKEND_API_KEY || "";

let socketWhatsApp = null;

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

      const jid = `${telefoneNormalizado}@s.whatsapp.net`;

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
  // Mantém somente os dados de autenticação do WhatsApp.
  // Sessões e estados de atendimento ficam no PostgreSQL.
  const { state, saveCreds } = await useMultiFileAuthState("auth_info_baileys");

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

    if (qr) {
      console.log("\nEscaneie o QR Code com seu WhatsApp:\n");
      qrcode.generate(qr, { small: true });
    }

    if (connection === "open") {
      console.log("WhatsApp conectado com sucesso.");
    }

    if (connection === "close") {
      socketWhatsApp = null;

      const statusCode = new Boom(lastDisconnect?.error)?.output?.statusCode;

      console.log("WhatsApp desconectado. Código:", statusCode);

      if (statusCode !== DisconnectReason.loggedOut) {
        console.log("Tentando reconectar...");

        iniciarWhatsApp().catch((erro) => {
          console.error("Erro ao reconectar WhatsApp:", erro.message);
        });
      } else {
        console.log("Sessão encerrada. Será necessário autenticar novamente.");
      }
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

  servidor.listen(3001, "0.0.0.0", () => {
    console.log(
      "API de envio de mensagens, códigos e retomada disponível na porta 3001.",
    );
  });

  await iniciarWhatsApp();
}

main().catch((erro) => {
  console.error("Erro ao iniciar serviço:", erro.message);
});
