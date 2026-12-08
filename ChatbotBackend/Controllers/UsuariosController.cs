
using System;
using System.ComponentModel.DataAnnotations;
using System.Linq;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using ChatbotBackend.Data;
using ChatbotBackend.Models;
using Npgsql;

namespace ChatbotBackend.Controllers
{
    [ApiController]
    [Route("api/[controller]")]
    [Authorize(Roles = "ADMIN")]
    [Produces("application/json")]
    public class UsuariosController : ControllerBase
    {
        private readonly AppDbContext _context;
        private readonly PasswordHasher<Administrador> _passwordHasher;

        public UsuariosController(AppDbContext context)
        {
            _context = context;
            _passwordHasher = new PasswordHasher<Administrador>();
        }

        [HttpGet("atendentes")]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status403Forbidden)]
        public async Task<IActionResult> ListarAtendentes()
        {
            var atendentes = await _context.Administradores
                .AsNoTracking()
                .Where(u => u.TipoUsuario == "ATENDENTE")
                .OrderBy(u => u.Nome)
                .Select(u => new
                {
                    u.Id,
                    u.Nome,
                    u.Email,
                    u.Telefone,
                    u.DataCriacao
                })
                .ToListAsync();

            return Ok(atendentes);
        }

        [HttpPost("atendentes")]
        [ProducesResponseType(StatusCodes.Status201Created)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status403Forbidden)]
        [ProducesResponseType(StatusCodes.Status409Conflict)]
        public async Task<IActionResult> CriarAtendente(
            [FromBody] CriarAtendenteRequest request)
        {
            if (!ModelState.IsValid)
                return BadRequest(ModelState);

            var email = request.Email.Trim();

            var emailExistente = await _context.Administradores
                .AnyAsync(u => u.Email.ToLower() == email.ToLower());

            if (emailExistente)
            {
                return Conflict(new
                {
                    mensagem = "Este e-mail já está cadastrado no sistema."
                });
            }

            var atendente = new Administrador
            {
                Id = Guid.NewGuid(),
                Nome = request.Nome.Trim(),
                Email = email,
                Telefone = request.Telefone?.Trim(),
                TipoUsuario = "ATENDENTE",
                DataCriacao = DateTime.UtcNow
            };

            atendente.SenhaHash = _passwordHasher.HashPassword(
                atendente,
                request.Senha
            );

            _context.Administradores.Add(atendente);

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateException erro) when (
                erro.InnerException is PostgresException postgresErro &&
                postgresErro.SqlState == PostgresErrorCodes.UniqueViolation)
            {
                return Conflict(new
                {
                    mensagem = "Este e-mail já está cadastrado no sistema."
                });
            }

            return Created(
                $"/api/Usuarios/atendentes/{atendente.Id}",
                new
                {
                    mensagem = "Atendente cadastrado com sucesso.",
                    atendente = new
                    {
                        atendente.Id,
                        atendente.Nome,
                        atendente.Email,
                        atendente.Telefone,
                        atendente.TipoUsuario,
                        atendente.DataCriacao
                    }
                }
            );
        }

        [HttpPut("atendentes/{id:guid}")]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status403Forbidden)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        [ProducesResponseType(StatusCodes.Status409Conflict)]
        public async Task<IActionResult> AtualizarAtendente(
            Guid id,
            [FromBody] AtualizarAtendenteRequest request)
        {
            if (!ModelState.IsValid)
                return BadRequest(ModelState);

            var atendente = await _context.Administradores
                .FirstOrDefaultAsync(u =>
                    u.Id == id &&
                    u.TipoUsuario == "ATENDENTE");

            if (atendente == null)
            {
                return NotFound(new
                {
                    mensagem = "Atendente não encontrado."
                });
            }

            var email = request.Email.Trim();

            var emailExistente = await _context.Administradores
                .AnyAsync(u =>
                    u.Email.ToLower() == email.ToLower() &&
                    u.Id != id);

            if (emailExistente)
            {
                return Conflict(new
                {
                    mensagem = "Este e-mail já está cadastrado no sistema."
                });
            }

            atendente.Nome = request.Nome.Trim();
            atendente.Email = email;
            atendente.Telefone = request.Telefone?.Trim();

            await _context.SaveChangesAsync();

            return Ok(new
            {
                mensagem = "Atendente atualizado com sucesso.",
                atendente = new
                {
                    atendente.Id,
                    atendente.Nome,
                    atendente.Email,
                    atendente.Telefone,
                    atendente.TipoUsuario,
                    atendente.DataCriacao
                }
            });
        }
    }

    public class CriarAtendenteRequest
    {
        [Required(ErrorMessage = "O nome é obrigatório.")]
        [MaxLength(150)]
        public string Nome { get; set; } = string.Empty;

        [Required(ErrorMessage = "O e-mail é obrigatório.")]
        [EmailAddress(ErrorMessage = "Informe um e-mail válido.")]
        [MaxLength(150)]
        public string Email { get; set; } = string.Empty;

        [Required(ErrorMessage = "A senha é obrigatória.")]
        [MinLength(8, ErrorMessage = "A senha deve ter pelo menos 8 caracteres.")]
        public string Senha { get; set; } = string.Empty;

        [MaxLength(20)]
        public string? Telefone { get; set; }
    }

    public class AtualizarAtendenteRequest
    {
        [Required(ErrorMessage = "O nome é obrigatório.")]
        [MaxLength(150)]
        public string Nome { get; set; } = string.Empty;

        [Required(ErrorMessage = "O e-mail é obrigatório.")]
        [EmailAddress(ErrorMessage = "Informe um e-mail válido.")]
        [MaxLength(150)]
        public string Email { get; set; } = string.Empty;

        [MaxLength(20)]
        public string? Telefone { get; set; }
    }
}
