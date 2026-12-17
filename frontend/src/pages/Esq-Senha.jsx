import { useState } from "react"
import { useNavigate } from "react-router-dom"

import BaseButton from "../components/BaseButton"
import BaseInput from "../components/BaseInput"

import {
    solicitarRecuperacao,
    validarCodigoRecuperacao,
    redefinirSenha,
} from "../services/api"

function formatarTelefone(valor) {
    const digitos = valor.replace(/\D/g, "").slice(0, 11)

    if (digitos.length === 0) {
        return ""
    }

    if (digitos.length === 1) {
        return `(${digitos}`
    }

    const ddd = digitos.slice(0, 2)
    const numero = digitos.slice(2)

    if (numero.length === 0) {
        return `(${ddd})`
    }

    const celular = numero.startsWith("9")
    const limiteAntesDoHifen = celular ? 5 : 4

    if (numero.length <= limiteAntesDoHifen) {
        return `(${ddd}) ${numero}`
    }

    return `(${ddd}) ${numero.slice(0, limiteAntesDoHifen)}-${numero.slice(limiteAntesDoHifen)}`
}

function EsqSenha() {
    const navigate = useNavigate()
    const [telefone, setTelefone] = useState("")
    const [codigo, setCodigo] = useState("")
    const [novaSenha, setNovaSenha] = useState("")
    const [confirmarSenha, setConfirmarSenha] = useState("")

    const [etapa, setEtapa] = useState("telefone")
    const [erro, setErro] = useState("")
    const [carregando, setCarregando] = useState(false)

    async function handleSolicitarCodigo() {
        const telefoneLimpo = telefone.replace(/\D/g, "")

        if (!telefoneLimpo) {
            setErro("Digite seu telefone.")
            return
        }

        if (telefoneLimpo.length < 10 || telefoneLimpo.length > 15) {
            setErro("Digite um telefone válido.")
            return
        }

        setErro("")
        setCarregando(true)

        try {
            await solicitarRecuperacao(telefoneLimpo)
            setEtapa("codigo")
        } catch (error) {
            setErro(error.message || "Não foi possível solicitar o código.")
        } finally {
            setCarregando(false)
        }
    }

    async function handleValidarCodigo() {
        const codigoLimpo = codigo.replace(/\D/g, "")

        if (codigoLimpo.length !== 6) {
            setErro("Digite o código de seis dígitos.")
            return
        }

        setErro("")
        setCarregando(true)

        try {
            await validarCodigoRecuperacao(
                telefone.replace(/\D/g, ""),
                codigoLimpo
            )

            setCodigo(codigoLimpo)
            setEtapa("senha")
        } catch (error) {
            setErro(error.message || "Código inválido ou expirado.")
        } finally {
            setCarregando(false)
        }
    }

    async function handleRedefinirSenha() {
        if (!novaSenha || !confirmarSenha) {
            setErro("Preencha os dois campos de senha.")
            return
        }

        if (novaSenha.length < 8) {
            setErro("A senha deve ter pelo menos 8 caracteres.")
            return
        }

        if (novaSenha !== confirmarSenha) {
            setErro("As senhas não coincidem.")
            return
        }

        setErro("")
        setCarregando(true)

        try {
            await redefinirSenha(
                telefone.replace(/\D/g, ""),
                codigo,
                novaSenha
            )

            setEtapa("concluido")
        } catch (error) {
            setErro(error.message || "Não foi possível redefinir a senha.")
        } finally {
            setCarregando(false)
        }
    }
    return (
        <div className="min-h-screen flex flex-col items-center justify-center bg-[#252121] px-5 py-8">
            <div className="flex w-full max-w-sm flex-col items-center gap-5">

                {etapa === "concluido" ? (
                    <>
                        <h1 className="w-full text-center text-[24px] font-semibold leading-tight text-white">
                            Senha redefinida!
                        </h1>

                        <p className="w-full text-center text-sm leading-relaxed text-white">
                            Sua senha foi alterada com sucesso. Você já pode entrar com sua nova senha.
                        </p>

                        <BaseButton
                            texto="Voltar para o login"
                            variante="login"
                            onClick={() => navigate("/login")}
                        />
                    </>
                ) : etapa === "telefone" ? (
                    <>
                        <h1 className="w-full text-center text-[24px] font-semibold leading-tight text-white">
                            Recuperar senha
                        </h1>

                        <p className="w-full text-center text-sm leading-relaxed text-white">
                            Informe o telefone cadastrado na sua conta para recuperar sua senha.
                        </p>

                        <BaseInput
                            tipo="tel"
                            placeholder="Telefone com DDD"
                            value={telefone}
                            disabled={carregando}
                            onChange={(e) => {
                                setTelefone(formatarTelefone(e.target.value))
                                setErro("")
                            }}
                        />

                        <p className="w-full text-center text-sm leading-relaxed text-white">
                            Se o telefone estiver cadastrado, enviaremos um código pelo WhatsApp.
                        </p>

                        <BaseButton
                            texto={carregando ? "Enviando..." : "Solicitar código"}
                            variante="login"
                            disabled={carregando}
                            onClick={handleSolicitarCodigo}
                        />

                        <BaseButton
                            texto="Voltar"
                            variante="sembg"
                            onClick={() => navigate("/login")}
                        />
                    </>
                ) : etapa === "codigo" ? (
                    <>
                        <h1 className="w-full text-center text-[24px] font-semibold leading-tight text-white">
                            Validar código
                        </h1>

                        <p className="w-full text-center text-sm leading-relaxed text-white">
                            Digite o código de seis dígitos enviado pelo WhatsApp.
                        </p>

                        <BaseInput
                            tipo="text"
                            placeholder="Código de 6 dígitos"
                            value={codigo}
                            disabled={carregando}
                            onChange={(e) => {
                                setCodigo(e.target.value.replace(/\D/g, "").slice(0, 6))
                                setErro("")
                            }}
                        />

                        <BaseButton
                            texto={carregando ? "Validando..." : "Validar código"}
                            variante="login"
                            disabled={carregando}
                            onClick={handleValidarCodigo}
                        />

                        <BaseButton
                            texto="Alterar telefone"
                            variante="sembg"
                            disabled={carregando}
                            onClick={() => {
                                setEtapa("telefone")
                                setCodigo("")
                                setErro("")
                            }}
                        />
                    </>
                ) : etapa === "senha" ? (
                    <>
                        <h1 className="w-full text-center text-[24px] font-semibold leading-tight text-white">
                            Criar nova senha
                        </h1>

                        <p className="w-full text-center text-sm leading-relaxed text-white">
                            Digite sua nova senha e confirme para concluir a recuperação.
                        </p>

                        <BaseInput
                            tipo="password"
                            placeholder="Nova senha"
                            value={novaSenha}
                            disabled={carregando}
                            onChange={(e) => {
                                setNovaSenha(e.target.value)
                                setErro("")
                            }}
                        />

                        <BaseInput
                            tipo="password"
                            placeholder="Confirmar nova senha"
                            value={confirmarSenha}
                            disabled={carregando}
                            onChange={(e) => {
                                setConfirmarSenha(e.target.value)
                                setErro("")
                            }}
                        />

                        <p className="w-full text-center text-sm leading-relaxed text-white">
                            A senha deve possuir pelo menos 8 caracteres.
                        </p>

                        <BaseButton
                            texto={carregando ? "Salvando..." : "Redefinir senha"}
                            variante="login"
                            disabled={carregando}
                            onClick={handleRedefinirSenha}
                        />
                    </>
                ) : null}

                {erro && (
                    <p className="w-full text-center text-sm leading-relaxed text-red-400">
                        {erro}
                    </p>
                )}
            </div>
        </div>
    )
}

export default EsqSenha