import discord
from discord.ext import commands
import os
import io
import asyncio

TOKEN = os.getenv("TOKEN")

# ==== COLOCA SEUS IDs AQUI ====
PANEL_CHANNEL_ID = 0
TICKET_CATEGORY_ID = 0
LOG_CHANNEL_ID = 0
STAFF_ROLE_ID = 0
MOD_ROLE_ID = 0
# ==============================

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

class CloseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🔒 Fechar Ticket", style=discord.ButtonStyle.red, custom_id="close_ticket")
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button):
        roles = [r.id for r in interaction.user.roles]
        if STAFF_ROLE_ID not in roles and MOD_ROLE_ID not in roles and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("Só a Staff pode fechar o ticket.", ephemeral=True)
            return
        await interaction.response.send_message("Fechando em 5 segundos... Salvando histórico.", ephemeral=True)
        channel = interaction.channel
        messages = []
        async for msg in channel.history(limit=500, oldest_first=True):
            messages.append(f"[{msg.created_at.strftime('%d/%m %H:%M')}] {msg.author}: {msg.content}")
        transcript = "\n".join(messages) if messages else "Sem mensagens."
        log_channel = interaction.guild.get_channel(LOG_CHANNEL_ID)
        if log_channel:
            file = discord.File(io.StringIO(transcript), filename=f"ticket-{channel.name}.txt")
            await log_channel.send(f"🎫 Ticket `{channel.name}` fechado por {interaction.user.mention}", file=file)
        await channel.send("Ticket fechado! Como foi o atendimento? ⭐ = Ruim | ⭐⭐⭐ = Ok | ⭐⭐⭐⭐⭐ = Perfeito")
        await asyncio.sleep(5)
        await channel.delete()

class PanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🎫 Abrir Ticket - Suporte", style=discord.ButtonStyle.blurple, custom_id="open_ticket")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
        existing = discord.utils.get(guild.channels, name=f"ticket-{user.name.lower().replace(' ', '-')}")
        if existing:
            await interaction.response.send_message(f"Você já tem um ticket: {existing.mention}", ephemeral=True)
            return
        staff_role = guild.get_role(STAFF_ROLE_ID)
        mod_role = guild.get_role(MOD_ROLE_ID)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            staff_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            mod_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True)
        }
        category = guild.get_channel(TICKET_CATEGORY_ID)
        channel = await guild.create_text_channel(name=f"ticket-{user.name}", category=category, overwrites=overwrites, topic=f"Ticket de {user.id}")
        embed = discord.Embed(title="🎫 Ticket de Suporte", description=f"Olá {user.mention}!\n\nDescreva seu problema e aguarde a Staff.\nNão marque ninguém, já fomos notificados.", color=discord.Color.blurple())
        await channel.send(content=f"{staff_role.mention} {mod_role.mention} | Novo ticket de {user.mention}", embed=embed, view=CloseView())
        await interaction.response.send_message(f"Ticket criado: {channel.mention}", ephemeral=True)

@bot.event
async def on_ready():
    print(f"Logado como {bot.user}")
    bot.add_view(PanelView())
    bot.add_view(CloseView())

@bot.command()
@commands.has_permissions(administrator=True)
async def painel(ctx):
    embed = discord.Embed(title="🎫 ATENDIMENTO", description="Precisa de ajuda? Clica no botão abaixo pra abrir um ticket!\n\nNossa equipe vai te atender o mais rápido possível.\nNão abra ticket à toa, nem marque a staff no privado.", color=discord.Color.blurple())
    await ctx.send(embed=embed, view=PanelView())
    await ctx.message.delete()

bot.run(TOKEN)
