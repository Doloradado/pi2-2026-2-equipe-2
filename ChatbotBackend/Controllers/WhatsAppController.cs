
using System;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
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

        public WhatsAppController(
            AppDbContext context,
            IConfiguration configuration)
        {
            _context = context;
            _configuration = configuration;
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
