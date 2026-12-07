
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.IdentityModel.Tokens;
using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using System.Text;
using System.ComponentModel.DataAnnotations;
using ChatbotBackend.Data;
using ChatbotBackend.Models;

namespace ChatbotBackend.Controllers
{
    [ApiController]
    [Route("api/[controller]")]
    [Produces("application/json")]
    public class AuthController : ControllerBase
    {
        private readonly AppDbContext _context;

        public AuthController(AppDbContext context)
        {
            _context = context;
        }

        /// <summary>
        /// Autentica um administrador e gera um Token JWT.
        /// </summary>
        /// <param name="request">Credenciais de acesso (e-mail e senha).</param>
        /// <response code="200">Login realizado com sucesso e token JWT gerado.</response>
        /// <response code="400">Dados de requisição inválidos.</response>
        /// <response code="401">Usuário ou senha inválidos.</response>
        [HttpPost("login")]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        public async Task<IActionResult> Login([FromBody] LoginDto request)
        {
            if (request == null || string.IsNullOrWhiteSpace(request.Email) || string.IsNullOrWhiteSpace(request.Senha))
            {
                return BadRequest(new { mensagem = "E-mail e senha são obrigatórios." });
            }

            var admin = await _context.Set<Administrador>()
                .FirstOrDefaultAsync(a => a.Email == request.Email);

            if (admin == null)
            {
                return Unauthorized(new { mensagem = "Usuário ou senha inválidos." });
            }

            var passwordHasher = new PasswordHasher<Administrador>();
            var resultado = passwordHasher.VerifyHashedPassword(admin, admin.SenhaHash, request.Senha);

            if (resultado == PasswordVerificationResult.Failed)
            {
                return Unauthorized(new { mensagem = "Usuário ou senha inválidos." });
            }

            var tokenHandler = new JwtSecurityTokenHandler();
            var key = Encoding.ASCII.GetBytes("UmaChaveSuperSecretaParaOChatbotDaSprint4QueDeveTerMaisDe32Caracteres");

            var tokenDescriptor = new SecurityTokenDescriptor
            {
                Subject = new ClaimsIdentity(new[]
                {
                    new Claim(ClaimTypes.NameIdentifier, admin.Id.ToString()),
                    new Claim(ClaimTypes.Email, admin.Email),
                    new Claim(ClaimTypes.Role, "ADMIN")
                }),
                Expires = DateTime.UtcNow.AddHours(2),
                SigningCredentials = new SigningCredentials(new SymmetricSecurityKey(key), SecurityAlgorithms.HmacSha256Signature)
            };

            var token = tokenHandler.CreateToken(tokenDescriptor);

            return Ok(new
            {
                mensagem = "Login realizado com sucesso!",
                token = tokenHandler.WriteToken(token)
            });
        }

        /// <summary>
        /// Obtém os dados do perfil do administrador autenticado.
        /// </summary>
        [HttpGet("perfil")]
        [Microsoft.AspNetCore.Authorization.Authorize]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        public async Task<IActionResult> ObterPerfil()
        {
            var adminId = User.FindFirstValue(ClaimTypes.NameIdentifier);
            if (adminId == null) return Unauthorized();

            var admin = await _context.Set<Administrador>().FindAsync(Guid.Parse(adminId));
            if (admin == null) return NotFound(new { mensagem = "Administrador não encontrado." });

            return Ok(new
            {
                id = admin.Id,
                nome = admin.Nome,
                email = admin.Email,
                telefone = admin.Telefone,
                dataCriacao = admin.DataCriacao
            });
        }

        /// <summary>
        /// Atualiza os dados do perfil (nome, e-mail e telefone) do administrador autenticado.
        /// </summary>
        [HttpPut("perfil")]
        [Microsoft.AspNetCore.Authorization.Authorize]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status409Conflict)]
        public async Task<IActionResult> AtualizarPerfil([FromBody] AtualizarPerfilDto request)
        {
            if (!ModelState.IsValid)
            {
                return BadRequest(ModelState);
            }

            var adminId = User.FindFirstValue(ClaimTypes.NameIdentifier);
            if (adminId == null) return Unauthorized();

            var admin = await _context.Set<Administrador>().FindAsync(Guid.Parse(adminId));
            if (admin == null) return NotFound(new { mensagem = "Administrador não encontrado." });

            var emailEmUso = await _context.Set<Administrador>()
                .AnyAsync(a => a.Email == request.Email && a.Id != admin.Id);

            if (emailEmUso)
            {
                return Conflict(new
                {
                    mensagem = "Este e-mail já está sendo utilizado por outro administrador."
                });
            }

            admin.Nome = request.Nome;
            admin.Email = request.Email;
            admin.Telefone = request.Telefone;

            await _context.SaveChangesAsync();

            return Ok(new
            {
                mensagem = "Perfil atualizado com sucesso!",
                admin = new
                {
                    id = admin.Id,
                    nome = admin.Nome,
                    email = admin.Email,
                    telefone = admin.Telefone
                }
            });
        }
    }

    public class LoginDto
    {
        public string Email { get; set; } = string.Empty;
        public string Senha { get; set; } = string.Empty;
    }

    public class AtualizarPerfilDto
    {
        [Required(ErrorMessage = "O nome é obrigatório.")]
        [MaxLength(150, ErrorMessage = "O nome deve ter no máximo 150 caracteres.")]
        public string Nome { get; set; } = string.Empty;

        [Required(ErrorMessage = "O e-mail é obrigatório.")]
        [EmailAddress(ErrorMessage = "Formato de e-mail inválido.")]
        [MaxLength(150, ErrorMessage = "O e-mail deve ter no máximo 150 caracteres.")]
        public string Email { get; set; } = string.Empty;

        [MaxLength(20, ErrorMessage = "O telefone deve ter no máximo 20 caracteres.")]
        public string? Telefone { get; set; }
    }
}
