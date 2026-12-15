import asyncpg
from app.config import Config


class Database:
    def __init__(self):
        self.pool = None

    async def connect(self):
        self.pool = await asyncpg.create_pool(
            Config.DATABASE_URL
        )

        async with self.pool.acquire() as connection:
            await connection.execute("""
                CREATE TABLE IF NOT EXISTS chat_history (
                    id BIGSERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMPTZ DEFAULT NOW()
                )
            """)

            await connection.execute("""
                CREATE INDEX IF NOT EXISTS
                chat_history_user_id_idx
                ON chat_history (user_id, id)
            """)

    async def save_message(self, user_id, role, content):
        async with self.pool.acquire() as connection:
            await connection.execute(
                """
                INSERT INTO chat_history (user_id, role, content)
                VALUES ($1, $2, $3)
                """,
                user_id, role, content
            )

    async def get_history(self, user_id, limit=20):
        async with self.pool.acquire() as connection:
            rows = await connection.fetch(
                """
                SELECT role, content
                FROM (
                    SELECT role, content, id
                    FROM chat_history
                    WHERE user_id = $1
                    ORDER BY id DESC
                    LIMIT $2
                ) AS recent
                ORDER BY id ASC
                """,
                user_id, limit
            )

        return [
            {"role": row["role"], "content": row["content"]}
            for row in rows
        ]

    async def clear_history(self, user_id):
        async with self.pool.acquire() as connection:
            await connection.execute(
                "DELETE FROM chat_history WHERE user_id = $1",
                user_id
            )

    async def close(self):
        if self.pool:
            await self.pool.close()
