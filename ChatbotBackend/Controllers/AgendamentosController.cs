
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using ChatbotBackend.Data;
using ChatbotBackend.Models;

namespace ChatbotBackend.Controllers
{
    [ApiController]
    [Route("api/[controller]")]
    [Authorize]
    [Produces("application/json")]
    public class AgendamentosController : ControllerBase
    {
        private readonly AppDbContext _context;

        public AgendamentosController(AppDbContext context)
        {
            _context = context;
        }

        [HttpGet]
        public async Task<IActionResult> Listar()
        {
            var agendamentos = await _context.Agendamentos
                .AsNoTracking()
                .OrderBy(a => a.DataHora)
                .Select(a => new
                {
                    a.Id,
                    a.ClienteId,
                    ClienteNome = a.Cliente != null ? a.Cliente.Nome : null,
                    a.DataHora,
                    a.Status,
                    a.Observacao,
                    a.DataCriacao
                })
                .ToListAsync();

            return Ok(agendamentos);
        }

        [HttpGet("{id}")]
        public async Task<IActionResult> BuscarPorId(int id)
        {
            var agendamento = await _context.Agendamentos
                .AsNoTracking()
                .Where(a => a.Id == id)
                .Select(a => new
                {
                    a.Id,
                    a.ClienteId,
                    ClienteNome = a.Cliente != null ? a.Cliente.Nome : null,
                    a.DataHora,
                    a.Status,
                    a.Observacao,
                    a.DataCriacao
                })
                .FirstOrDefaultAsync();

            if (agendamento == null)
                return NotFound(new { mensagem = "Agendamento não encontrado." });

            return Ok(agendamento);
        }

        [HttpGet("cliente/{clienteId}")]
        public async Task<IActionResult> ListarPorCliente(Guid clienteId)
        {
            var clienteExiste = await _context.Clientes
                .AnyAsync(c => c.Id == clienteId);

            if (!clienteExiste)
                return NotFound(new { mensagem = "Cliente não encontrado." });

            var agendamentos = await _context.Agendamentos
                .AsNoTracking()
                .Where(a => a.ClienteId == clienteId)
                .OrderByDescending(a => a.DataHora)
                .Select(a => new
                {
                    a.Id,
                    a.ClienteId,
                    a.DataHora,
                    a.Status,
                    a.Observacao,
                    a.DataCriacao
                })
                .ToListAsync();

            return Ok(agendamentos);
        }

        [HttpPost]
        [Authorize(Roles = "ADMIN")]
        public async Task<IActionResult> Criar([FromBody] Agendamento request)
        {
            if (request.DataHora == default)
                return BadRequest(new { mensagem = "Informe uma data e horário válidos." });

            if (request.DataHora <= DateTime.Now)
                return BadRequest(new { mensagem = "O agendamento deve ser para uma data futura." });

            var clienteExiste = await _context.Clientes
                .AnyAsync(c => c.Id == request.ClienteId && !c.Excluido);

            if (!clienteExiste)
                return BadRequest(new { mensagem = "Cliente não encontrado ou está excluído." });

            request.Id = 0;
            request.DataCriacao = DateTime.UtcNow;
            request.Status = "AGENDADO";

            _context.Agendamentos.Add(request);
            await _context.SaveChangesAsync();

            return CreatedAtAction(
                nameof(BuscarPorId),
                new { id = request.Id },
                request
            );
        }

        [HttpPut("{id}")]
        [Authorize(Roles = "ADMIN")]
        public async Task<IActionResult> Atualizar(int id, [FromBody] Agendamento request)
        {
            var agendamento = await _context.Agendamentos
                .FirstOrDefaultAsync(a => a.Id == id);

            if (agendamento == null)
                return NotFound(new { mensagem = "Agendamento não encontrado." });

            if (request.DataHora == default)
                return BadRequest(new { mensagem = "Informe uma data e horário válidos." });

            var clienteExiste = await _context.Clientes
                .AnyAsync(c => c.Id == request.ClienteId);

            if (!clienteExiste)
                return BadRequest(new { mensagem = "Cliente não encontrado." });

            if (string.IsNullOrWhiteSpace(request.Status))
                return BadRequest(new { mensagem = "Informe o status do agendamento." });

            if (request.Status.Length > 30)
                return BadRequest(new { mensagem = "O status deve ter no máximo 30 caracteres." });

            agendamento.ClienteId = request.ClienteId;
            agendamento.DataHora = request.DataHora;
            agendamento.Status = request.Status.Trim().ToUpperInvariant();
            agendamento.Observacao = request.Observacao;

            await _context.SaveChangesAsync();

            return Ok(new
            {
                mensagem = "Agendamento atualizado com sucesso.",
                agendamento.Id,
                agendamento.ClienteId,
                agendamento.DataHora,
                agendamento.Status,
                agendamento.Observacao,
                agendamento.DataCriacao
            });
        }
    }
}
