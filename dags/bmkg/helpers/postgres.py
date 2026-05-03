from urllib.parse import quote_plus

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from configparser import ConfigParser
from loguru import logger

class PostgresSQLClient:
    def __init__(self, config_path: str = "bmkg/config.ini"):
        self.config = ConfigParser()
        self.config.read(config_path)
        config = self.config
        postgresql_config = config['postgresql']
        self.host = postgresql_config['host']
        self.username = postgresql_config['username']
        self.password = postgresql_config['password']
        self.dbname = postgresql_config['dbname']
        self.password = quote_plus(self.password)
        self.engine = create_engine(
            f"postgresql+psycopg2://{self.username}:{self.password}@{self.host}:5432/{self.dbname}",
            pool_pre_ping=True, pool_size=20, max_overflow=20, pool_timeout=30
        )
        self.Session = sessionmaker(autoflush=False, autocommit=False, bind=self.engine)

    def get_session(self):
        return self.Session()

    def test_connection(self):
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("Database connected successfully")
            return True
        except SQLAlchemyError as e:
            print(f"Connection failed: {e}")
            return False
    
    
