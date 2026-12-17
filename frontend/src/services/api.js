const API_URL = `${window.location.protocol}//${window.location.hostname}:8080/api/Chatbot`;
const AUTH_API_URL = `${window.location.protocol}//${window.location.hostname}:8080/api/Auth`;
const SESSAO_API_URL = `${window.location.protocol}//${window.location.hostname}:8080/api/Sessao`;
const CLIENTES_API_URL = `${window.location.protocol}//${window.location.hostname}:8080/api/Clientes`;
const WHATSAPP_API_URL = `${window.location.protocol}//${window.location.hostname}:8080/api/WhatsApp`;

function getHeaders(json = false) {
  const token = localStorage.getItem("token");

  return {
    ...(json ? { "Content-Type": "application/json" } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

async function tratarResposta(response, mensagemErro) {
  if (response.status === 401) {
    localStorage.removeItem("token");
    window.location.href = "/login";
    throw new Error("Sessão expirada. Faça login novamente.");
  }

  if (!response.ok) {
    let dadosErro;

    try {
      dadosErro = await response.json();
    }
    catch {
      throw new Error(mensagemErro);
    }
    const errosValidacao = Object.values(
      dadosErro?.errors ?? {}
    )
      .flat()
      .filter((mensagem) => typeof mensagem === "string" && mensagem.trim());

    const mensagem =
      dadosErro?.mensagem ||
      dadosErro?.erro ||
      errosValidacao.join(" ") ||
      mensagemErro;

    throw new Error(mensagem);
  }
  if (response.status === 204) {
    return null;
  }
  return await response.json();
}

export async function fazerLogin(email, senha) {
  const response = await fetch(`${AUTH_API_URL}/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, senha }),
  });

  let dados = {};

  try {
    const corpo = await response.text();

    if (corpo.trim()) {
      dados = JSON.parse(corpo);
    }
  } catch {
    dados = {};
  }

  if (!response.ok) {
    const mensagemErro = response.status === 401
      ? "Seu Email e/ou senha estão incorretas, tente novamente"
      : dados?.mensagem ||
      dados?.erro ||
      "Não foi possível realizar o login.";

    throw new Error(mensagemErro);
  }

  return dados;
}

export async function getClientes() {
  const response = await fetch(`${API_URL}/clientes`, {
    headers: getHeaders(),
  });

  return tratarResposta(response, "Erro ao buscar clientes.");
}

export async function getClientePorId(clienteId) {
  const response = await fetch(`${API_URL}/clientes/${clienteId}`, {
    headers: getHeaders(),
  });

  return tratarResposta(response, "Erro ao buscar cliente.");
}

export async function criarSessao(clienteId) {
  const response = await fetch(`${API_URL}/sessao`, {
    method: "POST",
    headers: getHeaders(true),
    body: JSON.stringify(clienteId),
  });

  return tratarResposta(response, "Erro ao criar sessão de atendimento.");
}

export async function enviarMensagem(
  sessaoId,
  remetente,
  conteudo,
  tipoMidia = "TEXTO",
) {
  const response = await fetch(`${API_URL}/mensagem`, {
    method: "POST",
    headers: getHeaders(true),
    body: JSON.stringify({
      sessaoId,
      remetente,
      conteudo,
      tipoMidia,
    }),
  });

  return tratarResposta(response, "Erro ao enviar mensagem.");
}

export async function getMensagens(sessaoId) {
  const response = await fetch(`${API_URL}/sessoes/${sessaoId}/mensagens`, {
    headers: getHeaders(),
  });

  return tratarResposta(response, "Erro ao buscar mensagens.");
}

export async function getSessaoPorId(sessaoId) {
  const response = await fetch(`${API_URL}/sessoes/${sessaoId}`, {
    headers: getHeaders(),
  });
  return tratarResposta(response, "Erro ao buscar sessão.");
}

export async function getPerfil() {
  const response = await fetch(`${AUTH_API_URL}/perfil`, {
    headers: getHeaders(),
  });

  return tratarResposta(response, "Erro ao buscar perfil.");
}

export async function atualizarPerfil(dados) {
  const response = await fetch(`${AUTH_API_URL}/perfil`, {
    method: "PUT",
    headers: getHeaders(true),
    body: JSON.stringify({
      nome: dados.nome,
      email: dados.email,
      telefone: dados.telefone ?? null,
    }),
  });

  return tratarResposta(response, "Erro ao atualizar perfil.");
}

export async function assumirAtendimento(sessaoId) {
  const response = await fetch(`${SESSAO_API_URL}/${sessaoId}/assumir`, {
    method: "PUT",
    headers: getHeaders(),
  });
  return tratarResposta(response, "Erro ao assumir atendimento");
}

export async function excluirCliente(clienteId) {
  const response = await fetch(`${CLIENTES_API_URL}/${clienteId}`, {
    method: "DELETE",
    headers: getHeaders(),
  });

  return tratarResposta(response, "Erro ao excluir cliente.");
}

export async function solicitarRecuperacao(telefone) {
  const response = await fetch(`${AUTH_API_URL}/solicitar-recuperacao`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ telefone }),
  });

  return tratarResposta(
    response,
    "Não foi possível solicitar o código de recuperação.",
  );
}

export async function validarCodigoRecuperacao(telefone, codigo) {
  const response = await fetch(`${AUTH_API_URL}/validar-codigo`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ telefone, codigo }),
  });

  return tratarResposta(
    response,
    "Não foi possível validar o código.",
  );
}

export async function redefinirSenha(telefone, codigo, novaSenha) {
  const response = await fetch(`${AUTH_API_URL}/redefinir-senha`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ telefone, codigo, novaSenha }),
  });

  return tratarResposta(
    response,
    "Não foi possível redefinir a senha.",
  );
}

export async function getStatusConexaoWhatsApp() {
  const response = await fetch(`${WHATSAPP_API_URL}/conexao/status`, {
    headers: getHeaders(),
    cache: "no-store",
  });

  return tratarResposta(
    response,
    "Não foi possível consultar o estado da conexão WhatsApp.",
  );
}

export async function reiniciarConexaoWhatsApp() {
  const response = await fetch(`${WHATSAPP_API_URL}/conexao/reiniciar`, {
    method: "POST",
    headers: getHeaders(),
  });

  return tratarResposta(
    response,
    "Não foi possível iniciar uma nova conexão WhatsApp.",
  );
}
