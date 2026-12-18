from __future__ import annotations

from sqlalchemy.engine import Engine

from database.connection import Base, engine
from database.seed import seed_demo_data


def init_db(target_engine: Engine = engine, seed: bool = True) -> None:
    Base.metadata.create_all(bind=target_engine)
    if seed:
        seed_demo_data(target_engine=target_engine)


if __name__ == "__main__":
    init_db(seed=True)
    print("Base de données mridtracker initialisée avec succès.")
