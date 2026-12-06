using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using ChatbotBackend.Data;
using ChatbotBackend.DTOs;
using ChatbotBackend.Models;

namespace ChatbotBackend.Controllers
{
    [ApiController]
    [Route("api/[controller]")]
    [Authorize]
    [Produces("application/json")]
    public class ClientesController : ControllerBase
    {
        private readonly AppDbContext _context;

        public ClientesController(AppDbContext context)
        {
            _context = context;
        }

        /// <summary>
        /// Lista todos os clientes cadastrados no formato DTO.
        /// </summary>
        /// <response code="200">Retorna a lista de clientes.</response>
        /// <response code="401">Se não estiver autenticado.</response>
        [HttpGet]
        [ProducesResponseType(typeof(IEnumerable<ClienteResponseDTO>), StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        public async Task<IActionResult> GetClientes()
        {
            var clientes = await _context.Clientes
                .Select(c => new ClienteResponseDTO
                {
                    Id = c.Id,
                    TelefoneWhatsapp = c.TelefoneWhatsapp,
                    Nome = c.Nome,
                    DataCadastro = c.DataCadastro
                })
                .ToListAsync();

            return Ok(clientes);
        }

        /// <summary>
        /// Busca um cliente específico pelo número de telefone do WhatsApp (RF001).
        /// </summary>
        /// <param name="telefone">Número do telefone do WhatsApp.</param>
        /// <response code="200">Retorna o cliente encontrado.</response>
        /// <response code="404">Cliente não encontrado.</response>
        /// <response code="401">Se não estiver autenticado.</response>
        [HttpGet("telefone/{telefone}")]
        [ProducesResponseType(typeof(ClienteResponseDTO), StatusCodes.Status200OK)]
        [ProducesResponseType(StatusCodes.Status404NotFound)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        public async Task<IActionResult> GetClienteByTelefone(string telefone)
        {
            var cliente = await _context.Clientes
                .FirstOrDefaultAsync(c => c.TelefoneWhatsapp == telefone);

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
        /// <param name="dto">Dados para criação do cliente.</param>
        /// <response code="201">Cliente cadastrado com sucesso.</response>
        /// <response code="400">Dados inválidos na requisição.</response>
        /// <response code="401">Se não estiver autenticado.</response>
        /// <response code="409">Telefone WhatsApp já cadastrado.</response>
        [HttpPost]
        [ProducesResponseType(typeof(ClienteResponseDTO), StatusCodes.Status201Created)]
        [ProducesResponseType(StatusCodes.Status400BadRequest)]
        [ProducesResponseType(StatusCodes.Status401Unauthorized)]
        [ProducesResponseType(StatusCodes.Status409Conflict)]
        public async Task<IActionResult> CreateCliente([FromBody] ClienteCreateDTO dto)
        {
            if (!ModelState.IsValid)
                return BadRequest(ModelState);

            var clienteExiste = await _context.Clientes.AnyAsync(c => c.TelefoneWhatsapp == dto.TelefoneWhatsapp);
            if (clienteExiste)
                return Conflict(new { Erro = "Este telefone já está cadastrado." });

            var novoCliente = new Cliente
            {
                TelefoneWhatsapp = dto.TelefoneWhatsapp,
                Nome = dto.Nome
            };

            _context.Clientes.Add(novoCliente);
            await _context.SaveChangesAsync();

            return CreatedAtAction(nameof(GetClientes), new { id = novoCliente.Id }, new ClienteResponseDTO
            {
                Id = novoCliente.Id,
                TelefoneWhatsapp = novoCliente.TelefoneWhatsapp,
                Nome = novoCliente.Nome,
                DataCadastro = novoCliente.DataCadastro
            });
        }
    }
}