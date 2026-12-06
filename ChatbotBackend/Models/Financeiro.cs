using System;
using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace ChatbotBackend.Models
{
    [Table("financeiro")]
    public class Financeiro
    {
        [Key]
        public int Id { get; set; }

        [Required]
        public Guid ClienteId { get; set; }
        public Cliente? Cliente { get; set; }

        [Required]
        [Column(TypeName = "decimal(18,2)")]
        public decimal Valor { get; set; }

        [Required]
        [MaxLength(30)]
        public string Status { get; set; } = "PENDENTE"; // PENDENTE, PAGO, CANCELADO

        public DateTime DataVencimento { get; set; }
        
        public DateTime? DataPagamento { get; set; }

        public DateTime DataCriacao { get; set; } = DateTime.UtcNow;
    }
}