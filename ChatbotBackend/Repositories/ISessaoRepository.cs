using ChatbotBackend.Models;

namespace ChatbotBackend.Repositories
{
    public interface ISessaoRepository
    {
        Task<IEnumerable<SessaoAtendimento>> GetAllAsync();
        Task<SessaoAtendimento?> GetByIdAsync(Guid id);
        Task<SessaoAtendimento?> GetByClienteIdAsync(Guid clienteId);
        Task AddAsync(SessaoAtendimento sessao);
        Task UpdateAsync(SessaoAtendimento sessao);
        Task SaveChangesAsync();
    }
}