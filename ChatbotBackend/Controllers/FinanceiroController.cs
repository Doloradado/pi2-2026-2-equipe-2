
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
    public class FinanceiroController : ControllerBase
    {
        private readonly AppDbContext _context;

        public FinanceiroController(AppDbContext context)
        {
            _context = context;
        }

        [HttpGet]
        public async Task<IActionResult> Listar()
        {
            var registros = await _context.Financeiros
                .AsNoTracking()
                .OrderByDescending(f => f.DataCriacao)
                .Select(f => new
                {
                    f.Id,
                    f.ClienteId,
                    ClienteNome = f.Cliente != null ? f.Cliente.Nome : null,
                    f.Valor,
                    f.Status,
                    f.DataVencimento,
                    f.DataPagamento,
                    f.DataCriacao
                })
                .ToListAsync();

            return Ok(registros);
        }

        [HttpGet("{id}")]
        public async Task<IActionResult> BuscarPorId(int id)
        {
            var registro = await _context.Financeiros
                .AsNoTracking()
                .Where(f => f.Id == id)
                .Select(f => new
                {
                    f.Id,
                    f.ClienteId,
                    ClienteNome = f.Cliente != null ? f.Cliente.Nome : null,
                    f.Valor,
                    f.Status,
                    f.DataVencimento,
                    f.DataPagamento,
                    f.DataCriacao
                })
                .FirstOrDefaultAsync();

            if (registro == null)
                return NotFound(new { mensagem = "Registro financeiro não encontrado." });

            return Ok(registro);
        }

        [HttpGet("cliente/{clienteId}")]
        public async Task<IActionResult> ListarPorCliente(Guid clienteId)
        {
            var clienteExiste = await _context.Clientes
                .AnyAsync(c => c.Id == clienteId);

            if (!clienteExiste)
                return NotFound(new { mensagem = "Cliente não encontrado." });

            var registros = await _context.Financeiros
                .AsNoTracking()
                .Where(f => f.ClienteId == clienteId)
                .OrderByDescending(f => f.DataCriacao)
                .Select(f => new
                {
                    f.Id,
                    f.ClienteId,
                    f.Valor,
                    f.Status,
                    f.DataVencimento,
                    f.DataPagamento,
                    f.DataCriacao
                })
                .ToListAsync();

            return Ok(registros);
        }

        [HttpPost]
        [Authorize(Roles = "ADMIN")]
        public async Task<IActionResult> Criar([FromBody] Financeiro request)
        {
            if (request.Valor <= 0)
                return BadRequest(new { mensagem = "O valor deve ser maior que zero." });

            var clienteExiste = await _context.Clientes
                .AnyAsync(c => c.Id == request.ClienteId && !c.Excluido);

            if (!clienteExiste)
                return BadRequest(new { mensagem = "Cliente não encontrado ou está excluído." });

            request.Id = 0;
            request.DataCriacao = DateTime.UtcNow;

            _context.Financeiros.Add(request);
            await _context.SaveChangesAsync();

            return CreatedAtAction(
                nameof(BuscarPorId),
                new { id = request.Id },
                request
            );
        }

        [HttpPut("{id}")]
        [Authorize(Roles = "ADMIN")]
        public async Task<IActionResult> Atualizar(int id, [FromBody] Financeiro request)
        {
            var registro = await _context.Financeiros
                .FirstOrDefaultAsync(f => f.Id == id);

            if (registro == null)
                return NotFound(new { mensagem = "Registro financeiro não encontrado." });

            if (request.Valor <= 0)
                return BadRequest(new { mensagem = "O valor deve ser maior que zero." });

            var clienteExiste = await _context.Clientes
                .AnyAsync(c => c.Id == request.ClienteId);

            if (!clienteExiste)
                return BadRequest(new { mensagem = "Cliente não encontrado." });

            registro.ClienteId = request.ClienteId;
            registro.Valor = request.Valor;
            registro.Status = request.Status;
            registro.DataVencimento = request.DataVencimento;
            registro.DataPagamento = request.DataPagamento;

            await _context.SaveChangesAsync();

            return Ok(new
            {
                mensagem = "Registro financeiro atualizado com sucesso.",
                registro.Id,
                registro.ClienteId,
                registro.Valor,
                registro.Status,
                registro.DataVencimento,
                registro.DataPagamento,
                registro.DataCriacao
            });
        }
    }
}
