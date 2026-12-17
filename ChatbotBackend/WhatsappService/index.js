import makeWASocket, {
  useMultiFileAuthState,
  DisconnectReason,
} from "@whiskeysockets/baileys";

import qrcode from "qrcode-terminal";
import { Boom } from "@hapi/boom";
import pino from "pino";
import { randomUUID } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";

const logger = pino({ level: "silent" });

const API_CHATBOT = "http://127.0.0.1:8000/api/chat";
const ARQUIVO_SESSOES = "sessions.json";

let sessoes = {};
const filas = new Map();

async function carregarSessoes() {
  try {
    sessoes = JSON.parse(await readFile(ARQUIVO_SESSOES, "utf8"));
  } catch (erro) {
    if (erro.code !== "ENOENT") throw erro;
    sessoes = {};
  }
}

async function salvarSessoes() {
  await writeFile(ARQUIVO_SESSOES, JSON.stringify(sessoes, null, 2), "utf8");
}

async function obterSessao(jid) {
  if (!sessoes[jid]) {
    sessoes[jid] = {
      session_id: randomUUID(),
      pausada: false,
    };

    await salvarSessoes();
  }

  return sessoes[jid];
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
  const jid = mensagem.key.remoteJid;

  if (
    !jid ||
    jid.endsWith("@g.us") ||
    jid.endsWith("@newsletter") ||
    jid === "status@broadcast" ||
    mensagem.key.fromMe
  ) {
    return;
  }

  const texto = extrairTexto(mensagem);

  if (!texto) return;

  const sessao = await obterSessao(jid);

  if (sessao.pausada) {
    console.log("Atendimento aguardando intervenção humana:", jid);
    return;
  }

  try {
    console.log("\nMensagem recebida:", texto);

    const respostaApi = await fetch(API_CHATBOT, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        session_id: sessao.session_id,
        mensagem: texto,
      }),
      signal: AbortSignal.timeout(190000),
    });

    const dados = await respostaApi.json();

    if (!respostaApi.ok) {
      throw new Error(
        `ChatbotIA HTTP ${respostaApi.status}: ${JSON.stringify(dados)}`,
      );
    }

    console.log("Resposta da ChatbotIA:", dados.resposta);

    if (dados.resposta) {
      await socket.sendMessage(jid, {
        text: dados.resposta,
      });

      console.log("Resposta enviada pelo WhatsApp.");
    }

    if (
      dados.transferencia_humana ||
      dados.status_atendimento === "AGUARDANDO_HUMANO"
    ) {
      sessao.pausada = true;
      await salvarSessoes();

      console.log("Atendimento transferido para intervenção humana:", jid);
    }
  } catch (erro) {
    console.error("Erro ao processar mensagem:", erro.message);
  }
}

function enfileirarMensagem(socket, mensagem) {
  const jid = mensagem.key.remoteJid;

  if (!jid) return;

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
  const { state, saveCreds } = await useMultiFileAuthState("auth_info_baileys");

  const socket = makeWASocket({
    auth: state,
    logger,
    printQRInTerminal: false,
    browser: ["PI2 Chatbot", "Chrome", "1.0.0"],
  });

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
      const statusCode = new Boom(lastDisconnect?.error)?.output?.statusCode;

      console.log("WhatsApp desconectado. Código:", statusCode);

      if (statusCode !== DisconnectReason.loggedOut) {
        console.log("Tentando reconectar...");
        iniciarWhatsApp();
      } else {
        console.log("Sessão encerrada. Será necessário autenticar novamente.");
      }
    }
  });

  socket.ev.on("messages.upsert", ({ messages, type }) => {
    if (type !== "notify") return;

    for (const mensagem of messages) {
      enfileirarMensagem(socket, mensagem);
    }
  });
}

async function main() {
  await carregarSessoes();

  console.log("Iniciando serviço WhatsApp...");

  await iniciarWhatsApp();
}

main().catch((erro) => {
  console.error("Erro ao iniciar serviço:", erro.message);
});
