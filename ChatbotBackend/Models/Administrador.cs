using System;
using System.ComponentModel.DataAnnotations;

namespace ChatbotBackend.Models
{
    public class Administrador
    {
        [Key]
        public Guid Id { get; set; } = Guid.NewGuid();

        [Required]
        [MaxLength(150)]
        public string Nome { get; set; } = string.Empty;

        [Required]
        [MaxLength(150)]
        public string Email { get; set; } = string.Empty;

        [Required]
        public string SenhaHash { get; set; } = string.Empty;

        [Required]
        [MaxLength(20)]
        public string TipoUsuario { get; set; } = "ADMIN";

        [MaxLength(20)]
        public string? Telefone { get; set; }

        [MaxLength(255)]
        public string? TokenRecuperacao { get; set; }

        public DateTime? TokenExpiracao { get; set; }

        public int TentativasRecuperacao { get; set; } = 0;

        public DateTime DataCriacao { get; set; } = DateTime.UtcNow;
    }
}