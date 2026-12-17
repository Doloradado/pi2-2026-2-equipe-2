
using Microsoft.EntityFrameworkCore;
using ChatbotBackend.Models;

namespace ChatbotBackend.Data
{
    public class AppDbContext : DbContext
    {
        public AppDbContext(DbContextOptions<AppDbContext> options) : base(options)
        {
        }

        public DbSet<Cliente> Clientes { get; set; }
        public DbSet<SessaoAtendimento> SessoesAtendimento { get; set; }
        public DbSet<HistoricoMensagem> HistoricoMensagens { get; set; }
        public DbSet<Administrador> Administradores { get; set; }
        public DbSet<Plano> Planos { get; set; }
        public DbSet<Financeiro> Financeiros { get; set; }
        public DbSet<Agendamento> Agendamentos { get; set; }

        protected override void OnModelCreating(ModelBuilder modelBuilder)
        {
            base.OnModelCreating(modelBuilder);

            modelBuilder.Entity<Cliente>(entity =>
            {
                entity.HasKey(e => e.Id);
                entity.HasIndex(e => e.TelefoneWhatsapp)
                    .IsUnique()
                    .HasFilter("\"excluido\" = false");
                entity.Property(e => e.TelefoneWhatsapp).IsRequired().HasMaxLength(20);
                entity.Property(e => e.Nome).HasMaxLength(100);
                entity.Property(e => e.DataCadastro).HasDefaultValueSql("CURRENT_TIMESTAMP");
                entity.Property(e => e.Excluido).HasDefaultValue(false).IsRequired();
            });

            modelBuilder.Entity<SessaoAtendimento>(entity =>
            {
                entity.HasKey(e => e.Id);
                entity.Property(e => e.Status).IsRequired().HasMaxLength(30);
                entity.Property(e => e.DataInicio).HasDefaultValueSql("CURRENT_TIMESTAMP");
                entity.Property(e => e.StatusAtendimento).HasMaxLength(30).HasDefaultValue("BOT");
                entity.Property(e => e.ResumoTags).HasColumnType("text");

                entity.HasOne(s => s.Cliente)
                      .WithMany(c => c.Sessoes)
                      .HasForeignKey(s => s.ClienteId)
                      .OnDelete(DeleteBehavior.Cascade);

                entity.HasOne(s => s.Administrador)
                      .WithMany()
                      .HasForeignKey(s => s.AdministradorId)
                      .OnDelete(DeleteBehavior.SetNull);
            });

            modelBuilder.Entity<HistoricoMensagem>(entity =>
            {
                entity.HasKey(e => e.Id);
                entity.HasIndex(e => e.IdMensagemWhatsapp).IsUnique();
                entity.Property(e => e.Remetente).IsRequired().HasMaxLength(30);
                entity.Property(e => e.TipoMidia).HasMaxLength(20).HasDefaultValue("TEXTO");
                entity.Property(e => e.DataEnvio).HasDefaultValueSql("CURRENT_TIMESTAMP");

                entity.HasOne(h => h.Sessao)
                      .WithMany(s => s.Mensagens)
                      .HasForeignKey(h => h.SessaoId)
                      .OnDelete(DeleteBehavior.Cascade);
            });

            modelBuilder.Entity<Administrador>(entity =>
            {
                entity.HasKey(e => e.Id);
                entity.HasIndex(e => e.Email).IsUnique();
                entity.Property(e => e.Nome).IsRequired().HasMaxLength(150);
                entity.Property(e => e.Email).IsRequired().HasMaxLength(150);
                entity.Property(e => e.SenhaHash).IsRequired();
                entity.Property(e => e.TipoUsuario)
                      .IsRequired()
                      .HasMaxLength(20)
                      .HasDefaultValue("ADMIN");
                entity.Property(e => e.Telefone).HasMaxLength(20).IsRequired(false);
                entity.Property(e => e.DataCriacao).HasDefaultValueSql("CURRENT_TIMESTAMP");
            });

            modelBuilder.Entity<Plano>(entity =>
            {
                entity.HasKey(e => e.Id);
                entity.Property(e => e.Nome).IsRequired().HasMaxLength(100);
                entity.Property(e => e.Valor).HasColumnType("decimal(18,2)");
                entity.Property(e => e.DataCriacao).HasDefaultValueSql("CURRENT_TIMESTAMP");
            });

            modelBuilder.Entity<Financeiro>(entity =>
            {
                entity.HasKey(e => e.Id);
                entity.Property(e => e.Valor).HasColumnType("decimal(18,2)");
                entity.Property(e => e.Status).IsRequired().HasMaxLength(30);
                entity.Property(e => e.DataCriacao).HasDefaultValueSql("CURRENT_TIMESTAMP");

                entity.HasOne(f => f.Cliente)
                      .WithMany(c => c.Financeiros)
                      .HasForeignKey(f => f.ClienteId)
                      .OnDelete(DeleteBehavior.Cascade);
            });

            modelBuilder.Entity<Agendamento>(entity =>
            {
                entity.HasKey(e => e.Id);
                entity.Property(e => e.Status).IsRequired().HasMaxLength(30);
                entity.Property(e => e.DataCriacao).HasDefaultValueSql("CURRENT_TIMESTAMP");

                entity.HasOne(a => a.Cliente)
                      .WithMany(c => c.Agendamentos)
                      .HasForeignKey(a => a.ClienteId)
                      .OnDelete(DeleteBehavior.Cascade);
            });
        }
    }
}
