import json, os
from pathlib import Path
from sqlalchemy import JSON, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///twiggy.db").replace("postgresql://", "postgresql+psycopg://"))
Session = sessionmaker(engine)
DATA = Path(__file__).parents[2] / "dataset"

class Base(DeclarativeBase): pass

class Doc:  # id plus the full dataset record, so no attribute is lost
    id: Mapped[str] = mapped_column(primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)

class Restaurant(Doc, Base): __tablename__ = "restaurants"
class Dish(Doc, Base): __tablename__ = "dishes"
class User(Doc, Base): __tablename__ = "users"      # profile + cart
class Order(Doc, Base): __tablename__ = "orders"

class Account(Base):
    __tablename__ = "accounts"
    email: Mapped[str] = mapped_column(primary_key=True)
    password: Mapped[str]
    user_id: Mapped[str]

class Confirmation(Base):
    __tablename__ = "confirmations"
    id: Mapped[str] = mapped_column(primary_key=True)  # sha256 of the secret
    user_id: Mapped[str]
    snapshot: Mapped[str]
    expires: Mapped[float]
    used: Mapped[bool] = mapped_column(default=False)

def seed():
    Base.metadata.create_all(engine)
    with Session.begin() as s:
        for model, name in ((Restaurant, "restaurants"), (Dish, "dishes")):
            for r in json.loads((DATA / f"{name}.json").read_text()):
                s.merge(model(id=r["id"], data=r))
