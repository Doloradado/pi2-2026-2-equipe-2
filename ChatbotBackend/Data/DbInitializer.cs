
using Microsoft.AspNetCore.Identity;
using ChatbotBackend.Models;
using System.Linq;

namespace ChatbotBackend.Data
{
    public static class DbInitializer
    {
        public static void Initialize(AppDbContext context)
        {
            const string emailAdmin = "admin@personal.com";

            // Não cria duplicatas se o administrador já existir.
            var adminExistente = context.Administradores
                .FirstOrDefault(a => a.Email == emailAdmin);

            if (adminExistente != null)
            {
                return;
            }

            // Recupera o telefone inicial, caso esteja configurado.
            var telefoneConfigurado =
                Environment.GetEnvironmentVariable("ADMIN_TELEFONE");

            string? telefoneInicial = null;

            if (!string.IsNullOrWhiteSpace(telefoneConfigurado))
            {
                var telefoneLimpo = new string(
                    telefoneConfigurado.Where(char.IsDigit).ToArray()
                );

                if (telefoneLimpo.Length >= 10 && telefoneLimpo.Length <= 15)
                {
                    telefoneInicial = telefoneLimpo;
                }
                else
                {
                    Console.WriteLine(
                        "Aviso: ADMIN_TELEFONE possui formato inválido."
                    );
                }
            }

            var passwordHasher = new PasswordHasher<Administrador>();

            var adminMaster = new Administrador
            {
                Nome = "Administrador Master",
                Email = emailAdmin,
                Telefone = telefoneInicial
            };

            adminMaster.SenhaHash = passwordHasher.HashPassword(
                adminMaster,
                "Admin123@Seguro"
            );

            context.Administradores.Add(adminMaster);
            //Salva as alterações no PostgreSQL
            context.SaveChanges();

            Console.WriteLine("Administrador Master criado.");
        }
    }
}
