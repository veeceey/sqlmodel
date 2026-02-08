"""Tests for Pydantic PrivateAttr support in SQLModel.

Ensures that PrivateAttr defaults and default_factory values are properly
initialized both when constructing instances directly and when loading
them from the database via SQLAlchemy.

Ref: https://github.com/fastapi/sqlmodel/issues/149
"""

from typing import Optional

from pydantic import BaseModel, PrivateAttr
from sqlmodel import Field, Session, SQLModel, create_engine, select


def test_private_attr_default_on_construction():
    """PrivateAttr with a default should be accessible after construction."""

    class HeroConstruct(SQLModel, table=True):
        __tablename__ = "hero_construct"
        id: Optional[int] = Field(default=None, primary_key=True)
        secret_name: str
        _name: str = PrivateAttr(default="default_hero")

    engine = create_engine("sqlite://", echo=False)
    SQLModel.metadata.create_all(engine)

    hero = HeroConstruct(secret_name="Dive Wilson")
    assert hero._name == "default_hero"


def test_private_attr_default_factory_on_construction():
    """PrivateAttr with default_factory should be accessible after construction."""

    class InnerConfig(BaseModel):
        setting: int = 42

    class HeroFactory(SQLModel, table=True):
        __tablename__ = "hero_factory"
        id: Optional[int] = Field(default=None, primary_key=True)
        secret_name: str
        _config: InnerConfig = PrivateAttr(default_factory=InnerConfig)

    engine = create_engine("sqlite://", echo=False)
    SQLModel.metadata.create_all(engine)

    hero = HeroFactory(secret_name="Dive Wilson")
    assert hero._config.setting == 42


def test_private_attr_default_after_db_load():
    """PrivateAttr with a default should be accessible after loading from DB."""

    class HeroDBDefault(SQLModel, table=True):
        __tablename__ = "hero_db_default"
        id: Optional[int] = Field(default=None, primary_key=True)
        secret_name: str
        _name: str = PrivateAttr(default="default_hero")

    engine = create_engine("sqlite://", echo=False)
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        hero = HeroDBDefault(secret_name="Dive Wilson")
        session.add(hero)
        session.commit()

    with Session(engine) as session:
        result = session.exec(select(HeroDBDefault)).first()
        assert result is not None
        assert result.__pydantic_private__ is not None
        assert result._name == "default_hero"


def test_private_attr_default_factory_after_db_load():
    """PrivateAttr with default_factory should be accessible after loading from DB."""

    class InnerConfig2(BaseModel):
        setting: int = 99

    class HeroDBFactory(SQLModel, table=True):
        __tablename__ = "hero_db_factory"
        id: Optional[int] = Field(default=None, primary_key=True)
        secret_name: str
        _config: InnerConfig2 = PrivateAttr(default_factory=InnerConfig2)

    engine = create_engine("sqlite://", echo=False)
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        hero = HeroDBFactory(secret_name="Dive Wilson")
        session.add(hero)
        session.commit()

    with Session(engine) as session:
        result = session.exec(select(HeroDBFactory)).first()
        assert result is not None
        assert result.__pydantic_private__ is not None
        assert result._config.setting == 99


def test_private_attr_property_access_after_db_load():
    """Properties that access PrivateAttr should work after loading from DB."""

    class UserWithProperty(SQLModel, table=True):
        __tablename__ = "user_with_property"
        id: Optional[int] = Field(default=None, primary_key=True)
        username: str
        _anonymous: bool = PrivateAttr(default=False)

        @property
        def is_anonymous(self) -> bool:
            return self._anonymous

    engine = create_engine("sqlite://", echo=False)
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        user = UserWithProperty(username="testuser")
        session.add(user)
        session.commit()

    with Session(engine) as session:
        result = session.exec(select(UserWithProperty)).first()
        assert result is not None
        assert result.is_anonymous is False


def test_private_attr_without_default_not_in_private_dict():
    """PrivateAttr without a default should not appear in __pydantic_private__."""

    class HeroNoDefault(SQLModel, table=True):
        __tablename__ = "hero_no_default"
        id: Optional[int] = Field(default=None, primary_key=True)
        secret_name: str
        _no_default: str = PrivateAttr()

    engine = create_engine("sqlite://", echo=False)
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        hero = HeroNoDefault(secret_name="Test")
        hero._no_default = "set_manually"
        session.add(hero)
        session.commit()

    with Session(engine) as session:
        result = session.exec(select(HeroNoDefault)).first()
        assert result is not None
        assert result.__pydantic_private__ is not None
        # _no_default has no default, so it should NOT be pre-populated
        assert "_no_default" not in result.__pydantic_private__
