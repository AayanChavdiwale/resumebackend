import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DB_URL = os.getenv("DB_URL", "mysql+pymysql://root:MABPUtHqgdkczimfhcEdfddVqDUykkJf@altaria.proxy.rlwy.net:22991/railway")
engine = create_engine(DB_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()
