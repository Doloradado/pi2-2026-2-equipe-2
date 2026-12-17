
using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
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
    public class PlanosController : ControllerBase
    {
        private readonly AppDbContext _context;

        public PlanosController(AppDbContext context)
        {
            _context = context;
        }

        [HttpGet]
        [ProducesResponseType(typeof(IEnumerable<Plano>), StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        public async Task<IActionResult> GetPlanos()
        {
            var planos = await _context.Planos
                .AsNoTracking()
                .OrderBy(p => p.Id)
                .ToListAsync();

            return Ok(planos);
        }

        [HttpGet("{id}")]
        [ProducesResponseType(typeof(Plano), StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        public async Task<IActionResult> GetPlanoPorId(int id)
        {
            var plano = await _context.Planos
                .AsNoTracking()
                .FirstOrDefaultAsync(p => p.Id == id);

            if (plano == null)
                return NotFound(new { mensagem = "Plano não encontrado." });

            return Ok(plano);
        }

        [HttpPost]
        [Authorize(Roles = "ADMIN")]
        [ProducesResponseType(typeof(Plano), StatusCodes.Status201Created)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status403Forbidden)]
        public async Task<IActionResult> CriarPlano([FromBody] Plano plano)
        {
            if (string.IsNullOrWhiteSpace(plano.Nome))
                return BadRequest(new { mensagem = "O nome do plano é obrigatório." });

            if (plano.Valor < 0)
                return BadRequest(new { mensagem = "O valor do plano não pode ser negativo." });

            var novoPlano = new Plano
            {
                Nome = plano.Nome.Trim(),
                Valor = plano.Valor,
                Descricao = plano.Descricao
            };

            _context.Planos.Add(novoPlano);
            await _context.SaveChangesAsync();

            return CreatedAtAction(
                nameof(GetPlanoPorId),
                new { id = novoPlano.Id },
                novoPlano
            );
        }

        [HttpPut("{id}")]
        [Authorize(Roles = "ADMIN")]
        [ProducesResponseType(typeof(Plano), StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status403Forbidden)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        public async Task<IActionResult> AtualizarPlano(int id, [FromBody] Plano planoAtualizado)
        {
            if (string.IsNullOrWhiteSpace(planoAtualizado.Nome))
                return BadRequest(new { mensagem = "O nome do plano é obrigatório." });

            if (planoAtualizado.Valor < 0)
                return BadRequest(new { mensagem = "O valor do plano não pode ser negativo." });

            var plano = await _context.Planos
                .FirstOrDefaultAsync(p => p.Id == id);

            if (plano == null)
                return NotFound(new { mensagem = "Plano não encontrado." });

            plano.Nome = planoAtualizado.Nome.Trim();
            plano.Valor = planoAtualizado.Valor;
            plano.Descricao = planoAtualizado.Descricao;

            await _context.SaveChangesAsync();

            return Ok(plano);
        }

        [HttpDelete("{id}")]
        [Authorize(Roles = "ADMIN")]
        [ProducesResponseType(StatusCodes.Status204NoContent)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status403Forbidden)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        [ProducesResponseType(StatusCodes.Status409Conflict)]
        public async Task<IActionResult> DeletarPlano(int id)
        {
            var plano = await _context.Planos
                .FirstOrDefaultAsync(p => p.Id == id);

            if (plano == null)
                return NotFound(new { mensagem = "Plano não encontrado." });

            var possuiClientes = await _context.Clientes
                .AnyAsync(c => c.PlanoId == id);

            if (possuiClientes)
                return Conflict(new
                {
                    mensagem = "Não é possível excluir um plano que está vinculado a clientes."
                });

            _context.Planos.Remove(plano);
            await _context.SaveChangesAsync();

            return NoContent();
        }
    }
}
