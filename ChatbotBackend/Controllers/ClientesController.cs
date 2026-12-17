
using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using ChatbotBackend.DTOs;
using ChatbotBackend.Models;
using ChatbotBackend.Repositories;

namespace ChatbotBackend.Controllers
{
    [ApiController]
    [Route("api/[controller]")]
    [Authorize(Roles = "ADMIN")]
    [Produces("application/json")]
    public class ClientesController : ControllerBase
    {
        private readonly IClienteRepository _clienteRepository;

        public ClientesController(IClienteRepository clienteRepository)
        {
            _clienteRepository = clienteRepository;
        }

        /// <summary>
        /// Lista todos os clientes ativos cadastrados no formato DTO.
        /// </summary>
        [HttpGet]
        [ProducesResponseType(typeof(IEnumerable<ClienteResponseDTO>), StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status403Forbidden)]
        public async Task<IActionResult> GetClientes()
        {
            var clientes = await _context.Clientes
                .Where(c => !c.Excluido)
                .Select(c => new ClienteResponseDTO
                {
                    Id = c.Id,
                    TelefoneWhatsapp = c.TelefoneWhatsapp,
                    Nome = c.Nome,
                    DataCadastro = c.DataCadastro
                })
                .ToListAsync();

            var clientesDto = clientes.Select(c => new ClienteResponseDTO
            {
                Id = c.Id,
                TelefoneWhatsapp = c.TelefoneWhatsapp,
                Nome = c.Nome,
                DataCadastro = c.DataCadastro
            }).ToList();

            return Ok(clientesDto);
        }

        /// <summary>
        /// Busca um cliente ativo pelo número de telefone do WhatsApp.
        /// </summary>
        [HttpGet("telefone/{telefone}")]
        [ProducesResponseType(typeof(ClienteResponseDTO), StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status403Forbidden)]
        public async Task<IActionResult> GetClienteByTelefone(string telefone)
        {
            var cliente = await _context.Clientes
                .FirstOrDefaultAsync(c =>
                    c.TelefoneWhatsapp == telefone && !c.Excluido);

            if (cliente == null)
                return NotFound(new { Erro = "Cliente não encontrado com este telefone." });

            var clienteDto = new ClienteResponseDTO
            {
                Id = cliente.Id,
                TelefoneWhatsapp = cliente.TelefoneWhatsapp,
                Nome = cliente.Nome,
                DataCadastro = cliente.DataCadastro
            };

            return Ok(clienteDto);
        }

        /// <summary>
        /// Cadastra um novo cliente validando duplicidade de telefone WhatsApp.
        /// </summary>
        [HttpPost]
        [ProducesResponseType(typeof(ClienteResponseDTO), StatusCodes.Status201Created)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status403Forbidden)]
        [ProducesResponseType(StatusCodes.Status409Conflict)]
        public async Task<IActionResult> CreateCliente([FromBody] ClienteCreateDTO dto)
        {
            if (!ModelState.IsValid)
                return BadRequest(ModelState);

            var clienteExiste = await _context.Clientes.AnyAsync(c =>
                c.TelefoneWhatsapp == dto.TelefoneWhatsapp && !c.Excluido);

            if (clienteExiste)
                return Conflict(new { Erro = "Este telefone já está cadastrado." });

            var novoCliente = new Cliente
            {
                TelefoneWhatsapp = dto.TelefoneWhatsapp,
                Nome = dto.Nome
            };

            await _clienteRepository.AddAsync(novoCliente);
            await _clienteRepository.SaveChangesAsync();

            return CreatedAtAction(nameof(GetClientes), new { id = novoCliente.Id },
                new ClienteResponseDTO
                {
                    Id = novoCliente.Id,
                    TelefoneWhatsapp = novoCliente.TelefoneWhatsapp,
                    Nome = novoCliente.Nome,
                    DataCadastro = novoCliente.DataCadastro
                });
        }

        /// <summary>
        /// Realiza a exclusão lógica de um cliente.
        /// </summary>
        [HttpDelete("{id}")]
        [ProducesResponseType(StatusCodes.Status204NoContent)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status403Forbidden)]
        public async Task<IActionResult> DeleteCliente(Guid id)
        {
            var cliente = await _clienteRepository.GetByIdAsync(id);

            if (cliente == null)
                return NotFound(new { Erro = "Cliente não encontrado." });

            cliente.Excluido = true;

            await _clienteRepository.SaveChangesAsync();

            return NoContent();
        }

        /// <summary>
        /// Realiza a exclusão lógica de um cliente.
        /// </summary>
        [HttpDelete("{id}")]
        [ProducesResponseType(StatusCodes.Status204NoContent)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        public async Task<IActionResult> DeleteCliente(Guid id)
        {
            var cliente = await _context.Clientes
                .FirstOrDefaultAsync(c => c.Id == id && !c.Excluido);

            if (cliente == null)
                return NotFound(new { Erro = "Cliente não encontrado." });

            cliente.Excluido = true;

            await _context.SaveChangesAsync();

            return NoContent();
        }
    }
}
