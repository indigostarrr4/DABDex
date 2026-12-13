
import sqlite3
import asyncio

class Database:
    def __init__(self, path):
        self.path = path
        self.lock = asyncio.Lock()

    async def initialize(self):
        async with self.lock:
            with sqlite3.connect(self.path) as con:
                con.execute("""CREATE TABLE IF NOT EXISTS guild_settings (
                    guild_id INTEGER PRIMARY KEY, spawn_channel_id INTEGER NOT NULL
                )""")
                con.execute("""CREATE TABLE IF NOT EXISTS inventory (
                    guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
                    character_id TEXT NOT NULL, quantity INTEGER NOT NULL DEFAULT 1,
                    PRIMARY KEY (guild_id, user_id, character_id)
                )""")

    async def set_spawn_channel(self, guild_id, channel_id):
        async with self.lock:
            with sqlite3.connect(self.path) as con:
                con.execute("INSERT OR REPLACE INTO guild_settings VALUES (?, ?)", (guild_id, channel_id))

    async def get_spawn_channel(self, guild_id):
        async with self.lock:
            with sqlite3.connect(self.path) as con:
                row = con.execute("SELECT spawn_channel_id FROM guild_settings WHERE guild_id=?", (guild_id,)).fetchone()
                return row[0] if row else None

    async def add_character(self, guild_id, user_id, character_id):
        async with self.lock:
            with sqlite3.connect(self.path) as con:
                con.execute("""INSERT INTO inventory (guild_id,user_id,character_id,quantity)
                    VALUES (?,?,?,1)
                    ON CONFLICT(guild_id,user_id,character_id)
                    DO UPDATE SET quantity=quantity+1""", (guild_id, user_id, character_id))

    async def get_collection(self, guild_id, user_id):
        async with self.lock:
            with sqlite3.connect(self.path) as con:
                rows = con.execute("""
                    SELECT character_id, quantity FROM inventory
                    WHERE guild_id=? AND user_id=? ORDER BY character_id
                """, (guild_id, user_id)).fetchall()
                return rows

    async def get_stats(self, guild_id, user_id):
        async with self.lock:
            with sqlite3.connect(self.path) as con:
                row = con.execute("""
                    SELECT COALESCE(SUM(quantity),0), COUNT(*)
                    FROM inventory WHERE guild_id=? AND user_id=?
                """, (guild_id, user_id)).fetchone()
                return row[0], row[1]
