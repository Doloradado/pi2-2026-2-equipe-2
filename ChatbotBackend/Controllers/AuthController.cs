
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Authorization;
using Microsoft.EntityFrameworkCore;
using Microsoft.IdentityModel.Tokens;
using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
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
        private readonly IConfiguration _configuration;

        public AuthController(
            AppDbContext context,
            IConfiguration configuration)
        {
            _context = context;
            _configuration = configuration;
        }
        /// <summary>
        /// Autentica um administrador e gera um Token JWT.
        /// </summary>
        [HttpPost("login")]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        public async Task<IActionResult> Login([FromBody] LoginDto request)
        {
            if (request == null ||
                string.IsNullOrWhiteSpace(request.Email) ||
                string.IsNullOrWhiteSpace(request.Senha))
            {
                return BadRequest(new
                {
                    mensagem = "E-mail e senha são obrigatórios."
                });
            }

            var usuario = await _context.Administradores
                .FirstOrDefaultAsync(a => a.Email == request.Email.Trim());

            if (usuario == null)
            {
                return Unauthorized(new
                {
                    mensagem = "Usuário ou senha inválidos."
                });
            }

            var passwordHasher = new PasswordHasher<Administrador>();

            var resultado = passwordHasher.VerifyHashedPassword(
                usuario,
                usuario.SenhaHash,
                request.Senha
            );

            if (resultado == PasswordVerificationResult.Failed)
            {
                return Unauthorized(new
                {
                    mensagem = "Usuário ou senha inválidos."
                });
            }

            var tipoUsuario = usuario.TipoUsuario?.Trim().ToUpperInvariant();

            if (tipoUsuario != "ADMIN" && tipoUsuario != "ATENDENTE")
            {
                return Unauthorized(new
                {
                    mensagem = "Tipo de usuário inválido ou não autorizado."
                });
            }

            var tokenHandler = new JwtSecurityTokenHandler();

            var key = Encoding.ASCII.GetBytes(
                "UmaChaveSuperSecretaParaOChatbotDaSprint4QueDeveTerMaisDe32Caracteres"
            );

            var tokenDescriptor = new SecurityTokenDescriptor
            {
                Subject = new ClaimsIdentity(new[]
                {
                    new Claim(ClaimTypes.NameIdentifier, usuario.Id.ToString()),
                    new Claim(ClaimTypes.Email, usuario.Email),
                    new Claim(ClaimTypes.Role, tipoUsuario)
                }),
                Expires = DateTime.UtcNow.AddHours(2),
                SigningCredentials = new SigningCredentials(
                    new SymmetricSecurityKey(key),
                    SecurityAlgorithms.HmacSha256Signature
                )
            };

            var token = tokenHandler.CreateToken(tokenDescriptor);

            return Ok(new
            {
                mensagem = "Login realizado com sucesso!",
                token = tokenHandler.WriteToken(token),
                tipoUsuario
            });
        }
        
        /// <summary>
        /// Solicita um código de recuperação enviado pelo WhatsApp.
        /// </summary>
        [HttpPost("solicitar-recuperacao")]
        [AllowAnonymous]
        public async Task<IActionResult> SolicitarRecuperacao(
            [FromBody] SolicitarRecuperacaoDto request)
        {
            if (request == null || string.IsNullOrWhiteSpace(request.Telefone))
            {
                return BadRequest(new
                {
                    mensagem = "Informe o telefone cadastrado."
                });
            }

            var telefone = NormalizarTelefone(request.Telefone);

            if (telefone.Length < 10 || telefone.Length > 15)
            {
                return BadRequest(new
                {
                    mensagem = "Informe um telefone válido."
                });
            }

            var usuarios = await _context.Administradores
                .Where(a => a.Telefone != null)
                .ToListAsync();

            var usuario = usuarios.FirstOrDefault(a =>
                NormalizarTelefone(a.Telefone!) == telefone);

            // A resposta não revela se o telefone está cadastrado.
            if (usuario == null)
            {
                return Ok(new
                {
                    mensagem = "Se o telefone estiver cadastrado, você receberá um código pelo WhatsApp."
                });
            }

            var codigo = RandomNumberGenerator
                .GetInt32(0, 1000000)
                .ToString("D6");

            usuario.TokenRecuperacao = GerarHashCodigo(codigo);
            usuario.TokenExpiracao = DateTime.UtcNow.AddMinutes(5);
            usuario.TentativasRecuperacao = 0;

            await _context.SaveChangesAsync();

            var chaveApi = _configuration["BACKEND_API_KEY"]
                ?? Environment.GetEnvironmentVariable("BACKEND_API_KEY");

            if (string.IsNullOrWhiteSpace(chaveApi))
            {
                LimparDadosRecuperacao(usuario);
                await _context.SaveChangesAsync();

                return StatusCode(StatusCodes.Status503ServiceUnavailable, new
                {
                    mensagem = "O serviço de recuperação está temporariamente indisponível."
                });
            }

            var urlWhatsApp = _configuration["WHATSAPP_SERVICE_URL"]
                ?? Environment.GetEnvironmentVariable("WHATSAPP_SERVICE_URL")
                ?? "http://whatsapp:3001";

            try
            {
                using var http = new HttpClient
                {
                    Timeout = TimeSpan.FromSeconds(15)
                };

                http.DefaultRequestHeaders.Add(
                    "X-ChatbotIA-Key",
                    chaveApi
                );

                var dados = new
                {
                    telefone,
                    codigo
                };

                var resposta = await http.PostAsJsonAsync(
                    $"{urlWhatsApp.TrimEnd('/')}/enviar-codigo",
                    dados
                );

                if (!resposta.IsSuccessStatusCode)
                {
                    LimparDadosRecuperacao(usuario);
                    await _context.SaveChangesAsync();

                    return StatusCode(StatusCodes.Status503ServiceUnavailable, new
                    {
                        mensagem = "Não foi possível enviar o código pelo WhatsApp."
                    });
                }

                return Ok(new
                {
                    mensagem = "Se o telefone estiver cadastrado, você receberá um código pelo WhatsApp."
                });
            }
            catch (Exception)
            {
                LimparDadosRecuperacao(usuario);
                await _context.SaveChangesAsync();

                return StatusCode(StatusCodes.Status503ServiceUnavailable, new
                {
                    mensagem = "Não foi possível conectar ao serviço WhatsApp."
                });
            }
        }

        /// <summary>
        /// Valida o código de recuperação enviado pelo WhatsApp.
        /// </summary>
        [HttpPost("validar-codigo")]
        [AllowAnonymous]
        public async Task<IActionResult> ValidarCodigo(
            [FromBody] ValidarCodigoDto request)
        {
            if (request == null ||
                string.IsNullOrWhiteSpace(request.Telefone) ||
                string.IsNullOrWhiteSpace(request.Codigo))
            {
                return BadRequest(new
                {
                    mensagem = "Telefone e código são obrigatórios."
                });
            }

            var usuario = await BuscarUsuarioPorTelefone(request.Telefone);

            if (usuario == null)
            {
                return BadRequest(new
                {
                    mensagem = "Código inválido ou expirado."
                });
            }

            if (!CodigoValido(usuario, request.Codigo))
            {
                usuario.TentativasRecuperacao++;

                if (usuario.TentativasRecuperacao >= 5)
                {
                    LimparDadosRecuperacao(usuario);
                }

                await _context.SaveChangesAsync();

                return BadRequest(new
                {
                    mensagem = "Código inválido ou expirado."
                });
            }

            return Ok(new
            {
                mensagem = "Código validado com sucesso."
            });
        }
        /// <summary>
        /// Redefine a senha após validar o código de recuperação.
        /// </summary>
        [HttpPost("redefinir-senha")]
        [AllowAnonymous]
        public async Task<IActionResult> RedefinirSenha(
            [FromBody] RedefinirSenhaDto request)
        {
            if (!ModelState.IsValid)
            {
                return BadRequest(ModelState);
            }

            var usuario = await BuscarUsuarioPorTelefone(request.Telefone);

            if (usuario == null)
            {
                return BadRequest(new
                {
                    mensagem = "Código inválido ou expirado."
                });
            }

            if (!CodigoValido(usuario, request.Codigo))
            {
                usuario.TentativasRecuperacao++;

                if (usuario.TentativasRecuperacao >= 5)
                {
                    LimparDadosRecuperacao(usuario);
                }

                await _context.SaveChangesAsync();

                return BadRequest(new
                {
                    mensagem = "Código inválido ou expirado."
                });
            }

            var passwordHasher = new PasswordHasher<Administrador>();

            usuario.SenhaHash = passwordHasher.HashPassword(
                usuario,
                request.NovaSenha
            );

            LimparDadosRecuperacao(usuario);

            await _context.SaveChangesAsync();

            return Ok(new
            {
                mensagem = "Senha redefinida com sucesso."
            });
        }

        [HttpGet("perfil")]
        [Authorize(Roles = "ADMIN,ATENDENTE")]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        public async Task<IActionResult> ObterPerfil()
        {
            var usuarioId = User.FindFirstValue(ClaimTypes.NameIdentifier);

            if (!Guid.TryParse(usuarioId, out var id))
                return Unauthorized();

            var usuario = await _context.Administradores.FindAsync(id);

            if (usuario == null)
            {
                return NotFound(new
                {
                    mensagem = "Usuário não encontrado."
                });
            }

            return Ok(new
            {
                id = usuario.Id,
                nome = usuario.Nome,
                email = usuario.Email,
                telefone = usuario.Telefone,
                tipoUsuario = usuario.TipoUsuario,
                dataCriacao = usuario.DataCriacao
            });
        }

        [HttpPut("perfil")]
        [Authorize(Roles = "ADMIN,ATENDENTE")]
        [ProducesResponseType(StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        [ProducesResponseType(StatusCodes.Status409Conflict)]
        public async Task<IActionResult> AtualizarPerfil(
            [FromBody] AtualizarPerfilDto request)
        {
            if (!ModelState.IsValid)
            {
                return BadRequest(ModelState);
            }

            var usuarioId = User.FindFirstValue(ClaimTypes.NameIdentifier);

            if (!Guid.TryParse(usuarioId, out var id))
                return Unauthorized();

            var usuario = await _context.Administradores.FindAsync(id);

            if (usuario == null)
            {
                return NotFound(new
                {
                    mensagem = "Usuário não encontrado."
                });
            }

            var emailEmUso = await _context.Administradores
                .AnyAsync(a =>
                    a.Email == request.Email.Trim() &&
                    a.Id != usuario.Id);

            if (emailEmUso)
            {
                return Conflict(new
                {
                    mensagem = "Este e-mail já está sendo utilizado por outro usuário."
                });
            }

            usuario.Nome = request.Nome.Trim();
            usuario.Email = request.Email.Trim();
            usuario.Telefone = request.Telefone;

            await _context.SaveChangesAsync();

            return Ok(new
            {
                mensagem = "Perfil atualizado com sucesso!",
                usuario = new
                {
                    id = usuario.Id,
                    nome = usuario.Nome,
                    email = usuario.Email,
                    telefone = usuario.Telefone,
                    tipoUsuario = usuario.TipoUsuario
                }
            });
        }

        private async Task<Administrador?> BuscarUsuarioPorTelefone(
            string telefoneInformado)
        {
            var telefone = NormalizarTelefone(telefoneInformado);

            if (telefone.Length < 10 || telefone.Length > 15)
                return null;

            var usuarios = await _context.Administradores
                .Where(a => a.Telefone != null)
                .ToListAsync();

            return usuarios.FirstOrDefault(a =>
                NormalizarTelefone(a.Telefone!) == telefone);
        }

        private static bool CodigoValido(
            Administrador usuario,
            string codigo)
        {
            if (string.IsNullOrWhiteSpace(usuario.TokenRecuperacao) ||
                usuario.TokenExpiracao == null ||
                usuario.TokenExpiracao <= DateTime.UtcNow ||
                usuario.TentativasRecuperacao >= 5 ||
                !System.Text.RegularExpressions.Regex.IsMatch(codigo, @"^\d{6}$"))
            {
                return false;
            }

            var hashInformado = Convert.FromHexString(
                GerarHashCodigo(codigo)
            );

            var hashArmazenado = Convert.FromHexString(
                usuario.TokenRecuperacao
            );

            return CryptographicOperations.FixedTimeEquals(
                hashInformado,
                hashArmazenado
            );
        }

        private static string GerarHashCodigo(string codigo)
        {
            var hash = SHA256.HashData(Encoding.UTF8.GetBytes(codigo));
            return Convert.ToHexString(hash);
        }

        private static string NormalizarTelefone(string telefone)
        {
            return new string(telefone.Where(char.IsDigit).ToArray());
        }

        private static void LimparDadosRecuperacao(Administrador usuario)
        {
            usuario.TokenRecuperacao = null;
            usuario.TokenExpiracao = null;
            usuario.TentativasRecuperacao = 0;
        }
    }

    public class LoginDto
    {
        public string Email { get; set; } = string.Empty;
        public string Senha { get; set; } = string.Empty;
    }

    public class SolicitarRecuperacaoDto
    {
        [Required]
        public string Telefone { get; set; } = string.Empty;
    }

    public class ValidarCodigoDto
    {
        [Required]
        public string Telefone { get; set; } = string.Empty;

        [Required]
        public string Codigo { get; set; } = string.Empty;
    }

    public class RedefinirSenhaDto
    {
        [Required]
        public string Telefone { get; set; } = string.Empty;

        [Required]
        [RegularExpression(@"^\d{6}$", ErrorMessage = "O código deve conter seis dígitos.")]
        public string Codigo { get; set; } = string.Empty;

        [Required]
        [MinLength(8, ErrorMessage = "A nova senha deve ter pelo menos 8 caracteres.")]
        public string NovaSenha { get; set; } = string.Empty;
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

        [Required(ErrorMessage = "O telefone é obrigatório.")]
[MaxLength(20, ErrorMessage = "O telefone deve ter no máximo 20 caracteres.")]
public string Telefone { get; set; } = string.Empty;
    }
}
