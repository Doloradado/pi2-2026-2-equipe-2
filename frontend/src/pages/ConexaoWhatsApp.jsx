import { useEffect, useState } from "react";
import QRCode from "qrcode";

import BaseHeader from "../components/BaseHeader";
import BaseBackButton from "../components/BaseBackButton";
import {
    getStatusConexaoWhatsApp,
    reiniciarConexaoWhatsApp,
} from "../services/api";


function ConexaoWhatsApp() {
    const [conexao, setConexao] = useState(null);
    const [imagemQr, setImagemQr] = useState(null);
    const [carregando, setCarregando] = useState(true);
    const [erro, setErro] = useState("");

    const [reiniciando, setReiniciando] = useState(false);
    const [mensagemAcao, setMensagemAcao] = useState("");

    useEffect(() => {
        let ativo = true;
        let temporizador;

        async function consultarStatus() {
            try {
                const dados = await getStatusConexaoWhatsApp();

                if (!ativo) return;

                setConexao(dados);
                setErro("");
            } catch (error) {
                if (!ativo) return;

                setErro(
                    error.message ||
                    "Não foi possível consultar a conexão WhatsApp.",
                );
            } finally {
                if (ativo) {
                    setCarregando(false);
                    temporizador = window.setTimeout(consultarStatus, 5000);
                }
            }
        }

        consultarStatus();

        return () => {
            ativo = false;
            window.clearTimeout(temporizador);
        };
    }, []);

    useEffect(() => {
        const qrCode = conexao?.qrCode;

        if (!qrCode || conexao?.conectado) return;

        let ativo = true;

        QRCode.toDataURL(qrCode, {
            width: 280,
            margin: 2,
            errorCorrectionLevel: "M",
        })
            .then((imagem) => {
                if (ativo) {
                    setImagemQr({
                        conteudo: qrCode,
                        imagem,
                    });
                }
            })
            .catch(() => {
                if (ativo) {
                    setErro("Não foi possível gerar a imagem do QR Code.");
                }
            });

        return () => {
            ativo = false;
        };
    }, [conexao?.qrCode, conexao?.conectado]);

    useEffect(() => {
        if (!mensagemAcao) return;

        const temporizador = window.setTimeout(() => {
            setMensagemAcao("");
        }, 5000);

        return () => {
            window.clearTimeout(temporizador);
        };
    }, [mensagemAcao]);
    const conectado =
        conexao?.conectado === true || conexao?.status === "CONECTADO";

    const aguardandoQr = conexao?.status === "AGUARDANDO_QR";

    const podeReiniciar =
        conexao?.status === "DESCONECTADO" ||
        conexao?.status === "ERRO";

    function obterStatus() {
        const estados = {
            INICIANDO: "Iniciando serviço",
            CONECTANDO: "Conectando ao WhatsApp",
            AGUARDANDO_QR: "Aguardando leitura do QR Code",
            CONECTADO: "Conectado",
            RECONECTANDO: "Reconectando",
            DESCONECTADO: "Desconectado",
            ERRO: "Falha na conexão",
        };

        return estados[conexao?.status] || "Estado desconhecido";
    }
    const imagemQrAtual =
        imagemQr && imagemQr.conteudo === conexao?.qrCode
            ? imagemQr.imagem
            : "";
    async function solicitarNovaConexao() {
        try {
            setReiniciando(true);
            setMensagemAcao("");
            setErro("");

            const resposta = await reiniciarConexaoWhatsApp();

            setMensagemAcao(
                resposta?.mensagem ||
                "Nova tentativa de conexão iniciada. Aguarde o QR Code."
            );
        } catch (error) {
            setErro(
                error.message ||
                "Não foi possível iniciar uma nova conexão WhatsApp."
            );
        } finally {
            setReiniciando(false);
        }
    }

    return (
        <div className="min-h-screen overflow-x-hidden bg-[#252121]">
            <BaseHeader />

            <main className="mx-auto w-full max-w-6xl px-4 pb-12 pt-60 sm:px-6 xl:pt-44">
                <BaseBackButton />

                <h1 className="mb-3 text-2xl font-bold text-white sm:text-3xl">
                    Conexão WhatsApp
                </h1>

                <p className="mb-8 text-sm text-[#BDB8B8] sm:text-base">
                    Gerencie a conexão do WhatsApp utilizado pelo assistente virtual.
                </p>

                <section className="rounded-xl bg-[#353333] p-5 shadow-lg sm:p-8">
                    <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
                        <h2 className="text-xl font-semibold text-white">
                            Estado da conexão
                        </h2>

                        <span
                            className={`rounded-full px-4 py-2 text-sm font-semibold ${conectado
                                ? "bg-green-900 text-green-300"
                                : conexao?.status === "ERRO" ||
                                    conexao?.status === "DESCONECTADO"
                                    ? "bg-red-900 text-red-300"
                                    : "bg-yellow-900 text-yellow-300"
                                }`}
                            role="status"
                        >
                            {carregando ? "Consultando..." : obterStatus()}
                        </span>
                    </div>

                    {erro && (
                        <div
                            role="alert"
                            className="mb-6 rounded-lg border border-red-500/30 bg-red-950/40 p-4 text-sm text-red-300"
                        >
                            {erro}
                        </div>
                    )}
                    {mensagemAcao && (
                        <p role="status" className="mb-6 text-center text-green-300">
                            {mensagemAcao}
                        </p>
                    )}

                    {carregando ? (
                        <div className="flex min-h-64 flex-col items-center justify-center gap-4 text-center">
                            <div className="h-12 w-12 animate-spin rounded-full border-4 border-white/20 border-t-white" />
                            <p className="text-[#BDB8B8]">
                                Consultando estado da conexão...
                            </p>
                        </div>
                    ) : conectado ? (
                        <div className="flex min-h-64 flex-col items-center justify-center gap-4 text-center">
                            <span className="text-6xl text-green-400">✓</span>

                            <h3 className="text-xl font-bold text-white">
                                WhatsApp conectado!
                            </h3>

                            <p className="max-w-md text-[#BDB8B8]">
                                A conexão foi estabelecida com sucesso. Não é necessário
                                realizar uma nova leitura do QR Code.
                            </p>
                        </div>
                    ) : aguardandoQr && imagemQrAtual ? (
                        <div className="flex flex-col items-center gap-5 text-center">
                            <p className="max-w-lg text-[#BDB8B8]">
                                Abra o WhatsApp no celular, acesse Dispositivos conectados
                                e escaneie o código abaixo.
                            </p>

                            <div className="rounded-xl bg-white p-4">
                                <img
                                    src={imagemQrAtual}
                                    alt="QR Code para conectar o WhatsApp"
                                    className="h-auto w-56 sm:w-64"
                                />
                            </div>

                            <p className="text-sm text-[#BDB8B8]">
                                O código será atualizado automaticamente quando um novo
                                QR Code estiver disponível.
                            </p>
                        </div>
                    ) : (
                        <div className="flex min-h-64 flex-col items-center justify-center gap-4 text-center">
                            <span className="text-5xl text-yellow-400">⌛</span>

                            <h3 className="text-lg font-semibold text-white">
                                {obterStatus()}
                            </h3>

                            <p className="max-w-md text-[#BDB8B8]">
                                {conexao?.mensagem ||
                                    "O QR Code ainda não está disponível. Aguardando atualização do serviço WhatsApp."}
                            </p>
                            {podeReiniciar && (
                                <button
                                    type="button"
                                    onClick={solicitarNovaConexao}
                                    disabled={reiniciando}
                                    className="mt-4 rounded-lg bg-[#0B5616] px-6 py-3 font-semibold text-white transition hover:bg-[#094811] disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                    {reiniciando ? "Solicitando conexão..." : "Gerar novo QR Code"}
                                </button>
                            )}

                            {aguardandoQr && (
                                <p className="text-sm text-[#BDB8B8]">
                                    Preparando o QR Code...
                                </p>
                            )}
                        </div>
                    )}
                </section>
            </main>
        </div>
    );
}

export default ConexaoWhatsApp;