import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { fazerLogin } from "../services/api";
import BaseButton from "../components/BaseButton";
import BaseInput from "../components/BaseInput";

function Login() {
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState("");
  const [carregando, setCarregando] = useState(false);

  async function handleLogin() {
    if (!email || !senha) {
      setErro("Preencha o e-mail e a senha.");
      return;
    }

    if (!email.includes("@")) {
      setErro("Digite um e-mail válido.");
      return;
    }

    setErro("");
    setCarregando(true);

    try {
      const dados = await fazerLogin(email, senha);

      if (!dados.token) {
        throw new Error("A API não retornou um token de autenticação.");
      }

      localStorage.setItem("token", dados.token);
      navigate("/dashboard");

    } catch (error) {
      setErro(error.message || "Não foi possível realizar o login.");
    } finally {
      setCarregando(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-[#252121] gap-6">
      {erro && (
        <div
          role="alert"
          className="flex w-[330px] max-w-full min-h-[56px] items-center gap-3 border-2 border-red-600 bg-[#AD1818]/10 px-2 py-2 text-white"
        >
          <img
            src="/imagens/x_com_elipse.svg"
            alt="Ícone de erro"
            className="w-6 h-6 shrink-0"
          />

          <p className="font-inter flex-1 text-[13px] leading-[16px]">
            {erro}
          </p>
        </div>
      )}
      <img src="/imagens/logo.svg" alt="Logo" className="w-48" />

      <h1 className="text-white font-semibold text-[24px] leading-[100%]">
        Painel de Atendimento
      </h1>

      <p className="text-white text-sm">
        Gerencie as informações coletadas pelo assistente virtual
      </p>

      <BaseInput
        tipo="email"
        placeholder="E-mail"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />

      <BaseInput
        tipo="password"
        placeholder="Senha"
        value={senha}
        onChange={(e) => setSenha(e.target.value)}
      />

      <BaseButton
        texto={carregando ? "Entrando..." : "Acessar Painel"}
        variante="login"
        onClick={handleLogin}
      />

      <BaseButton
        texto="Esqueci minha senha"
        variante="sembg"
        onClick={() => navigate("/esqsenha")}
      />
    </div>
  );
}

export default Login;
