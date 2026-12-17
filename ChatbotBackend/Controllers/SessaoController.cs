
using System;
using System.Collections.Generic;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using ChatbotBackend.DTOs;
using ChatbotBackend.Models;
using ChatbotBackend.Repositories;
using ChatbotBackend.Services;

namespace ChatbotBackend.Controllers
{
    [ApiController]
    [Route("api/[controller]")]
    [Authorize]
    [Produces("application/json")]
    public class SessaoController : ControllerBase
    {
        private readonly ISessaoRepository _sessaoRepository;
        private readonly ISessaoService _sessaoService;
        private readonly IConfiguration _configuration;

        public SessaoController(
            ISessaoRepository sessaoRepository,
            ISessaoService sessaoService,
            IConfiguration configuration)
        {
            _sessaoRepository = sessaoRepository;
            _sessaoService = sessaoService;
            _configuration = configuration;
        }

        private bool ValidarChaveServico()
        {
            var chaveConfigurada = _configuration["ChatbotIA:ApiKey"];
            var chaveRecebida = Request.Headers["X-ChatbotIA-Key"].ToString();

            if (string.IsNullOrWhiteSpace(chaveConfigurada) ||
                string.IsNullOrWhiteSpace(chaveRecebida))
                return false;

            var configurada = Encoding.UTF8.GetBytes(chaveConfigurada);
            var recebida = Encoding.UTF8.GetBytes(chaveRecebida);

            return configurada.Length == recebida.Length &&
                CryptographicOperations.FixedTimeEquals(
                    configurada,
                    recebida
                );
        }

        [HttpGet]
        [ProducesResponseType(typeof(IEnumerable<SessaoResponseDTO>), StatusCodes.Status200OK)]
        public async Task<IActionResult> GetSessoes()
        {
            var sessoes = await _sessaoService.GetSessoesAsync();
            return Ok(sessoes);
        }
        /// <summary>
        /// Obtém os detalhes de uma sessão de atendimento específica pelo ID.
        /// </summary>
        [HttpGet("{id}")]
        [ProducesResponseType(typeof(SessaoResponseDTO), StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        public async Task<IActionResult> GetSessaoPorId(Guid id)
        {
            var sessao = await _sessaoService.GetSessaoPorIdAsync(id);

            if (sessao == null)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            return Ok(sessao);
        }
        /// <summary>
        /// Recupera o contexto completo de uma sessão para a ChatbotIA.
        /// </summary>
        [HttpGet("{id}/contexto")]
        [AllowAnonymous]
        public async Task<IActionResult> ObterContextoSessao(Guid id)
        {
            if (!ValidarChaveServico())
            {
                return Unauthorized(new
                {
                    mensagem = "Chave de autenticação do serviço inválida."
                });
            }

            var sessao = await _sessaoService.GetSessaoPorIdAsync(id);

            if (sessao == null)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            var mensagens =
                await _sessaoService.GetMensagensDaSessaoAsync(id);

            return Ok(new
            {
                sessionId = sessao.Id,
                status = sessao.Status,
                statusAtendimento = sessao.StatusAtendimento,
                resumoTags = sessao.ResumoTags,
                mensagens
            });
        }

        /// <summary>
        /// Atualiza o resumo de uma sessão pela comunicação interna.
        /// </summary>
        [HttpPut("{id}/resumo/interno")]
        [AllowAnonymous]
        public async Task<IActionResult> AtualizarResumoInterno(
            Guid id,
            [FromBody] AtualizarResumoRequest request)
        {
            if (!ValidarChaveServico())
            {
                return Unauthorized(new
                {
                    mensagem = "Chave de autenticação do serviço inválida."
                });
            }

            if (request == null ||
                string.IsNullOrWhiteSpace(request.ResumoTags))
            {
                return BadRequest(new
                {
                    mensagem = "O resumo da sessão é obrigatório."
                });
            }

            var sessao = await _sessaoRepository.GetByIdAsync(id);

            if (sessao == null)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            sessao.ResumoTags = request.ResumoTags;

            await _sessaoRepository.UpdateAsync(sessao);

            return Ok(new
            {
                mensagem = "Resumo atualizado com sucesso.",
                sessionId = id
            });
        }

        /// <summary>
        /// Atualiza o resumo e as tags de uma sessão.
        /// </summary>
        [HttpPut("{id}/resumo")]
        public async Task<IActionResult> AtualizarResumoSessao(
            Guid id,
            [FromBody] AtualizarResumoRequest request)
        {
            if (request == null)
                return BadRequest(new { mensagem = "Requisição inválida." });

            var sessao = await _sessaoRepository.GetByIdAsync(id);

            if (sessao == null)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            sessao.ResumoTags = request.ResumoTags;

            await _sessaoRepository.UpdateAsync(sessao);

            return Ok(new
            {
                mensagem = "Resumo e tags da sessão atualizados com sucesso!"
            });
        }

        /// <summary>
        /// Recebe uma solicitação interna de transferência da ChatbotIA.
        /// </summary>
        [HttpPut("{id}/transferir")]
        [AllowAnonymous]
        public async Task<IActionResult> TransferirParaAtendimentoHumano(
            Guid id,
            [FromBody] TransferenciaHumanaDTO request)
        {
            if (!ValidarChaveServico())
            {
                return Unauthorized(new
                {
                    mensagem = "Chave de autenticação do serviço inválida."
                });
            }

            if (request == null ||
                string.IsNullOrWhiteSpace(request.Motivo) ||
                string.IsNullOrWhiteSpace(request.Resumo))
            {
                return BadRequest(new
                {
                    mensagem = "O motivo e o resumo da transferência são obrigatórios."
                });
            }

            var transferida =
                await _sessaoService.TransferirParaAtendimentoHumanoAsync(
                    id,
                    request.Motivo,
                    request.Resumo
                );

            if (!transferida)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            return Ok(new
            {
                mensagem = "Sessão encaminhada para atendimento humano.",
                sessionId = id,
                statusAtendimento = "AGUARDANDO_HUMANO"
            });
        }

        /// <summary>
        /// Permite que um administrador ou atendente assuma um atendimento.
        /// </summary>
        [HttpPut("{id}/assumir")]
        [Authorize(Roles = "ADMIN,ATENDENTE")]
        public async Task<IActionResult> AssumirAtendimentoHumano(Guid id)
        {
            var usuarioIdClaim = User.FindFirstValue(
                ClaimTypes.NameIdentifier
            );

            if (string.IsNullOrEmpty(usuarioIdClaim) ||
                !Guid.TryParse(usuarioIdClaim, out var usuarioId))
                return Unauthorized();

            var sessao = await _sessaoRepository.GetByIdAsync(id);

            if (sessao == null)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            sessao.AdministradorId = usuarioId;
            sessao.StatusAtendimento = "EM_ATENDIMENTO_HUMANO";

            await _sessaoRepository.UpdateAsync(sessao);

            return Ok(new
            {
                mensagem = "Atendimento assumido com sucesso pelo responsável!",
                sessionId = sessao.Id,
                statusAtendimento = sessao.StatusAtendimento,
                administradorId = sessao.AdministradorId
            });
        }

        /// <summary>
        /// Devolve o atendimento humano para o chatbot.
        /// </summary>
        [HttpPut("{id}/retomar")]
        [Authorize(Roles = "ADMIN,ATENDENTE")]
        public async Task<IActionResult> RetomarAtendimentoBot(Guid id)
        {
            var sessao = await _sessaoRepository.GetByIdAsync(id);

            if (sessao == null)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            if (sessao.Status != "EM_ANDAMENTO")
            {
                return BadRequest(new
                {
                    mensagem = "Não é possível retomar uma sessão encerrada."
                });
            }

            sessao.StatusAtendimento = "BOT";
            sessao.AdministradorId = null;

            await _sessaoRepository.UpdateAsync(sessao);

            return Ok(new
            {
                mensagem = "Atendimento devolvido ao chatbot com sucesso!",
                sessionId = sessao.Id,
                statusAtendimento = sessao.StatusAtendimento,
                administradorId = sessao.AdministradorId
            });
        }
    }

    public class AtualizarResumoRequest
    {
        public string? ResumoTags { get; set; }
    }
}
