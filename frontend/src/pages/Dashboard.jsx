import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import BaseHeader from "../components/BaseHeader";
import BaseStatCard from "../components/BaseStatCard";
import BaseClientCard from "../components/BaseClientCard";

import { getClientes, getClientePorId, excluirCliente } from "../services/api";

function Dashboard() {
  const navigate = useNavigate();

  const [clientes, setClientes] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState("");
  const [clienteParaExcluir, setClienteParaExcluir] = useState(null);
  const [tentativaCarregamento, setTentativaCarregamento] = useState(0);
  const [excluindo, setExcluindo] = useState(false);
  const [erroExclusao, setErroExclusao] = useState("");
  const [mensagemSucesso, setMensagemSucesso] = useState("");

  useEffect(() => {
    if (!mensagemSucesso) return;

    const temporizador = setTimeout(() => {
      setMensagemSucesso("");
    }, 3000);

    return () => clearTimeout(temporizador);
  }, [mensagemSucesso]);

  useEffect(() => {
    let ativo = true;

    async function carregarClientes() {
      try {
        setCarregando(true);
        setErro("");

        const dados = await getClientes();

        if (ativo) {
          setClientes(
            Array.isArray(dados)
              ? dados.filter((cliente) => !cliente.excluido)
              : [],
          );
        }
      } catch (error) {
        console.error("Erro ao carregar clientes:", error);

        if (ativo) {
          setErro("Não foi possível carregar os clientes.");
        }
      } finally {
        if (ativo) {
          setCarregando(false);
        }
      }
    }

    carregarClientes();

    return () => {
      ativo = false;
    };
  }, [tentativaCarregamento]);

  function abrirConfirmacao(cliente) {
    setErroExclusao("");
    setClienteParaExcluir(cliente);
  }

  function cancelarExclusao() {
    if (excluindo) return;

    setErroExclusao("");
    setClienteParaExcluir(null);
  }

  async function confirmarExclusao() {
    if (!clienteParaExcluir || excluindo) return;

    try {
      setExcluindo(true);
      setErroExclusao("");

      await excluirCliente(clienteParaExcluir.id);

      setClientes((clientesAtuais) =>
        clientesAtuais.filter(
          (cliente) => cliente.id !== clienteParaExcluir.id,
        ),
      );

      setClienteParaExcluir(null);
      setMensagemSucesso("Cliente excluído com sucesso!");
    } catch (error) {
      console.error("Erro ao excluir cliente:", error);

      setErroExclusao(
        error.message || "Não foi possível excluir o cliente.",
      );
    } finally {
      setExcluindo(false);
    }
  }

  async function abrirAtendimento(cliente) {
    try {
      setErro("");

      const dados = await getClientePorId(cliente.id);
      const sessoes = dados.sessoes ?? [];

      if (sessoes.length > 0) {
        const sessaoAtual = sessoes[sessoes.length - 1];

        navigate(`/atendimento/${sessaoAtual.id}`);
        return;
      }

      setErro(
        `O cliente ${cliente.nome} ainda não possui sessões de atendimento.`,
      );
    } catch (error) {
      console.error("Erro ao consultar o cliente:", error);

      setErro("Não foi possível consultar as sessões do cliente.");
    }
  }

  const totalNovos = clientes.filter(
    (cliente) => !cliente.sessoes?.length,
  ).length;

  const totalEmAtendimento = clientes.filter((cliente) =>
    cliente.sessoes?.some((sessao) => sessao.status === "EM_ANDAMENTO"),
  ).length;

  const totalAguardando = clientes.filter((cliente) =>
    cliente.sessoes?.some((sessao) => sessao.status === "AGUARDANDO_RETORNO"),
  ).length;

  const totalHoje = clientes.length;

  function obterStatusCliente(cliente) {
    const sessoes = cliente.sessoes ?? [];

    if (sessoes.length === 0) {
      return "NOVO";
    }

    if (sessoes.some((sessao) => sessao.status === "EM_ANDAMENTO")) {
      return "EM ATENDIMENTO";
    }

    if (sessoes.some((sessao) => sessao.status === "AGUARDANDO_RETORNO")) {
      return "AGUARDANDO RETORNO";
    }

    if (sessoes.every((sessao) => sessao.status === "FINALIZADA")) {
      return "FINALIZADO";
    }

    return "NOVO";
  }

  const totalClientes = clientes.length;

  return (
    <div className="min-h-screen overflow-x-hidden bg-[#252121]">
      <BaseHeader />
      {mensagemSucesso && (
        <div
          role="status"
          aria-live="polite"
          className="fixed top-[175px] right-4 xl:top-[130px] z-[200] flex w-[calc(100%-2rem)] max-w-sm items-center gap-3 rounded-xl border border-green-500/30 bg-[#174D2B] px-4 py-3 text-white shadow-lg"
        >
          <span className="text-xl text-green-300">✓</span>

          <div className="min-w-0 flex-1">
            <p className="font-semibold text-sm">
              {mensagemSucesso}
            </p>
            <p className="text-xs text-green-100">
              A exclusão foi realizada
            </p>
          </div>

          <button
            type="button"
            onClick={() => setMensagemSucesso("")}
            className="text-green-100 hover:text-white transition"
            aria-label="Fechar notificação"
          >
            ×
          </button>
        </div>
      )}

      <main className="pt-60 xl:pt-53">
        <div className="flex flex-wrap justify-center gap-6 xl:gap-12">
          <BaseStatCard
            valor={String(carregando ? 0 : totalNovos).padStart(2, "0")}
            titulo="Novos Atendimentos"
          />

          <BaseStatCard
            valor={String(carregando ? 0 : totalEmAtendimento).padStart(2, "0")}
            titulo="Em Atendimento"
          />

          <BaseStatCard
            valor={String(carregando ? 0 : totalAguardando).padStart(2, "0")}
            titulo="Aguardando retorno"
          />

          <BaseStatCard
            valor={String(carregando ? 0 : totalClientes).padStart(2, "0")}
            titulo="Clientes cadastrados"
          />
        </div>
        <div className="mt-8 flex w-full justify-center px-4 sm:justify-end xl:px-37">
          <button
            type="button"
            onClick={() => navigate("/conexao-whatsapp")}
            className="rounded-lg bg-[#0B5616] px-6 py-3 font-semibold text-white transition hover:bg-[#094811]"
          >
            Conectar WhatsApp
          </button>
        </div>
        {carregando ? (
          <section className="mt-12 w-full px-4 sm:px-6 md:px-8 xl:px-50">
            <div className="mt-6 w-full h-50 flex flex-col items-center justify-center">
              <h1 className="text-left text-white font-semibold text-[30px]">
                Carregando Atendimentos...
              </h1>

              <p className="text-white mt-4">
                Aguarde enquanto buscamos os atendimentos recebidos.
              </p>
              <div
                className="
      h-[120px] w-[120px] mt-2 shrink-0
      rounded-full
      border-[10px] border-white/15
      border-t-white
      animate-spin
    "
              />
            </div>
          </section>
        ) : erro && clientes.length === 0 ? (
          <section className="mt-12 w-full px-4 sm:px-6 md:px-8 xl:px-50">
            <div className="mt-6 w-full h-50 flex flex-col items-center justify-center">
              <h1 className="text-white font-semibold text-[30px]">
                Erro ao carregar clientes
              </h1>

              <p className="text-white mt-4 text-center">
                Verifique sua conexão com a internet e tente novamente.
              </p>

              <button
                type="button"
                onClick={() =>
                  setTentativaCarregamento((tentativa) => tentativa + 1)
                }
                className="mt-6 bg-[#AD1818] hover:bg-[#D91E1E] transition text-white font-semibold rounded-lg px-6 py-3 text-[20px]"
              >
                Recarregar
              </button>
            </div>
          </section>
        ) : (
          <section className="mt-12 w-full px-4 sm:px-6 md:px-8 xl:px-37">
            <h1 className="text-left text-white font-semibold text-[24px]">
              Clientes Recentes
            </h1>

            {erro && (
              <p className="mt-4 text-red-400" role="alert">
                {erro}
              </p>
            )}

            {clientes.length === 0 && !erro ? (
              <div className="mt-6 w-full h-50 flex items-center justify-center">
                <p className="text-[#9E9A9A]">
                  Sem clientes encontrados
                </p>
              </div>
            ) : (
              <div className="mt-6 max-h-[650px] overflow-y-auto [scrollbar-width:none] [-ms-overflow-style:none] [&::-webkit-scrollbar]:hidden flex flex-col gap-4">
                {clientes.map((cliente) => (
                  <BaseClientCard
                    key={cliente.id}
                    nome={cliente.nome}
                    data={cliente.dataCadastro ?? "Data não informada"}
                    status={
                      cliente.sessoes?.some(
                        (sessao) => sessao.status === "EM_ANDAMENTO"
                      )
                        ? "EM ATENDIMENTO"
                        : cliente.sessoes?.length
                          ? "AGUARDANDO RETORNO"
                          : "NOVO"
                    }
                    onVerRespostas={() => abrirAtendimento(cliente)}
                    onWhatsApp={() => {
                      if (cliente.telefoneWhatsapp) {
                        window.open(
                          `https://wa.me/${cliente.telefoneWhatsapp.replace(/\D/g, "")}`,
                          "_blank",
                          "noopener,noreferrer"
                        );
                      }
                    }}
                    onExcluir={() => abrirConfirmacao(cliente)}
                  />
                ))}
              </div>
            )}
          </section>
        )}
      </main>

      {clienteParaExcluir && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50">
          <div className="bg-[#353333] rounded-xl w-96 p-8 flex flex-col items-center">
            <h2 className="text-white text-xl font-semibold text-center">
              Deseja excluir{" "}
              <span className="font-semibold">{clienteParaExcluir.nome}</span>?
            </h2>

            <p className="text-[#9E9A9A] text-sm text-center mt-3">
              Essa ação não poderá ser desfeita.
            </p>
            {erroExclusao && (
              <p className="text-red-400 text-sm text-center mt-4" role="alert">
                {erroExclusao}
              </p>
            )}

            <div className="flex gap-4 mt-8">
              <button
                type="button"
                onClick={confirmarExclusao}
                disabled={excluindo}
                className="bg-[#AD1818] hover:bg-[#D91E1E] disabled:opacity-50 disabled:cursor-not-allowed transition text-white font-semibold rounded-lg w-32 py-2"
              >
                {excluindo ? "Excluindo..." : "Excluir"}
              </button>

              <button
                type="button"
                onClick={cancelarExclusao}
                disabled={excluindo}
                className="bg-[#353333] hover:text-[#FA2F2F] disabled:opacity-50 disabled:cursor-not-allowed transition text-[#D91E1E] font-semibold rounded-lg w-32 py-2"
              >
                Cancelar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default Dashboard;