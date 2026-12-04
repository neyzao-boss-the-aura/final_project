from flask import flash
from sqlalchemy import select, func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import aliased
from sqlalchemy.sql.elements import or_

from database import db_session, Recurso, Usuario

def select_todos_recursos():
    # Buscar todos os times no banco
    # 1- Montar o select
    recursos_sql = (
    select(Recurso)
)
    # join(Tabela que eu quero juntar, condição = Chave estrangeira == Chave primária)
    recursos = db_session.execute(recursos_sql).scalars().all()
    return recursos

def select_quantidade_total():
    recursos_sql = select(func.count(Recurso.id))
    qntd_total = db_session.execute(recursos_sql).scalar()
    return qntd_total

def salvar(nome, responsavel, descricao):
    # 3- Salvar no banco
    try:
        novo_recurso = Recurso(nome=nome, responsavel=responsavel, descricao=descricao)
        db_session.add(novo_recurso)
        db_session.commit()
        flash("Recurso criado com sucesso", "success")
        return novo_recurso
    except SQLAlchemyError as e:
        db_session.rollback()
        flash("Ocorreu um erro, tente novamente", "error")
        print(f"{e}")
    except Exception as e:
        db_session.rollback()
        flash("Ocorreu um erro, tente novamente", "error")
        print(f"Erro: {e}")

def select_um_recurso(id_recurso):
    recurso_sql = select(Recurso).where(Recurso.id == id_recurso)
    recurso = db_session.execute(recurso_sql).scalar_one_or_none()
    return recurso