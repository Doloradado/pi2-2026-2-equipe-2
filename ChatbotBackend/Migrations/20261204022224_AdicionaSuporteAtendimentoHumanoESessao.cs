using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace ChatbotBackend.Migrations
{
    /// <inheritdoc />
    public partial class AdicionaSuporteAtendimentoHumanoESessao : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.AddColumn<Guid>(
                name: "administrador_id",
                table: "sessoes_atendimento",
                type: "uuid",
                nullable: true);

            migrationBuilder.AddColumn<string>(
                name: "status_atendimento",
                table: "sessoes_atendimento",
                type: "character varying(30)",
                maxLength: 30,
                nullable: false,
                defaultValue: "BOT");

            migrationBuilder.CreateIndex(
                name: "IX_sessoes_atendimento_administrador_id",
                table: "sessoes_atendimento",
                column: "administrador_id");

            migrationBuilder.AddForeignKey(
                name: "FK_sessoes_atendimento_Administradores_administrador_id",
                table: "sessoes_atendimento",
                column: "administrador_id",
                principalTable: "Administradores",
                principalColumn: "Id",
                onDelete: ReferentialAction.SetNull);
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropForeignKey(
                name: "FK_sessoes_atendimento_Administradores_administrador_id",
                table: "sessoes_atendimento");

            migrationBuilder.DropIndex(
                name: "IX_sessoes_atendimento_administrador_id",
                table: "sessoes_atendimento");

            migrationBuilder.DropColumn(
                name: "administrador_id",
                table: "sessoes_atendimento");

            migrationBuilder.DropColumn(
                name: "status_atendimento",
                table: "sessoes_atendimento");
        }
    }
}
