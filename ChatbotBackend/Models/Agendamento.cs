using System;
using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace ChatbotBackend.Models
{
    [Table("agendamentos")]
    public class Agendamento
    {
        [Key]
        public int Id { get; set; }

        [Required]
        public Guid ClienteId { get; set; }
        public Cliente? Cliente { get; set; }

        [Required]
        public DateTime DataHora { get; set; }

        [Required]
        [MaxLength(30)]
        public string Status { get; set; } = "AGENDADO"; // AGENDADO, REALIZADO, CANCELADO

        [MaxLength(500)]
        public string? Observacao { get; set; }

        public DateTime DataCriacao { get; set; } = DateTime.UtcNow;
    }
}