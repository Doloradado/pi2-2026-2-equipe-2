/**
 * Componente para exibir um cliente e suas ações no painel.
 *
 * @param {Object} props
 * @param {string} props.nome - Nome do cliente.
 * @param {string} props.data - Data e horário do atendimento recebido.
 * @param {string} props.status - Status atual do atendimento.
 * @param {Function} props.onVerRespostas - Função executada ao clicar em "Ver respostas".
 * @param {Function} props.onWhatsApp - Função executada ao clicar no ícone do WhatsApp.
 * @param {Function} props.onExcluir - Função executada ao clicar no ícone de exclusão.
 *
 * Valores padrão:
 * - nome: "Cliente"
 * - data: "Data não informada"
 * - status: "NOVO"
 * - onVerRespostas: função vazia
 * - onWhatsApp: função vazia
 * - onExcluir: função vazia
 */

function BaseClientCard({
    nome = "Cliente",
    data = "Data não informada",
    status = "NOVO",
    onVerRespostas = () => { },
    onWhatsApp = () => { },
    onExcluir = () => { },
}) {

    return (
        <div className="relative w-full min-h-[100px] bg-[#151313] rounded-xl flex flex-col gap-4 p-4 flex-shrink-0 lg:grid lg:grid-cols-[minmax(0,1fr)_auto_auto] lg:items-center lg:gap-x-12 lg:py-0 lg:pl-6 lg:pr-12">
            <div className="flex min-w-0 w-full flex-col justify-center lg:ml-5 lg:w-70 lg:shrink-0">

                <h2 className="flex min-w-0 items-center text-white font-semibold text-[16px]">
                    <span className="mr-5 shrink-0">👤</span>
                    <span>{nome}</span>
                </h2>

                <p className="text-[#9E9A9A] text-[12px] mt-2 break-words">
                    Atendimento recebido em {data}
                </p>
            </div>
            <div className="flex w-full flex-wrap items-center justify-between gap-3 lg:contents">

                {/* Grupo 1: respostas e WhatsApp */}
                <div className="flex items-center gap-3 lg:contents">
                    <div className="lg:absolute lg:left-1/2 lg:top-1/2 lg:-translate-x-1/2 lg:-translate-y-1/2">
                        <button
                            type="button"
                            onClick={onVerRespostas}
                            className="whitespace-nowrap bg-[#780606] hover:bg-[#9E0B0B] transition text-white text-[12px] font-semibold rounded-lg px-4 py-3 lg:px-8"
                        >
                            Ver respostas
                        </button>
                    </div>

                    <div className="lg:col-start-2 lg:row-start-1 lg:justify-self-center">
                        <button
                            type="button"
                            onClick={onWhatsApp}
                            className="transition hover:opacity-60"
                        >
                            <img
                                src="/imagens/whatsapp.svg"
                                alt="WhatsApp"
                                className="w-14 h-14"
                            />
                        </button>
                    </div>
                </div>

                {/* Grupo 2: status e exclusão */}
                <div className="flex items-center gap-2 lg:contents">
                    <span className="max-w-full bg-[#0B5616] text-white text-[12px] font-semibold rounded-full px-4 py-2 text-center whitespace-normal lg:whitespace-nowrap lg:px-12 lg:col-start-3 lg:row-start-1 lg:justify-self-end">
                        {status}
                    </span>

                    <button
                        type="button"
                        onClick={onExcluir}
                        className="transition hover:opacity-60 lg:absolute lg:right-4 lg:top-3 "
                    >
                        <img
                            src="/imagens/lixeira.svg"
                            alt="Lixeira"
                            className="w-8 h-8"
                        />
                    </button>
                </div>
            </div>
        </div>
    )

}

export default BaseClientCard