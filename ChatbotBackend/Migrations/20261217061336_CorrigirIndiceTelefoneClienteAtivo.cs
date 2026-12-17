using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace ChatbotBackend.Migrations
{
    /// <inheritdoc />
    public partial class CorrigirIndiceTelefoneClienteAtivo : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropIndex(
                name: "IX_clientes_telefone_whatsapp",
                table: "clientes");

            migrationBuilder.CreateIndex(
                name: "IX_clientes_telefone_whatsapp",
                table: "clientes",
                column: "telefone_whatsapp",
                unique: true,
                filter: "\"excluido\" = false");
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropIndex(
                name: "IX_clientes_telefone_whatsapp",
                table: "clientes");

            migrationBuilder.CreateIndex(
                name: "IX_clientes_telefone_whatsapp",
                table: "clientes",
                column: "telefone_whatsapp",
                unique: true);
        }
    }
}
