"""Topic: Database (SQLAlchemy) — engine/session setup, models, CRUD via Depends.
Uses a local SQLite file so this runs with zero external setup."""
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from sqlalchemy import create_engine, select, Column, Integer, String
from sqlalchemy.engine import URL
from starlette.concurrency import run_in_threadpool
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from pydantic import BaseModel, ConfigDict

DEFAULT_DATABASE_FILE = Path("handson.db")
Base = declarative_base()


class Book(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    author = Column(String, nullable=False)


def database_lifespan(database_file: Path):
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = create_engine(
            URL.create("sqlite", database=str(database_file)),
            connect_args={"check_same_thread": False},
        )
        try:
            await run_in_threadpool(Base.metadata.create_all, bind=engine)
            app.state.db_session_factory = sessionmaker(bind=engine, autoflush=False)
            try:
                yield
            finally:
                del app.state.db_session_factory
        finally:
            await run_in_threadpool(engine.dispose)

    return lifespan


router = APIRouter(prefix="/db", tags=["database"])


def get_db(request: Request):
    with request.app.state.db_session_factory() as db:
        yield db


class BookIn(BaseModel):
    title: str
    author: str


class BookOut(BookIn):
    id: int
    model_config = ConfigDict(from_attributes=True)


@router.post("/books", response_model=BookOut)
def create_book(book: BookIn, db: Session = Depends(get_db)):
    db_book = Book(title=book.title, author=book.author)
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book


@router.get("/books", response_model=list[BookOut])
def list_books(
    db: Session = Depends(get_db),
    *,
    after_id: Annotated[int, Query(ge=0, le=2**63 - 1, description="Exclusive book ID cursor")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Maximum books in this page")] = 50,
):
    page = select(Book).where(Book.id > after_id).order_by(Book.id).limit(limit)
    return db.scalars(page).all()


@router.get("/books/{book_id}", response_model=BookOut)
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book
