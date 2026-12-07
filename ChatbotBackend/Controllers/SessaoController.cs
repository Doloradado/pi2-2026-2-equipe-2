using System;
using System.Collections.Generic;
using System.Security.Claims;
using System.Threading.Tasks;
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
    [Authorize]
    [Produces("application/json")]
    public class SessaoController : ControllerBase
    {
        private readonly AppDbContext _context;
        private readonly ISessaoService _sessaoService;

        public SessaoController(AppDbContext context, ISessaoService sessaoService)
        {
            _context = context;
            _sessaoService = sessaoService;
        }

        /// <summary>
        /// Lista todas as sessões de atendimento cadastradas.
        /// </summary>
        [HttpGet]
        [ProducesResponseType(typeof(IEnumerable<SessaoAtendimento>), StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        public async Task<IActionResult> GetSessoes()
        {
            var sessoes = await _sessaoService.GetSessoesAsync();
            return Ok(sessoes);
        }

        /// <summary>
        /// Obtém os detalhes de uma sessão de atendimento específica pelo ID.
        /// </summary>
        [HttpGet("{id}")]
        [ProducesResponseType(typeof(SessaoAtendimento), StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        public async Task<IActionResult> GetSessaoPorId(Guid id)
        {
            var sessao = await _sessaoService.GetSessaoPorIdAsync(id);
            if (sessao == null)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            return Ok(sessao);
        }

        /// <summary>
        /// Atualiza o resumo e as tags de uma sessão de atendimento (RF008 / RF022).
        /// </summary>
        [HttpPut("{id}/resumo")]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        public async Task<IActionResult> AtualizarResumoSessao(Guid id, [FromBody] AtualizarResumoRequest request)
        {
            var sessao = await _context.SessoesAtendimento.FindAsync(id);
            if (sessao == null)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            sessao.ResumoTags = request.ResumoTags;
            _context.SessoesAtendimento.Update(sessao);
            await _context.SaveChangesAsync();

            return Ok(new { mensagem = "Resumo e tags da sessão atualizados com sucesso!" });
        }

        /// <summary>
        /// Permite que um administrador assuma um atendimento humano (RF009 / RF023).
        /// </summary>
        [HttpPut("{id}/assumir")]
        [Authorize(Roles = "ADMIN")]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status403Forbidden)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        public async Task<IActionResult> AssumirAtendimentoHumano(Guid id)
        {
            var adminIdClaim = User.FindFirstValue(ClaimTypes.NameIdentifier);
            if (string.IsNullOrEmpty(adminIdClaim) || !Guid.TryParse(adminIdClaim, out var adminId))
                return Unauthorized();

            var sessao = await _context.SessoesAtendimento.FindAsync(id);
            if (sessao == null)
                return NotFound(new { mensagem = "Sessão não encontrada." });

            sessao.AdministradorId = adminId;
            sessao.StatusAtendimento = "EM_ATENDIMENTO_HUMANO";
            
            _context.SessoesAtendimento.Update(sessao);
            await _context.SaveChangesAsync();

            return Ok(new 
            { 
                mensagem = "Atendimento assumido com sucesso pelo administrador!", 
                sessionId = sessao.Id, 
                statusAtendimento = sessao.StatusAtendimento,
                administradorId = sessao.AdministradorId 
            });
        }
    }

    /// <summary>
    /// Modelo de contrato para atualizar o resumo e as tags de uma sessão.
    /// </summary>
    public class AtualizarResumoRequest
    {
        public string? ResumoTags { get; set; }
    }
}