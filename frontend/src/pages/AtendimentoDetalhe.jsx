
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import BaseHeader from "../components/BaseHeader";
import BaseBackButton from "../components/BaseBackButton";

import {
  getMensagens,
  getSessaoPorId,
  getClientePorId,
  assumirAtendimento as assumirAtendimentoApi
}
  from "../services/api";

function AtendimentoDetalhe() {
  const { id } = useParams();

  const [conversa, setConversa] = useState([]);
  const [telefoneWhatsapp, setTelefoneWhatsapp] = useState("");
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState("");
  const [modalAberto, setModalAberto] = useState(false);

  const [assumindo, setAssumindo] = useState(false);
  const [statusAtendimento, setStatusAtendimento] = useState("");
  const [sucesso, setSucesso] = useState("");
  const [erroAssumir, setErroAssumir] = useState("");

  const [tentativaCarregamento, setTentativaCarregamento] = useState(0);

  useEffect(() => {
    let ativo = true;

    async function carregarTelefoneCliente(clienteId) {
      try {
        const cliente = await getClientePorId(clienteId);

        if (ativo) {
          setTelefoneWhatsapp(cliente?.telefoneWhatsapp ?? "");
        }
      } catch (error) {
        console.error("Erro ao carregar telefone do cliente:", error);

        if (ativo) {
          setTelefoneWhatsapp("");
        }
      }
    }

    async function carregarDados() {
      try {
        setCarregando(true);
        setErro("");
        setTelefoneWhatsapp("");

        const [mensagens, sessao] = await Promise.all([
          getMensagens(id),
          getSessaoPorId(id),
        ]);

        if (!ativo) return;

        setConversa(Array.isArray(mensagens) ? mensagens : []);
        setStatusAtendimento(sessao.statusAtendimento ?? "");

        // A consulta do telefone não bloqueia o carregamento principal.
        void carregarTelefoneCliente(sessao.clienteId);
      } catch (error) {
        if (ativo) {
          setErro(
            error.message || "Não foi possível carregar o histórico da conversa."
          );
        }
      } finally {
        if (ativo) {
          setCarregando(false);
        }
      }
    }

    carregarDados();

    return () => {
      ativo = false;
    };
  }, [id, tentativaCarregamento]);

  function formatarData(data) {
    if (!data) return "";

    const dataConvertida = new Date(data);

    if (Number.isNaN(dataConvertida.getTime())) {
      return "";
    }

    return dataConvertida.toLocaleString("pt-BR", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }
  function formatarTelefone(telefone) {
    if (!telefone) return "Não informado";

    let numeros = String(telefone).replace(/\D/g, "");

    if (numeros.startsWith("55") && [12, 13].includes(numeros.length)) {
      numeros = numeros.slice(2);
    }

    if (numeros.length === 11) {
      return numeros.replace(/^(\d{2})(\d{5})(\d{4})$/, "($1) $2-$3");
    }

    if (numeros.length === 10) {
      return numeros.replace(/^(\d{2})(\d{4})(\d{4})$/, "($1) $2-$3");
    }

    return telefone;
  }
  async function confirmarAssumirAtendimento() {
    try {
      setAssumindo(true);
      setErroAssumir("");
      setErro("");
      setSucesso("");

      const resultado = await assumirAtendimentoApi(id);

      setStatusAtendimento(resultado.statusAtendimento);
      setModalAberto(false);
      setSucesso(resultado.mensagem);
    } catch (error) {
      setErroAssumir(
        error.message || "Não foi possível assumir o atendimento."
      );
    } finally {
      setAssumindo(false);
    }
  }

  function abrirModalAssumirAtendimento() {
    setErroAssumir("");
    setModalAberto(true);
  }

  function fecharModalAssumirAtendimento() {
    setErroAssumir("");
    setModalAberto(false);
  }
  if (carregando) {
    return (
      <main className="min-h-screen bg-[#252121] text-white">
        <BaseHeader />
        <p className="px-6 pt-[180px]">Carregando histórico...</p>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#252121] text-white">
      <BaseHeader />

      <div className="mx-auto max-w-6xl p-6 pt-[180px] md:pt-31">
        <BaseBackButton />

        <header className="mb-6">
          <h1 className="font-jomhuria text-[40px] font-normal leading-none md:text-[64px]">
            Atendimento
          </h1>

          <p className="font-plex mt-1 text-gray-400">
            <span className="text-[20px] font-medium">Sessão: {id}</span>
          </p>
          <p className="font-plex mt-1 text-gray-400">
            <span className="text-[20px] font-semibold text-white">
              WhatsApp: {formatarTelefone(telefoneWhatsapp)}
            </span>
          </p>
        </header>

        {erro && (
          <p className="mb-6 text-red-400" role="alert">
            {erro}
          </p>
        )}
        {erro && (
          <button
            type="button"
            onClick={() => setTentativaCarregamento((atual) => atual + 1)}
            className="mb-6 rounded-xl bg-[#780606] px-5 py-2 text-white transition hover:bg-[#660D0D]"
          >
            Tentar novamente
          </button>
        )}
        {sucesso && (
          <p className="mb-6 text-green-400" role="status">
            {sucesso}
          </p>
        )}

        <section className="grid grid-cols-1 items-start gap-6 md:grid-cols-2">
          <div className="rounded-2xl bg-[rgba(0,0,0,0.42)] p-6 text-white">
            <h2 className="font-plex mb-4 text-[24px] font-bold">
              Resumo do atendimento
            </h2>

            <p className="font-plex text-[20px] font-normal text-gray-300">
              O resumo ainda não está disponível pela API atual.
            </p>
          </div>

          <div className="rounded-2xl bg-[rgba(0,0,0,0.42)] p-6 text-white">
            <h2 className="font-plex mb-4 text-[32px] font-bold">
              Histórico da conversa
            </h2>

            {conversa.length === 0 ? (
              <p className="text-gray-400">
                Nenhuma mensagem encontrada nesta sessão.
              </p>
            ) : (
              <div className="space-y-4">
                {conversa.map((mensagem, indice) => {
                  const remetente = (mensagem.remetente ?? "").toUpperCase();

                  const mensagemCliente =
                    remetente === "CLIENTE" || remetente === "USUARIO";

                  const mensagemSistema = remetente === "SISTEMA";

                  const conteudo =
                    mensagem.conteudo ?? "Conteúdo da mensagem indisponível.";

                  return (
                    <div
                      key={
                        mensagem.id ??
                        mensagem.idMensagemWhatsapp ??
                        `${id}-${indice}`
                      }
                      className={`flex flex-col ${mensagemSistema
                        ? "items-center"
                        : mensagemCliente
                          ? "items-start"
                          : "items-end"
                        }`}
                    >
                      {mensagemSistema ? (
                        <div className="my-4 rounded-xl bg-[#353333] px-4 py-3 text-center">
                          <p className="font-plex text-[18px] font-medium">
                            {conteudo}
                          </p>

                          <span className="mt-2 block text-xs text-gray-400">
                            {formatarData(mensagem.dataEnvio)}
                          </span>
                        </div>
                      ) : (
                        <>
                          <p className="font-plex mb-1 text-[16px] font-medium uppercase text-gray-400">
                            {mensagem.remetente}
                          </p>

                          <div
                            className={`max-w-[90%] rounded-xl p-4 ${mensagemCliente
                              ? "bg-[#114BB8] text-white"
                              : "bg-[#0D6720] text-white"
                              }`}
                          >
                            <p className="font-plex text-[18px] font-medium break-words">
                              {conteudo}
                            </p>

                            <span className="mt-2 block text-right text-xs text-gray-300">
                              {formatarData(mensagem.dataEnvio)}
                            </span>
                          </div>
                        </>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </section>

        <div className="mt-6 flex justify-end">
          {statusAtendimento === "EM_ATENDIMENTO_HUMANO" ? (
            <button
              type="button"
              disabled
              className="font-plex rounded-xl bg-gray-600 px-6 py-3 text-[20px] font-semibold text-white cursor-not-allowed"
            >
              Atendimento assumido
            </button>
          ) : statusAtendimento === "AGUARDANDO_HUMANO" ? (
            <button
              type="button"
              onClick={abrirModalAssumirAtendimento}
              disabled={carregando || Boolean(erro) || assumindo}
              className="font-plex rounded-xl bg-[#AD1818] px-6 py-3 text-[20px] font-semibold text-white hover:bg-[#780606] disabled:opacity-50"
            >
              Assumir Atendimento
            </button>
          ) : (
            <button
              type="button"
              disabled
              className="font-plex rounded-xl bg-gray-600 px-6 py-3 text-[20px] font-semibold text-white cursor-not-allowed"
            >
              Atendimento não disponível
            </button>
          )}
        </div>
      </div>

      {modalAberto && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-6">
          <div className="w-full max-w-md rounded-2xl bg-[#353333] p-6 text-white">
            <h2 className="font-instrument text-[24px] font-bold">
              Assumir atendimento?
            </h2>
            {erroAssumir && (
              <p className="mt-4 text-red-400" role="alert">
                {erroAssumir}
              </p>
            )}

            <p className="font-inter mt-3 text-[16px] text-gray-300">
              Você deseja assumir o atendimento desta sessão?
            </p>

            <div className="mt-6 flex justify-end gap-3">

              <button
                type="button"
                onClick={confirmarAssumirAtendimento}
                disabled={assumindo}
                className="font-plex rounded-xl bg-[#AD1818] px-6 py-3 text-[18px] font-bold text-white hover:bg-[#780606] disabled:opacity-50">
                {assumindo ? "Assumindo..." : "Assumir Atendimento"}
              </button>

              <button
                type="button"
                onClick={fecharModalAssumirAtendimento}
                disabled={assumindo}
                className="font-inter rounded-xl px-5 py-2 text-[20px] font-bold text-gray-300 hover:text-white"
              >
                Cancelar
              </button>
            </div>
          </div>
        </div>
      )
      }
    </main >
  );
}

export default AtendimentoDetalhe;
