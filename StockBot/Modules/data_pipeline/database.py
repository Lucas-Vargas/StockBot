from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from StockBot.Modules.data_pipeline.config import settings


engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)