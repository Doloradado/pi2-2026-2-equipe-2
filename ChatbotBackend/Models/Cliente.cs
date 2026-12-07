using System;
using System.Collections.Generic;
using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;
using Microsoft.EntityFrameworkCore;

namespace ChatbotBackend.Models
{
    [Table("clientes")]
    [Index(nameof(TelefoneWhatsapp), IsUnique = true)]
    public class Cliente
    {
        [Key]
        [Column("id")]
        public Guid Id { get; set; }

        [Required]
        [Column("telefone_whatsapp")]
        public string TelefoneWhatsapp { get; set; } = string.Empty;

        [Column("nome")]
        public string? Nome { get; set; }

        [Column("data_cadastro")]
        public DateTime DataCadastro { get; set; } = DateTime.UtcNow;

        [Column("excluido")]
        public bool Excluido { get; set; } = false;

        // Chave estrangeira opcional para Plano
        [Column("plano_id")]
        public int? PlanoId { get; set; }
        public virtual Plano? Plano { get; set; }

        // Relacionamentos com as novas tabelas
        public virtual ICollection<SessaoAtendimento> Sessoes { get; set; } = new List<SessaoAtendimento>();
        public virtual ICollection<Financeiro> Financeiros { get; set; } = new List<Financeiro>();
        public virtual ICollection<Agendamento> Agendamentos { get; set; } = new List<Agendamento>();
    }
}