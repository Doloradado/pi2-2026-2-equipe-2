using ChatbotBackend.Data;
using ChatbotBackend.Models;
using Microsoft.EntityFrameworkCore;

namespace ChatbotBackend.Repositories
{
    public class SessaoRepository : ISessaoRepository
    {
        private readonly AppDbContext _context;

        public SessaoRepository(AppDbContext context)
        {
            _context = context;
        }

        public async Task<IEnumerable<SessaoAtendimento>> GetAllAsync()
        {
            return await _context.SessoesAtendimento
                .Include(s => s.Cliente)
                .Include(s => s.Administrador)
                .ToListAsync();
        }

        public async Task<SessaoAtendimento?> GetByIdAsync(Guid id)
        {
            return await _context.SessoesAtendimento
                .Include(s => s.Cliente)
                .Include(s => s.Administrador)
                .FirstOrDefaultAsync(s => s.Id == id);
        }

        public async Task<SessaoAtendimento?> GetByClienteIdAsync(Guid clienteId)
        {
            return await _context.SessoesAtendimento
                .Include(s => s.Cliente)
                .Include(s => s.Administrador)
                .FirstOrDefaultAsync(s => s.ClienteId == clienteId);
        }

        public async Task AddAsync(SessaoAtendimento sessao)
        {
            await _context.SessoesAtendimento.AddAsync(sessao);
        }

        public async Task UpdateAsync(SessaoAtendimento sessao)
        {
            _context.SessoesAtendimento.Update(sessao);
            await _context.SaveChangesAsync();
        }

        public async Task SaveChangesAsync()
        {
            await _context.SaveChangesAsync();
        }
    }
}