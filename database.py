"""
Database connection and pooling module using pyodbc
"""
import pyodbc
import asyncio
from typing import Optional
from contextlib import asynccontextmanager
import os
from functools import lru_cache
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class DatabasePool:
    """Database connection pool for SQL Server using pyodbc"""
    
    def __init__(self, connection_string: str, pool_size: int = 10):
        self.connection_string = connection_string
        self.pool_size = pool_size
        self._pool: list[pyodbc.Connection] = []
        self._lock = asyncio.Lock()
        self._initialized = False
    
    async def initialize(self):
        """Initialize the connection pool"""
        if self._initialized:
            return
        
        async with self._lock:
            if self._initialized:
                return
            
            # Create initial connections
            for _ in range(self.pool_size):
                conn = pyodbc.connect(self.connection_string)
                self._pool.append(conn)
            
            self._initialized = True
    
    async def get_connection(self) -> pyodbc.Connection:
        """Get a connection from the pool"""
        if not self._initialized:
            await self.initialize()
        
        async with self._lock:
            if self._pool:
                return self._pool.pop()
            else:
                # If pool is exhausted, create a new connection
                return pyodbc.connect(self.connection_string)
    
    async def return_connection(self, conn: pyodbc.Connection):
        """Return a connection to the pool"""
        # Check if connection is still alive
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
        except:
            # Connection is dead, create a new one
            try:
                conn.close()
            except:
                pass
            conn = pyodbc.connect(self.connection_string)
        
        async with self._lock:
            if len(self._pool) < self.pool_size:
                self._pool.append(conn)
            else:
                conn.close()
    
    @asynccontextmanager
    async def get_connection_context(self):
        """Context manager for getting a connection from the pool"""
        conn = await self.get_connection()
        try:
            yield conn
        finally:
            await self.return_connection(conn)
    
    async def close_all(self):
        """Close all connections in the pool"""
        async with self._lock:
            for conn in self._pool:
                try:
                    conn.close()
                except:
                    pass
            self._pool.clear()
            self._initialized = False


@lru_cache()
def get_connection_string() -> str:
    """Get database connection string from environment variables"""
    server = os.getenv("DB_SERVER", "localhost")
    database = os.getenv("DB_NAME", "YourDatabase")
    username = os.getenv("DB_USER", "")
    password = os.getenv("DB_PASSWORD", "")
    driver = os.getenv("DB_DRIVER", "{ODBC Driver 17 for SQL Server}")
    
    if username and password:
        return (
            f"DRIVER={driver};"
            f"SERVER={server};"
            f"DATABASE={database};"
            f"UID={username};"
            f"PWD={password};"
            f"TrustServerCertificate=yes;"
        )
    else:
        # Windows Authentication
        return (
            f"DRIVER={driver};"
            f"SERVER={server};"
            f"DATABASE={database};"
            f"Trusted_Connection=yes;"
            f"TrustServerCertificate=yes;"
        )


# Global database pool instance
_db_pool: Optional[DatabasePool] = None


async def get_db_pool() -> DatabasePool:
    """Get or create the database pool"""
    global _db_pool
    if _db_pool is None:
        connection_string = get_connection_string()
        # Get pool size from environment variable, default to 20
        pool_size = int(os.getenv("DB_POOL_SIZE", "20"))
        _db_pool = DatabasePool(connection_string, pool_size=pool_size)
        await _db_pool.initialize()
    return _db_pool


async def close_db_pool():
    """Close the database pool"""
    global _db_pool
    if _db_pool:
        await _db_pool.close_all()
        _db_pool = None

