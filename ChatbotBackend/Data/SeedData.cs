using ChatbotBackend.Models;
using Microsoft.EntityFrameworkCore;
using System;
using System.Collections.Generic;
using System.Linq;

namespace ChatbotBackend.Data
{
    public static class SeedData
    {
        public static void Initialize(AppDbContext context)
        {
            if (context.Clientes.Any())
            {
                return;   
            }

            // Dados sintéticos realistas e em volume suficiente para paginação e filtros
            var nomes = new List<string>
            {
                "Ana Souza", "Bruno Lima", "Carla Dias", "Daniel Rocha",
                "Elaine Martins", "Felipe Santos", "Gabriela Costa", "Hugo Alves",
                "Isabela Ribeiro", "João Pedro", "Karla Mendes", "Lucas Ferreira",
                "Mariana Oliveira", "Nicolas Souza", "Patrícia Lima"
            };

            var clientes = new List<Cliente>();
            for (int i = 0; i < nomes.Count; i++)
            {
                clientes.Add(new Cliente 
                { 
                    Nome = nomes[i], 
                    TelefoneWhatsapp = $"5585988{i:D4}" 
                });
            }
            context.Clientes.AddRange(clientes);
            context.SaveChanges();

            // Criando sessões com status variados para testar filtros
            var sessoes = new List<SessaoAtendimento>();
            string[] statusList = { "EM_ANDAMENTO", "FINALIZADA", "PENDENTE" };
            
            for (int i = 0; i < clientes.Count; i++)
            {
                sessoes.Add(new SessaoAtendimento 
                { 
                    ClienteId = clientes[i].Id, 
                    Status = statusList[i % statusList.Length] 
                });
            }
            context.SessoesAtendimento.AddRange(sessoes);
            context.SaveChanges();

            // Criando mensagens de histórico variadas para demonstração
            var mensagens = new List<HistoricoMensagem>();
            for (int i = 0; i < sessoes.Count; i++)
            {
                mensagens.Add(new HistoricoMensagem 
                { 
                    SessaoId = sessoes[i].Id,
                    IdMensagemWhatsapp = $"wamid.HBgL_{Guid.NewGuid().ToString().Substring(0, 8)}",
                    Remetente = "USUARIO",
                    Conteudo = $"Olá, preciso de informações sobre os planos para o cliente {clientes[i].Nome}.",
                    TipoMidia = "TEXTO"
                });

                mensagens.Add(new HistoricoMensagem 
                { 
                    SessaoId = sessoes[i].Id,
                    IdMensagemWhatsapp = $"wamid.HBgL_{Guid.NewGuid().ToString().Substring(0, 8)}",
                    Remetente = "ASSISTENTE",
                    Conteudo = "Olá! Como posso ajudar você hoje com os nossos programas de treino?",
                    TipoMidia = "TEXTO"
                });
            }
            context.HistoricoMensagens.AddRange(mensagens);
            context.SaveChanges();
        }
    }
}