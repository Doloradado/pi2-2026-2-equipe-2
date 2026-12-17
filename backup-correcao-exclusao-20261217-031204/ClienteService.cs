
using ChatbotBackend.Data;
using ChatbotBackend.Models;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace ChatbotBackend.Services
{
    public class ClienteService : IClienteService
    {
        private readonly AppDbContext _context;

        public ClienteService(AppDbContext context)
        {
            _context = context;
        }

        public async Task<IEnumerable<Cliente>> ObterTodosAsync()
        {
            return await _context.Clientes
                .Where(c => !c.Excluido)
                .Include(c => c.Sessoes)
                .AsNoTracking()
                .ToListAsync();
        }

        public async Task<Cliente?> ObterPorIdAsync(Guid id)
        {
            return await _context.Clientes
                .Where(c => !c.Excluido)
                .Include(c => c.Sessoes)
                .AsNoTracking()
                .FirstOrDefaultAsync(c => c.Id == id);
        }

        public async Task<Cliente?> ObterPorTelefoneAsync(string telefone)
        {
            return await _context.Clientes
                .AsNoTracking()
                .FirstOrDefaultAsync(c =>
                    c.TelefoneWhatsapp == telefone && !c.Excluido);
        }

        public async Task<Cliente> CriarAsync(Cliente cliente)
        {
            try
            {
                // A exclusão lógica é controlada pelo servidor.
                cliente.Excluido = false;

                _context.Clientes.Add(cliente);
                await _context.SaveChangesAsync();

                return cliente;
            }
            catch (DbUpdateException ex) when (ex.InnerException is PostgresException pgEx)
            {
                if (pgEx.SqlState == "23505")
                {
                    throw new InvalidOperationException(
                        "Já existe um cliente ativo cadastrado com este telefone.");
                }

                if (pgEx.SqlState == "23503")
                {
                    throw new InvalidOperationException(
                        "Referência a um registro inexistente (Chave Estrangeira inválida).");
                }

                throw;
            }
        }
    }
}
