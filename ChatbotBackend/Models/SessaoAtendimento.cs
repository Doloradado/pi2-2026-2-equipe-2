using System;
using System.Collections.Generic;
using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace ChatbotBackend.Models
{
    [Table("sessoes_atendimento")]
    public class SessaoAtendimento
    {
        [Key]
        [Column("id")]
        public Guid Id { get; set; }

        [Required]
        [Column("id_cliente")]
        public Guid ClienteId { get; set; }

        [Column("status")]
        public string? Status { get; set; }

        [Column("data_inicio")]
        public DateTime DataInicio { get; set; } = DateTime.UtcNow;

        [Column("data_fim")]
        public DateTime? DataFim { get; set; }

        [Column("resumo_tags")]
        public string? ResumoTags { get; set; }

        // Novos campos para suporte ao Atendimento Humano (RF009/RF023)
        [Column("administrador_id")]
        public Guid? AdministradorId { get; set; }

        [Column("status_atendimento")]
        [MaxLength(30)]
        public string StatusAtendimento { get; set; } = "BOT"; // BOT, AGUARDANDO_HUMANO, EM_ATENDIMENTO_HUMANO

        [ForeignKey("ClienteId")]
        public virtual Cliente? Cliente { get; set; }

        [ForeignKey("AdministradorId")]
        public virtual Administrador? Administrador { get; set; }

        public virtual ICollection<HistoricoMensagem> Mensagens { get; set; } = new List<HistoricoMensagem>();
    }
}