"""Topic: Database (SQLAlchemy) — engine/session setup, models, CRUD via Depends.
Uses a local SQLite file so this runs with zero external setup."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from pydantic import BaseModel, ConfigDict

DATABASE_URL = "sqlite:///./handson.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class Book(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    author = Column(String, nullable=False)


Base.metadata.create_all(bind=engine)

router = APIRouter(prefix="/db", tags=["database"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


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
def list_books(db: Session = Depends(get_db)):
    return db.query(Book).all()


@router.get("/books/{book_id}", response_model=BookOut)
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book
