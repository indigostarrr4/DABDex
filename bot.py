
import os
import random
import asyncio
import discord
from discord import app_commands
from discord.ext import commands, tasks
from dotenv import load_dotenv

from database import Database
from characters import load_characters

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
SPAWN_MINUTES = int(os.getenv("SPAWN_INTERVAL_MINUTES", "30"))

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)
db = Database("dabdex.sqlite3")
characters = load_characters()
active_spawns = {}  # guild_id -> character dict

RARITY_EMOJI = {
    "Common": "⚪", "Uncommon": "🟢", "Rare": "🔵",
    "Epic": "🟣", "Legendary": "🟠", "Mythic": "🔴",
    "Secret": "✨"
}

def make_character_embed(character):
    rarity = character.get("rarity", "Common")
    embed = discord.Embed(
        title="A character appeared!",
        description=f"Type `/catch {character['name']}` to collect it!",
        color=discord.Color.blurple()
    )
    embed.add_field(name="Rarity", value=f"{RARITY_EMOJI.get(rarity, '⭐')} {rarity}")
    if character.get("image"):
        embed.set_image(url=character["image"])
    embed.set_footer(text="DABDex • Gotta collect 'em all")
    return embed

@bot.event
async def on_ready():
    await db.initialize()
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash commands.")
    except Exception as exc:
        print(f"Command sync failed: {exc}")
    if not spawn_loop.is_running():
        spawn_loop.start()
    print(f"Logged in as {bot.user}.")

@tasks.loop(minutes=SPAWN_MINUTES)
async def spawn_loop():
    for guild in bot.guilds:
        channel_id = await db.get_spawn_channel(guild.id)
        if not channel_id or guild.id in active_spawns:
            continue
        channel = guild.get_channel(channel_id)
        if channel is None:
            continue
        character = random.choice(characters)
        active_spawns[guild.id] = character
        try:
            await channel.send(embed=make_character_embed(character))
        except discord.Forbidden:
            active_spawns.pop(guild.id, None)

@spawn_loop.before_loop
async def before_spawn_loop():
    await bot.wait_until_ready()

@bot.tree.command(name="catch", description="Catch the character currently spawned in this server.")
@app_commands.describe(name="The character's exact name")
async def catch(interaction: discord.Interaction, name: str):
    character = active_spawns.get(interaction.guild_id)
    if character is None:
        await interaction.response.send_message("There isn't a character to catch right now. Keep an eye out! 👀", ephemeral=True)
        return
    if name.casefold() != character["name"].casefold():
        await interaction.response.send_message("Nope, that's not the character's name. Try again!", ephemeral=True)
        return
    # Locking the spawn prevents two users claiming the same character at once.
    active_spawns.pop(interaction.guild_id, None)
    await db.add_character(interaction.guild_id, interaction.user.id, character["id"])
    await interaction.response.send_message(
        f"🎉 {interaction.user.mention} caught **{character['name']}** ({character.get('rarity', 'Common')})!"
    )

@bot.tree.command(name="collection", description="View your collected characters.")
async def collection(interaction: discord.Interaction):
    items = await db.get_collection(interaction.guild_id, interaction.user.id)
    if not items:
        await interaction.response.send_message("Your collection is empty. Catch your first character! 🌱", ephemeral=True)
        return
    lines = [f"**{name}** — x{count}" for name, count in items[:25]]
    embed = discord.Embed(title=f"{interaction.user.display_name}'s DABDex", description="\n".join(lines), color=discord.Color.gold())
    embed.set_footer(text=f"{sum(count for _, count in items)} total characters")
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="dex", description="Browse every character available in DABDex.")
async def dex(interaction: discord.Interaction):
    lines = [
        f"{RARITY_EMOJI.get(c.get('rarity', 'Common'), '⭐')} **{c['name']}** — {c.get('rarity', 'Common')}"
        for c in characters[:40]
    ]
    embed = discord.Embed(title="DABDex Character Index", description="\n".join(lines) or "No characters added yet.", color=discord.Color.blurple())
    if len(characters) > 40:
        embed.set_footer(text=f"Showing 40 of {len(characters)} characters.")
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="profile", description="See your DABDex collection stats.")
async def profile(interaction: discord.Interaction):
    total, unique = await db.get_stats(interaction.guild_id, interaction.user.id)
    embed = discord.Embed(title=f"{interaction.user.display_name}'s Profile", color=discord.Color.blurple())
    embed.add_field(name="Characters collected", value=str(total))
    embed.add_field(name="Unique characters", value=str(unique))
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="spawnchannel", description="Set the channel where characters appear (admin only).")
@app_commands.checks.has_permissions(manage_guild=True)
@app_commands.describe(channel="The channel DABDex should use")
async def spawnchannel(interaction: discord.Interaction, channel: discord.TextChannel):
    await db.set_spawn_channel(interaction.guild_id, channel.id)
    await interaction.response.send_message(f"✅ Spawn channel set to {channel.mention}.", ephemeral=True)

@bot.tree.command(name="spawn", description="Spawn a character now (admin only).")
@app_commands.checks.has_permissions(manage_guild=True)
async def spawn(interaction: discord.Interaction):
    if interaction.guild_id in active_spawns:
        await interaction.response.send_message("A character is already waiting to be caught!", ephemeral=True)
        return
    channel_id = await db.get_spawn_channel(interaction.guild_id)
    channel = interaction.guild.get_channel(channel_id) if channel_id else None
    if channel is None:
        await interaction.response.send_message("Set a spawn channel first with `/spawnchannel`.", ephemeral=True)
        return
    character = random.choice(characters)
    active_spawns[interaction.guild_id] = character
    await channel.send(embed=make_character_embed(character))
    await interaction.response.send_message(f"Spawned a character in {channel.mention}.", ephemeral=True)

@spawnchannel.error
@spawn.error
async def admin_command_error(interaction: discord.Interaction, error):
    if isinstance(error, app_commands.MissingPermissions):
        message = "You need the **Manage Server** permission to use that command."
    else:
        message = "Something went wrong. Check the bot console for details."
        print(f"Command error: {error}")
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)

if not TOKEN:
    raise RuntimeError("Missing DISCORD_TOKEN. Copy .env.example to .env and add your bot token.")

bot.run(TOKEN)
