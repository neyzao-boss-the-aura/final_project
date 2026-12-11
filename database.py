import os
from datetime import date, datetime

from django.core.checks import database
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, DateTime, Date
from sqlalchemy.orm import declarative_base, relationship, sessionmaker, scoped_session
from sqlalchemy.sql import func
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

engine = create_engine("mysql+pymysql://root:senaisp@localhost/projeto_final_2026")

db_session = scoped_session (sessionmaker(bind=engine))

Base = declarative_base()

class Equipamento(Base):
    __tablename__ = "equipamentos"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(50), nullable=False)
    responsavel = Column(String(50), nullable=False)
    quantidade = Column(Integer, default=0)
    nota_usuario = Column(String(300), default=0)

    def __repr__(self):
        return f"{self.nome}"

class Recurso(Base):
    __tablename__ = "recursos"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(50), nullable=False)
    responsavel = Column(Integer, ForeignKey('usuarios.id'), nullable=False)
    descricao = Column(String(300))

    def __repr__(self):
        return f"{self.nome}"

class Ordem(Base):
    __tablename__ = "ordens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    responsavel = Column(Integer, ForeignKey('usuarios.id'), nullable=False)
    executor = Column(Integer, ForeignKey('usuarios.id'), nullable=False)
    prioridade = Column(String(50))
    estado = Column(String(50))
    equipamento = Column(Integer, ForeignKey('equipamentos.id'), nullable=True)
    data_abertura = Column(Date, default=date.today)
    data_prazo = Column(Date)
    descricao = Column(String(350))

    # Relação da OS com os itens
    recursos = relationship("RecursoOS", cascade="all, delete-orphan")
    responsavel_usuario = relationship(
        "Usuario",
        foreign_keys=[responsavel]
    )
    executor_usuario = relationship(
        "Usuario",
        foreign_keys=[executor]
    )
    equipamentos = relationship("Equipamento")

    def __repr__(self):
        return f"{self.id}"

class RecursoOS(Base):
    __tablename__ = "recursos_ordens"
    id = Column(Integer, primary_key=True, autoincrement=True)
    id_ordem = Column(Integer, ForeignKey('ordens.id'), nullable=False)
    id_recurso = Column(Integer, ForeignKey('recursos.id'), nullable=False)

    # Relacionamentos
    recurso = relationship("Recurso")

class Usuario(Base, UserMixin):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(50), nullable=False)
    email = Column(String(120), unique=True, nullable=False)
    papel = Column(String(50), default="Visitante", nullable=False)
    senha_hash = Column(String(255), nullable=False)
    criado_em = Column(DateTime, default=datetime.now)
    atualizado_em = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    #Senha
    def set_password(self, password):
        self.senha_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.senha_hash, password)

    def __repr__(self):
        return f"{self.nome}"

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)