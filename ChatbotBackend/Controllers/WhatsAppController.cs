
using System;
using System.Linq;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using ChatbotBackend.Data;
using ChatbotBackend.Models;

namespace ChatbotBackend.Controllers
{
    [ApiController]
    [Route("api/[controller]")]
    [Produces("application/json")]
    public class WhatsAppController : ControllerBase
    {
        private readonly AppDbContext _context;
        private readonly IConfiguration _configuration;
        private readonly IHttpClientFactory _httpClientFactory;

        public WhatsAppController(
            AppDbContext context,
            IConfiguration configuration,
            IHttpClientFactory httpClientFactory)
        {
            _context = context;
            _configuration = configuration;
            _httpClientFactory = httpClientFactory;
        }

        private bool ValidarChaveServico()
        {
            var chaveConfigurada = _configuration["ChatbotIA:ApiKey"];
            var chaveRecebida = Request.Headers["X-ChatbotIA-Key"].ToString();

            if (string.IsNullOrWhiteSpace(chaveConfigurada) ||
                string.IsNullOrWhiteSpace(chaveRecebida))
            {
                return false;
            }

            var configurada = Encoding.UTF8.GetBytes(chaveConfigurada);
            var recebida = Encoding.UTF8.GetBytes(chaveRecebida);

            return configurada.Length == recebida.Length &&
                CryptographicOperations.FixedTimeEquals(
                    configurada,
                    recebida
                );
        }

        private static string NormalizarTelefone(string telefone)
        {
            return new string(telefone.Where(char.IsDigit).ToArray());
        }

        // ================================================================
        // CONEXÃO WHATSAPP / QR CODE
        // ================================================================

        /// <summary>
        /// Consulta o estado da conexão WhatsApp e obtém o QR Code
        /// disponibilizado internamente pelo serviço Baileys.
        /// Acesso exclusivo para administradores e atendentes.
        /// </summary>
        [HttpGet("conexao/status")]
        [Authorize(Roles = "ADMIN,ATENDENTE")]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status502BadGateway)]
        [ProducesResponseType(StatusCodes.Status503ServiceUnavailable)]
        [ProducesResponseType(StatusCodes.Status504GatewayTimeout)]
        public async Task<IActionResult> ConsultarStatusConexaoWhatsApp()
        {
            Response.Headers["Cache-Control"] =
                "no-store, no-cache, must-revalidate";

            Response.Headers["Pragma"] = "no-cache";

            var chaveApi = _configuration["ChatbotIA:ApiKey"];

            if (string.IsNullOrWhiteSpace(chaveApi))
            {
                return StatusCode(
                    StatusCodes.Status503ServiceUnavailable,
                    new
                    {
                        mensagem =
                            "A chave de comunicação com o serviço WhatsApp não está configurada."
                    }
                );
            }

            try
            {
                var clienteHttp =
                    _httpClientFactory.CreateClient("WhatsApp");

                using var requisicao = new HttpRequestMessage(
                    HttpMethod.Get,
                    "conexao/status"
                );

                requisicao.Headers.Add(
                    "X-ChatbotIA-Key",
                    chaveApi
                );

                using var timeout =
                    new CancellationTokenSource(TimeSpan.FromSeconds(8));

                using var tokenVinculado =
                    CancellationTokenSource.CreateLinkedTokenSource(
                        HttpContext.RequestAborted,
                        timeout.Token
                    );

                using var resposta = await clienteHttp.SendAsync(
                    requisicao,
                    HttpCompletionOption.ResponseHeadersRead,
                    tokenVinculado.Token
                );

                if (!resposta.IsSuccessStatusCode)
                {
                    Console.WriteLine(
                        $"Erro ao consultar conexão WhatsApp. HTTP {(int)resposta.StatusCode}."
                    );

                    return StatusCode(
                        StatusCodes.Status502BadGateway,
                        new
                        {
                            mensagem =
                                "O serviço WhatsApp retornou um erro ao consultar o estado da conexão.",
                            statusServico = (int)resposta.StatusCode
                        }
                    );
                }

                var conteudo = await resposta.Content.ReadAsStringAsync(
                    tokenVinculado.Token
                );

                if (string.IsNullOrWhiteSpace(conteudo))
                {
                    return StatusCode(
                        StatusCodes.Status502BadGateway,
                        new
                        {
                            mensagem =
                                "O serviço WhatsApp retornou uma resposta vazia."
                        }
                    );
                }

                using var documento = JsonDocument.Parse(conteudo);

                var dados = documento.RootElement;

                // Valida o formato recebido do serviço Baileys.
                if (
                    dados.ValueKind != JsonValueKind.Object ||
                    !dados.TryGetProperty("status", out var status) ||
                    status.ValueKind != JsonValueKind.String ||
                    !dados.TryGetProperty("conectado", out var conectado) ||
                    (
                        conectado.ValueKind != JsonValueKind.True &&
                        conectado.ValueKind != JsonValueKind.False
                    ) ||
                    !dados.TryGetProperty("qrCode", out var qrCode) ||
                    (
                        qrCode.ValueKind != JsonValueKind.String &&
                        qrCode.ValueKind != JsonValueKind.Null
                    )
                )
                {
                    return StatusCode(
                        StatusCodes.Status502BadGateway,
                        new
                        {
                            mensagem =
                                "O serviço WhatsApp retornou dados de conexão em formato inválido."
                        }
                    );
                }

                return Ok(dados.Clone());
            }
            catch (OperationCanceledException)
                when (!HttpContext.RequestAborted.IsCancellationRequested)
            {
                return StatusCode(
                    StatusCodes.Status504GatewayTimeout,
                    new
                    {
                        mensagem =
                            "Tempo limite excedido ao consultar a conexão WhatsApp."
                    }
                );
            }
            catch (HttpRequestException ex)
            {
                Console.WriteLine(
                    $"Falha de comunicação com WhatsAppService: {ex.Message}"
                );

                return StatusCode(
                    StatusCodes.Status503ServiceUnavailable,
                    new
                    {
                        mensagem =
                            "Não foi possível conectar ao serviço WhatsApp."
                    }
                );
            }
            catch (JsonException ex)
            {
                Console.WriteLine(
                    $"Resposta JSON inválida do WhatsAppService: {ex.Message}"
                );

                return StatusCode(
                    StatusCodes.Status502BadGateway,
                    new
                    {
                        mensagem =
                            "Não foi possível interpretar o estado da conexão WhatsApp."
                    }
                );
            }
            catch (InvalidOperationException ex)
            {
                Console.WriteLine(
                    $"Configuração inválida do HttpClient WhatsApp: {ex.Message}"
                );

                return StatusCode(
                    StatusCodes.Status503ServiceUnavailable,
                    new
                    {
                        mensagem =
                            "A comunicação com o serviço WhatsApp não está configurada corretamente."
                    }
                );
            }
        }

        /// <summary>
        /// Solicita uma nova autenticação do WhatsApp quando a conexão
        /// estiver desconectada ou em estado de erro.
        /// Acesso exclusivo para administradores e atendentes.
        /// </summary>
        [HttpPost("conexao/reiniciar")]
        [Authorize(Roles = "ADMIN,ATENDENTE")]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status202Accepted)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status409Conflict)]
        [ProducesResponseType(StatusCodes.Status502BadGateway)]
        [ProducesResponseType(StatusCodes.Status503ServiceUnavailable)]
        [ProducesResponseType(StatusCodes.Status504GatewayTimeout)]
        public async Task<IActionResult> ReiniciarConexaoWhatsApp()
        {
            Response.Headers["Cache-Control"] =
                "no-store, no-cache, must-revalidate";

            Response.Headers["Pragma"] = "no-cache";

            var chaveApi = _configuration["ChatbotIA:ApiKey"];

            if (string.IsNullOrWhiteSpace(chaveApi))
            {
                return StatusCode(
                    StatusCodes.Status503ServiceUnavailable,
                    new
                    {
                        mensagem =
                            "A chave de comunicação com o serviço WhatsApp não está configurada."
                    }
                );
            }

            try
            {
                var clienteHttp =
                    _httpClientFactory.CreateClient("WhatsApp");

                using var requisicao = new HttpRequestMessage(
                    HttpMethod.Post,
                    "conexao/reiniciar"
                );

                requisicao.Headers.Add(
                    "X-ChatbotIA-Key",
                    chaveApi
                );

                using var timeout =
                    new CancellationTokenSource(TimeSpan.FromSeconds(8));

                using var tokenVinculado =
                    CancellationTokenSource.CreateLinkedTokenSource(
                        HttpContext.RequestAborted,
                        timeout.Token
                    );

                using var resposta = await clienteHttp.SendAsync(
                    requisicao,
                    HttpCompletionOption.ResponseHeadersRead,
                    tokenVinculado.Token
                );

                var conteudo = await resposta.Content.ReadAsStringAsync(
                    tokenVinculado.Token
                );

                if (string.IsNullOrWhiteSpace(conteudo))
                {
                    return StatusCode(
                        StatusCodes.Status502BadGateway,
                        new
                        {
                            mensagem =
                                "O serviço WhatsApp retornou uma resposta vazia ao solicitar a reinicialização."
                        }
                    );
                }

                using var documento = JsonDocument.Parse(conteudo);

                var dados = documento.RootElement;

                if (dados.ValueKind != JsonValueKind.Object)
                {
                    return StatusCode(
                        StatusCodes.Status502BadGateway,
                        new
                        {
                            mensagem =
                                "O serviço WhatsApp retornou dados inválidos ao solicitar a reinicialização."
                        }
                    );
                }

                // O serviço pode responder 200 quando já existe um QR Code,
                // 202 quando iniciou uma nova tentativa ou 409 quando não
                // permite reiniciar no estado atual.
                if (resposta.StatusCode == System.Net.HttpStatusCode.Conflict)
                {
                    return Conflict(dados.Clone());
                }

                if (!resposta.IsSuccessStatusCode)
                {
                    Console.WriteLine(
                        $"Erro ao reiniciar conexão WhatsApp. HTTP {(int)resposta.StatusCode}."
                    );

                    return StatusCode(
                        StatusCodes.Status502BadGateway,
                        new
                        {
                            mensagem =
                                "O serviço WhatsApp não conseguiu reiniciar a conexão.",
                            statusServico = (int)resposta.StatusCode,
                            respostaServico = dados.Clone()
                        }
                    );
                }

                return StatusCode(
                    (int)resposta.StatusCode,
                    dados.Clone()
                );
            }
            catch (OperationCanceledException)
                when (!HttpContext.RequestAborted.IsCancellationRequested)
            {
                return StatusCode(
                    StatusCodes.Status504GatewayTimeout,
                    new
                    {
                        mensagem =
                            "Tempo limite excedido ao solicitar a reinicialização do WhatsApp."
                    }
                );
            }
            catch (HttpRequestException ex)
            {
                Console.WriteLine(
                    $"Falha de comunicação ao reiniciar WhatsAppService: {ex.Message}"
                );

                return StatusCode(
                    StatusCodes.Status503ServiceUnavailable,
                    new
                    {
                        mensagem =
                            "Não foi possível comunicar com o serviço WhatsApp."
                    }
                );
            }
            catch (JsonException ex)
            {
                Console.WriteLine(
                    $"Resposta JSON inválida ao reiniciar WhatsAppService: {ex.Message}"
                );

                return StatusCode(
                    StatusCodes.Status502BadGateway,
                    new
                    {
                        mensagem =
                            "Não foi possível interpretar a resposta da reinicialização do WhatsApp."
                    }
                );
            }
            catch (InvalidOperationException ex)
            {
                Console.WriteLine(
                    $"Configuração inválida do HttpClient WhatsApp: {ex.Message}"
                );

                return StatusCode(
                    StatusCodes.Status503ServiceUnavailable,
                    new
                    {
                        mensagem =
                            "A comunicação com o serviço WhatsApp não está configurada corretamente."
                    }
                );
            }
        }

        // ================================================================
        // SESSÕES
        // ================================================================

        /// <summary>
        /// Localiza ou cria o cliente e sua sessão ativa pelo telefone.
        /// Clientes anteriormente excluídos são reativados automaticamente.
        /// O ID da sessão é gerado pelo backend e persistido no PostgreSQL.
        /// </summary>
        [HttpPost("sessao")]
        [AllowAnonymous]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        public async Task<IActionResult> CriarOuObterSessao(
            [FromBody] CriarSessaoWhatsAppRequest request)
        {
            if (!ValidarChaveServico())
            {
                return Unauthorized(new
                {
                    mensagem = "Chave de autenticação inválida ou não configurada."
                });
            }

            if (request == null ||
                string.IsNullOrWhiteSpace(request.Telefone))
            {
                return BadRequest(new
                {
                    mensagem = "Informe um telefone válido."
                });
            }

            var telefone = NormalizarTelefone(request.Telefone);

            if (telefone.Length < 10 || telefone.Length > 15)
            {
                return BadRequest(new
                {
                    mensagem = "Número de telefone inválido."
                });
            }

            var cliente = await _context.Clientes
                .FirstOrDefaultAsync(c => c.TelefoneWhatsapp == telefone);

            if (cliente != null && cliente.Excluido)
            {
                cliente.Excluido = false;
                await _context.SaveChangesAsync();

                Console.WriteLine(
                    $"Cliente reativado automaticamente pelo WhatsApp: {telefone}"
                );
            }

            if (cliente == null)
            {
                cliente = new Cliente
                {
                    Id = Guid.NewGuid(),
                    TelefoneWhatsapp = telefone,
                    DataCadastro = DateTime.UtcNow,
                    Excluido = false
                };

                _context.Clientes.Add(cliente);
            }

            var sessaoExistente = await _context.SessoesAtendimento
                .Where(s =>
                    s.ClienteId == cliente.Id &&
                    s.Status == "EM_ANDAMENTO" &&
                    s.DataFim == null)
                .OrderByDescending(s => s.DataInicio)
                .FirstOrDefaultAsync();

            if (sessaoExistente != null)
            {
                return Ok(new
                {
                    sessionId = sessaoExistente.Id,
                    clienteId = cliente.Id,
                    telefone = cliente.TelefoneWhatsapp,
                    status = sessaoExistente.Status,
                    statusAtendimento = sessaoExistente.StatusAtendimento,
                    mensagem = "Sessão em andamento reutilizada."
                });
            }

            var novaSessao = new SessaoAtendimento
            {
                Id = Guid.NewGuid(),
                ClienteId = cliente.Id,
                Status = "EM_ANDAMENTO",
                StatusAtendimento = "BOT",
                DataInicio = DateTime.UtcNow,
                DataFim = null
            };

            _context.SessoesAtendimento.Add(novaSessao);

            await _context.SaveChangesAsync();

            return Ok(new
            {
                sessionId = novaSessao.Id,
                clienteId = cliente.Id,
                telefone = cliente.TelefoneWhatsapp,
                status = novaSessao.Status,
                statusAtendimento = novaSessao.StatusAtendimento,
                mensagem = "Cliente e sessão registrados com sucesso."
            });
        }

        /// <summary>
        /// Consulta o telefone associado a uma sessão.
        /// Utilizado pelo serviço WhatsApp para enviar mensagens administrativas.
        /// </summary>
        [HttpGet("sessao/{id:guid}/contato")]
        [AllowAnonymous]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        public async Task<IActionResult> ConsultarContatoSessao(Guid id)
        {
            if (!ValidarChaveServico())
            {
                return Unauthorized(new
                {
                    mensagem = "Chave de autenticação inválida ou não configurada."
                });
            }

            var contato = await _context.SessoesAtendimento
                .AsNoTracking()
                .Where(s => s.Id == id)
                .Select(s => new
                {
                    sessionId = s.Id,
                    telefone = s.Cliente!.TelefoneWhatsapp,
                    status = s.Status,
                    statusAtendimento = s.StatusAtendimento
                })
                .FirstOrDefaultAsync();

            if (contato == null)
            {
                return NotFound(new
                {
                    mensagem = "Sessão não encontrada."
                });
            }

            return Ok(contato);
        }

        /// <summary>
        /// Consulta o estado atual de uma sessão.
        /// </summary>
        [HttpGet("sessao/{id:guid}/status")]
        [AllowAnonymous]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        public async Task<IActionResult> ConsultarStatusSessao(Guid id)
        {
            if (!ValidarChaveServico())
            {
                return Unauthorized(new
                {
                    mensagem = "Chave de autenticação inválida ou não configurada."
                });
            }

            var sessao = await _context.SessoesAtendimento
                .AsNoTracking()
                .Where(s => s.Id == id)
                .Select(s => new
                {
                    s.Id,
                    s.Status,
                    s.StatusAtendimento
                })
                .FirstOrDefaultAsync();

            if (sessao == null)
            {
                return NotFound(new
                {
                    mensagem = "Sessão não encontrada."
                });
            }

            return Ok(new
            {
                sessionId = sessao.Id,
                status = sessao.Status,
                statusAtendimento = sessao.StatusAtendimento
            });
        }

        /// <summary>
        /// Devolve o atendimento ao bot, atualizando o estado oficial no banco.
        /// O histórico da conversa é preservado.
        /// </summary>
        [HttpPut("sessao/{id:guid}/retomar")]
        [AllowAnonymous]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        [ProducesResponseType(StatusCodes.Status409Conflict)]
        public async Task<IActionResult> RetomarAtendimento(Guid id)
        {
            if (!ValidarChaveServico())
            {
                return Unauthorized(new
                {
                    mensagem = "Chave de autenticação inválida ou não configurada."
                });
            }

            var sessao = await _context.SessoesAtendimento
                .FirstOrDefaultAsync(s => s.Id == id);

            if (sessao == null)
            {
                return NotFound(new
                {
                    mensagem = "Sessão não encontrada."
                });
            }

            if (sessao.Status != "EM_ANDAMENTO" || sessao.DataFim != null)
            {
                return Conflict(new
                {
                    mensagem = "Não é possível retomar uma sessão finalizada."
                });
            }

            sessao.StatusAtendimento = "BOT";
            sessao.AdministradorId = null;

            await _context.SaveChangesAsync();

            return Ok(new
            {
                mensagem = "Atendimento devolvido ao bot com sucesso.",
                sessionId = sessao.Id,
                statusAtendimento = sessao.StatusAtendimento
            });
        }

        /// <summary>
        /// Registra uma mensagem no histórico persistido no PostgreSQL.
        /// </summary>
        [HttpPost("mensagem")]
        [AllowAnonymous]
        [ProducesResponseType(StatusCodes.Status201Created)]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        public async Task<IActionResult> RegistrarMensagem(
            [FromBody] RegistrarMensagemWhatsAppRequest request)
        {
            if (!ValidarChaveServico())
            {
                return Unauthorized(new
                {
                    mensagem = "Chave de autenticação inválida ou não configurada."
                });
            }

            if (request == null ||
                request.SessionId == Guid.Empty ||
                string.IsNullOrWhiteSpace(request.Remetente) ||
                string.IsNullOrWhiteSpace(request.Conteudo))
            {
                return BadRequest(new
                {
                    mensagem = "Informe a sessão, o remetente e o conteúdo da mensagem."
                });
            }

            var remetente = request.Remetente.Trim().ToUpperInvariant();

            if (remetente != "CLIENTE" &&
                remetente != "BOT" &&
                remetente != "ATENDENTE" &&
                remetente != "ADMIN")
            {
                return BadRequest(new
                {
                    mensagem = "Remetente inválido. Utilize CLIENTE, BOT, ATENDENTE ou ADMIN."
                });
            }

            var tipoMidia = string.IsNullOrWhiteSpace(request.TipoMidia)
                ? "TEXTO"
                : request.TipoMidia.Trim().ToUpperInvariant();

            if (tipoMidia.Length > 20)
            {
                return BadRequest(new
                {
                    mensagem = "O tipo de mídia deve ter no máximo 20 caracteres."
                });
            }

            var idMensagemWhatsapp = string.IsNullOrWhiteSpace(
                request.IdMensagemWhatsapp)
                ? null
                : request.IdMensagemWhatsapp.Trim();

            if (idMensagemWhatsapp != null)
            {
                var mensagemExistente = await _context.HistoricoMensagens
                    .AsNoTracking()
                    .AnyAsync(m =>
                        m.IdMensagemWhatsapp == idMensagemWhatsapp);

                if (mensagemExistente)
                {
                    return Ok(new
                    {
                        mensagem = "Mensagem já registrada.",
                        duplicada = true
                    });
                }
            }

            var sessaoExiste = await _context.SessoesAtendimento
                .AsNoTracking()
                .AnyAsync(s => s.Id == request.SessionId);

            if (!sessaoExiste)
            {
                return NotFound(new
                {
                    mensagem = "Sessão de atendimento não encontrada."
                });
            }

            var historico = new HistoricoMensagem
            {
                Id = Guid.NewGuid(),
                SessaoId = request.SessionId,
                IdMensagemWhatsapp = idMensagemWhatsapp,
                Remetente = remetente,
                Conteudo = request.Conteudo.Trim(),
                TipoMidia = tipoMidia,
                DataEnvio = DateTime.UtcNow
            };

            _context.HistoricoMensagens.Add(historico);

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateException)
            {
                if (idMensagemWhatsapp != null)
                {
                    var duplicada = await _context.HistoricoMensagens
                        .AsNoTracking()
                        .AnyAsync(m =>
                            m.IdMensagemWhatsapp == idMensagemWhatsapp);

                    if (duplicada)
                    {
                        return Ok(new
                        {
                            mensagem = "Mensagem já registrada.",
                            duplicada = true
                        });
                    }
                }

                throw;
            }

            return StatusCode(StatusCodes.Status201Created, new
            {
                mensagem = "Mensagem registrada no histórico com sucesso.",
                id = historico.Id,
                sessionId = historico.SessaoId,
                idMensagemWhatsapp = historico.IdMensagemWhatsapp,
                remetente = historico.Remetente
            });
        }
    }

    public class CriarSessaoWhatsAppRequest
    {
        public string Telefone { get; set; } = string.Empty;
    }

    public class RegistrarMensagemWhatsAppRequest
    {
        public Guid SessionId { get; set; }
        public string? IdMensagemWhatsapp { get; set; }
        public string Remetente { get; set; } = string.Empty;
        public string Conteudo { get; set; } = string.Empty;
        public string? TipoMidia { get; set; }
    }
}
