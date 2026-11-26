from sqlalchemy import select

from database import Usuario, db_session


def select_um_usuario(id_usuario):
    usuario_sql = select(Usuario).where(Usuario.id == id_usuario)
    usuario = db_session.execute(usuario_sql).scalar_one_or_none()
    return usuario

def select_todos_usuarios():
    # Buscar todos os times no banco
    # 1- Montar o select
    # join(Tabela que eu quero juntar, condição = Chave estrangeira == Chave primária)
    usuarios_sql = select(Usuario).order_by(Usuario.id)
    # 2- Executar o select
    usuarios = db_session.execute(usuarios_sql).scalars().all()
    return usuarios