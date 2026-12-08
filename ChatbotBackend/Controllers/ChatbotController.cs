
using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using System.Net.Http.Json;
using System.Security.Claims;
using System.Text.Json;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using ChatbotBackend.Data;
using ChatbotBackend.Models;
using ChatbotBackend.Services;

namespace ChatbotBackend.Controllers
{
    [ApiController]
    [Route("api/[controller]")]
    [Produces("application/json")]
    public class ChatbotController : ControllerBase
    {
        private readonly AppDbContext _context;
        private readonly GeminiService _geminiService;
        private readonly IClienteService _clienteService;
        private readonly ISessaoService _sessaoService;
        private readonly IHttpClientFactory _httpClientFactory;
        private readonly IConfiguration _configuration;

        public ChatbotController(
            AppDbContext context,
            GeminiService geminiService,
            IClienteService clienteService,
            ISessaoService sessaoService,
            IHttpClientFactory httpClientFactory,
            IConfiguration configuration)
        {
            _context = context;
            _geminiService = geminiService;
            _clienteService = clienteService;
            _sessaoService = sessaoService;
            _httpClientFactory = httpClientFactory;
            _configuration = configuration;
        }

        // =================================================================
        // ROTAS DE CLIENTES
        // =================================================================

        [HttpGet("clientes")]
        [Authorize]
        public async Task<IActionResult> GetClientes()
        {
            var clientes = await _clienteService.ObterTodosAsync();
            return Ok(clientes);
        }

        [HttpGet("clientes/{id}")]
        [Authorize]
        public async Task<IActionResult> GetClientePorId(Guid id)
        {
            var cliente = await _clienteService.ObterPorIdAsync(id);

            if (cliente == null)
                return NotFound(new { mensagem = "Cliente não encontrado." });

            return Ok(cliente);
        }

        [HttpPost("clientes")]
        [Authorize]
        public async Task<IActionResult> CriarCliente([FromBody] Cliente cliente)
        {
            try
            {
                var novoCliente = await _clienteService.CriarAsync(cliente);

                return CreatedAtAction(
                    nameof(GetClientePorId),
                    new { id = novoCliente.Id },
                    novoCliente
                );
            }
            catch (InvalidOperationException ex)
            {
                return BadRequest(new { mensagem = ex.Message });
            }
        }

        // =================================================================
        // ROTAS DE SESSÕES E HISTÓRICO
        // =================================================================

        [HttpGet("sessoes")]
        [Authorize]
        public async Task<IActionResult> GetSessoes()
        {
            var sessoes = await _sessaoService.GetSessoesAsync();
            return Ok(sessoes);
        }

        [HttpGet("sessoes/{sessaoId}/mensagens")]
        [Authorize]
        public async Task<IActionResult> GetMensagensPorSessao(Guid sessaoId)
        {
            var mensagens =
                await _sessaoService.GetMensagensDaSessaoAsync(sessaoId);

            return Ok(mensagens);
        }

        [HttpGet("sessoes/{id}")]
        [Authorize]
        public async Task<IActionResult> GetSessaoPorId(Guid id)
        {
            var sessao = await _sessaoService.GetSessaoPorIdAsync(id);

            if (sessao == null)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            return Ok(sessao);
        }

        [HttpPut("sessoes/{id}/status")]
        [Authorize]
        public async Task<IActionResult> AtualizarStatusSessao(
            Guid id,
            [FromBody] AtualizarStatusRequest request)
        {
            if (request == null || string.IsNullOrWhiteSpace(request.Status))
                return BadRequest(new { mensagem = "O campo Status é obrigatório." });

            var sucesso = await _sessaoService.AtualizarStatusSessaoAsync(
                id,
                request.Status
            );

            if (!sucesso)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            return Ok(new
            {
                mensagem = "Status da sessão atualizado com sucesso."
            });
        }

        [HttpDelete("sessoes/{id}")]
        [Authorize(Roles = "ADMIN")]
        public async Task<IActionResult> DeletarSessao(Guid id)
        {
            var sucesso = await _sessaoService.DeletarSessaoAsync(id);

            if (!sucesso)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            return Ok(new { mensagem = "Sessão removida com sucesso." });
        }

        [HttpDelete("mensagens/{id}")]
        [Authorize(Roles = "ADMIN")]
        public async Task<IActionResult> DeletarMensagem(Guid id)
        {
            var sucesso = await _sessaoService.DeletarMensagemAsync(id);

            if (!sucesso)
                return NotFound(new { mensagem = "Mensagem não encontrada." });

            return Ok(new { mensagem = "Mensagem removida com sucesso." });
        }

        // =================================================================
        // ENVIO DE MENSAGEM ADMINISTRATIVA PELO WHATSAPP
        // =================================================================

        /// <summary>
        /// Envia uma mensagem do administrador para o cliente pelo WhatsApp.
        /// </summary>
        [HttpPost("sessoes/{sessaoId:guid}/mensagens/enviar")]
        [Authorize(Roles = "ADMIN")]
        public async Task<IActionResult> EnviarMensagemWhatsApp(
            Guid sessaoId,
            [FromBody] EnviarMensagemAdminRequest request)
        {
            if (request == null || string.IsNullOrWhiteSpace(request.Mensagem))
            {
                return BadRequest(new
                {
                    mensagem = "O conteúdo da mensagem é obrigatório."
                });
            }

            var identificadorAdmin =
                User.FindFirst(ClaimTypes.NameIdentifier)?.Value ??
                User.FindFirst("nameid")?.Value ??
                User.FindFirst("sub")?.Value;

            if (!Guid.TryParse(identificadorAdmin, out var administradorId))
                return Forbid();

            var sessao = await _context.SessoesAtendimento
                .FirstOrDefaultAsync(s => s.Id == sessaoId);

            if (sessao == null)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            if (sessao.AdministradorId != administradorId)
                return Forbid();

            if (sessao.StatusAtendimento != "EM_ATENDIMENTO_HUMANO")
            {
                return BadRequest(new
                {
                    mensagem = "A sessão não está sob atendimento humano."
                });
            }

            var chaveApi = _configuration["ChatbotIA:ApiKey"];

            if (string.IsNullOrWhiteSpace(chaveApi))
            {
                return StatusCode(500, new
                {
                    mensagem = "A chave de comunicação com o WhatsApp não está configurada."
                });
            }

            try
            {
                var clienteHttp = _httpClientFactory.CreateClient("WhatsApp");

                using var requisicao = new HttpRequestMessage(
                    HttpMethod.Post,
                    "atendimentos/enviar-mensagem"
                );

                requisicao.Headers.Add("X-ChatbotIA-Key", chaveApi);

                requisicao.Content = JsonContent.Create(new
                {
                    sessionId = sessao.Id,
                    mensagem = request.Mensagem.Trim()
                });

                using var resposta = await clienteHttp.SendAsync(requisicao);

                var conteudoResposta =
                    await resposta.Content.ReadAsStringAsync();

                if (!resposta.IsSuccessStatusCode)
                {
                    return StatusCode(StatusCodes.Status502BadGateway, new
                    {
                        mensagem = "O serviço WhatsApp não conseguiu enviar a mensagem.",
                        detalhe = conteudoResposta
                    });
                }

                using var documento = JsonDocument.Parse(conteudoResposta);

                if (!documento.RootElement.TryGetProperty(
                    "idMensagemWhatsapp",
                    out var idElemento))
                {
                    return StatusCode(StatusCodes.Status502BadGateway, new
                    {
                        mensagem = "O serviço WhatsApp não retornou o ID da mensagem."
                    });
                }

                var idMensagemWhatsapp = idElemento.GetString();

                if (string.IsNullOrWhiteSpace(idMensagemWhatsapp))
                {
                    return StatusCode(StatusCodes.Status502BadGateway, new
                    {
                        mensagem = "O ID retornado pelo WhatsApp é inválido."
                    });
                }

                var novaMensagem = new HistoricoMensagem
                {
                    Id = Guid.NewGuid(),
                    SessaoId = sessao.Id,
                    IdMensagemWhatsapp = idMensagemWhatsapp,
                    Remetente = "ADMIN",
                    Conteudo = request.Mensagem.Trim(),
                    TipoMidia = "TEXTO",
                    DataEnvio = DateTime.UtcNow
                };

                var mensagemRegistrada =
                    await _sessaoService.RegistrarMensagemAsync(novaMensagem);

                return Ok(new
                {
                    mensagem = "Mensagem enviada com sucesso.",
                    mensagemRegistrada
                });
            }
            catch (TaskCanceledException)
            {
                return StatusCode(StatusCodes.Status502BadGateway, new
                {
                    mensagem = "Tempo limite excedido ao comunicar com o WhatsApp."
                });
            }
            catch (JsonException)
            {
                return StatusCode(StatusCodes.Status502BadGateway, new
                {
                    mensagem = "Resposta inválida recebida do serviço WhatsApp."
                });
            }
            catch (Exception ex)
            {
                Console.WriteLine(
                    $"Erro ao enviar mensagem administrativa: {ex.Message}"
                );

                return StatusCode(500, new
                {
                    mensagem = "Erro interno ao enviar mensagem."
                });
            }
        }

        // =================================================================
        // OUTRAS ROTAS
        // =================================================================

        [HttpPost("sessao")]
        [Authorize]
        public async Task<IActionResult> CriarSessao([FromBody] Guid clienteId)
        {
            var clienteExiste = await _context.Clientes
                .AnyAsync(c => c.Id == clienteId);

            if (!clienteExiste)
                return NotFound(new { mensagem = "Cliente não encontrado." });

            var novaSessao = new SessaoAtendimento
            {
                ClienteId = clienteId,
                Status = "EM_ANDAMENTO"
            };

            _context.SessoesAtendimento.Add(novaSessao);
            await _context.SaveChangesAsync();

            return CreatedAtAction(
                nameof(GetSessaoPorId),
                new { id = novaSessao.Id },
                novaSessao
            );
        }

        [HttpPost("mensagem")]
        [Authorize]
        public async Task<IActionResult> RegistrarMensagem(
            [FromBody] HistoricoMensagem mensagem)
        {
            try
            {
                var novaMensagem =
                    await _sessaoService.RegistrarMensagemAsync(mensagem);

                return Ok(novaMensagem);
            }
            catch (InvalidOperationException ex)
            {
                return NotFound(new { mensagem = ex.Message });
            }
            catch (ArgumentException ex)
            {
                return BadRequest(new { mensagem = ex.Message });
            }
        }

        [HttpPost("enviar")]
        [Authorize]
        public async Task<IActionResult> EnviarMensagem(
            [FromBody] EnviarMensagemGeminiRequest? request)
        {
            if (request == null || string.IsNullOrWhiteSpace(request.Mensagem))
            {
                return BadRequest(new
                {
                    Codigo = 400,
                    Erro = "Mensagem inválida",
                    Detalhe = "O campo 'mensagem' é obrigatório e não pode estar vazio."
                });
            }

            try
            {
                var respostaIa =
                    await _geminiService.EnviarMensagemAsync(request.Mensagem);

                return Ok(new
                {
                    status = "sucesso",
                    resposta = respostaIa,
                    intencao_identificada = "atendimento_geral",
                    dataHora = DateTime.UtcNow
                });
            }
            catch (Exception)
            {
                return StatusCode(500, new
                {
                    Codigo = 500,
                    Erro = "Erro ao processar a mensagem",
                    Detalhe = "Não foi possível comunicar com o serviço Gemini."
                });
            }
        }
    }

    // =================================================================
    // DTOs
    // =================================================================

    public class EnviarMensagemGeminiRequest
    {
        public string Mensagem { get; set; } = string.Empty;
    }

    public class AtualizarStatusRequest
    {
        public string Status { get; set; } = string.Empty;
    }

    public class EnviarMensagemAdminRequest
    {
        public string Mensagem { get; set; } = string.Empty;
    }
}
