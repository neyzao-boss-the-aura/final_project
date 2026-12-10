from flask import Flask, render_template, request, redirect, url_for, flash
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from flask_login import LoginManager, login_user, logout_user, login_required, current_user

import database
from banco_dados import tabela_equipamentos, tabela_servico, tabela_recurso, tabela_usuario
from database import *
from functools import wraps
from datetime import datetime
from templates import *

app = Flask(__name__)
app.secret_key = "chave-secreta-projeto-2026"



# SITUAÇÃO ATUAL: CONFIGURANDO O EDITAR NO HTML
# PENDÊNCIAS: TERMINAR HTML DOS FORMULÁRIOS COM LISTAS E EDITAR,
# DETALHES E RELATÓRIO, CHAVES ESTRANGEIRAS DO BANCO COM LISTAS AUXILIARES
# CADASTRAR USUÁRIOS DENTRO DA APP


@app.route("/")
@login_required
def inicio ():
    return render_template("inicio.html")

#Configurar Flask-login
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Faça login para acessar"

#Prevenir gargalo "too many connections"
@app.teardown_appcontext
def shutdown_session(exception=None):
    db_session.remove()

#Carregar informações do usuário logado
@login_manager.user_loader
def load_user(user_id):
    return db_session.get(Usuario, int(user_id))

def roles_required (*papeis_permitidos):
    # Decorator para restringir acesso baseado no papel do usuário logado
    def decorator(f):
        @wraps(f)
        @login_required
        def decorated_function(*args, **kwargs):
            if current_user.papel not in papeis_permitidos:
                flash("Acesso negado: Você não tem permissão para acessar esta página", "error")
                return redirect(url_for("inicio"))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

#Interface de autenticação
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("senha", "").strip()

        usuario_sql = select(Usuario).where(Usuario.email == email)
        usuario_resultado = db_session.execute(usuario_sql).scalar()

        if not usuario_resultado:
            flash("Falha ao autenticar", "error")
            return render_template("login.html")

        if usuario_resultado and usuario_resultado.check_password(password):
            login_user(usuario_resultado)
            return redirect(url_for("inicio"))

    return render_template(
        "login.html",
        registro= request.args.get("registro") == 'True')

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        nome = request.form.get("nome", "")
        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "").strip()

        if not nome and not email and not senha :
            flash("Preencha os campos", "error")
            return redirect (url_for("registro"))

        usuario_sql = select(Usuario).where (Usuario.email == email)
        usuario_email = db_session.execute(usuario_sql).scalars().all()

        if usuario_email:
            flash("E-mail já cadastrado")
            return redirect (url_for("registro"))
        try:
            novo_usuario = Usuario(
                nome=nome,
                email=email)

            novo_usuario.set_password(senha)
            db_session.add(novo_usuario)
            db_session.commit()
            flash("Usuário cadastrado com sucesso", "success")
            return redirect(url_for('login'))

        except SQLAlchemyError as e:
            print(f"SQLAlchemyError: {e}")
            flash("Erro no banco")
            pass
        except Exception as e:
            print(f"Erro ao registrar: {e}")
            flash("Erro ao registrar", "error")
            return redirect (url_for("registro"))
        return render_template("login.html")

@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    # Buscar todos os equipamentos no banco (Select)
    equipamentos = tabela_equipamentos.select_quantidade_total()

    # Buscar todos os recursos no banco (Select)
    recursos = tabela_recurso.select_quantidade_total()

    # Buscar todas as OS no banco (Select)
    ordens = tabela_servico.select_quantidade_total()

    # Buscar todos os usuários no banco (Select)
    usuarios = tabela_usuario.select_quantidade_total()

    return render_template(
        "dashboard.html",
        total_equipamentos=equipamentos,
        total_recursos=recursos,
        total_servicos=ordens,
        total_usuarios=usuarios
    )

@app.route("/equipamentos", methods=["GET", "POST"])
@roles_required("Administrador", "Técnico")
def listar_equipamentos():
    novo_equipamento = tabela_equipamentos.select_todos_equipamentos()
    print(novo_equipamento)
    return render_template("listar_equipamentos.html", equipamentos=novo_equipamento)

@app.route("/usuarios", methods=["GET", "POST"])
@roles_required("Administrador")
def listar_usuarios():
    novo_usuario = tabela_usuario.select_todos_usuarios()
    return render_template("listar_usuarios.html", usuarios=novo_usuario)

@app.route("/recursos", methods=["GET", "POST"])
@roles_required("Administrador", "Técnico")
def listar_recursos():
    novo_recurso = tabela_recurso.select_todos_recursos()
    return render_template("listar_recursos.html", recursos=novo_recurso)

@app.route("/ordem_servicos", methods=["GET", "POST"])
@roles_required("Administrador", "Técnico", "Funcionário")
def listar_ordem_servicos():
    if current_user.papel == 'Administrador'or current_user.papel == 'Técnico':
        nova_ordem_servicos = tabela_servico.select_todos_ordem()
    else:
        nova_ordem_servicos = tabela_servico.select_ordem_por_usuario(current_user.nome)
    return render_template("listar_ordem_servicos.html", ordem_servicos=nova_ordem_servicos)

@app.route("/usuarios/<id_usuario>", methods=["GET", "POST"])
@roles_required("Administrador")
def editar_usuario(id_usuario):
    #Buscar o jogador no banco
    usuario = tabela_usuario.select_um_usuario(id_usuario)
    #Salvar as alterações
    if request.method == "POST":
        papel = request.form.get("papel", "").strip()

        # 2- Verificar se foi digitado
        if not papel:
            flash("Preencha o papel", "error")
        if usuario.id == current_user.id:
            flash('Você não pode alterar seu papel de ADM geral', 'error')
            return redirect(url_for('listar_usuarios'))
        else:
            flash("Papel do usuário modificado com sucesso", "success")
            usuario.papel = papel
            db_session.commit()

    #Carregar as informações
    #usuarios = tabela_usuario.select_todos_usuarios()
    return render_template("editar_usuarios.html", usuario=usuario, editar = editar_usuario)

@app.route("/equipamentos/excluir/<id_equipamento>", methods=["GET", "POST"])
@roles_required("Administrador")
def excluir_equipamento(id_equipamento):
    equipamento = tabela_equipamentos.select_um_equipamento(id_equipamento)

    if equipamento:
        id_excluido = equipamento.id
        nome_excluido = equipamento.nome
        quantidade_excluido = equipamento.quantidade
        nota_usuario_excluido = equipamento.nota_usuario
        flash("Equipamento excluido com sucesso", "success")
        db_session.delete(equipamento)
        db_session.commit()

    #return render_template("listar_equipamentos.html", equipamento=equipamento, excluir = excluir_equipamento)
    return redirect(url_for("listar_equipamentos", equipamento=equipamento, excluir = excluir_equipamento))

@app.route("/equipamento/novo", methods=["GET", "POST"])
@roles_required("Administrador", "Técnico")
def novo_equipamento():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        quantidade = request.form.get("quantidade", "").strip()
        nota_usuario = request.form.get("nota_usuario", "").strip()

        if not nome:
            flash('Por favor, insira o nome do equipamento', 'error')
            return redirect(url_for("novo_equipamento"))
        if not quantidade:
            flash('Por favor, insira a quantidade', 'error')
            return redirect(url_for("novo_equipamento"))
        if not nota_usuario:
            flash('Por favor, deixe uma nota do usuário', 'error')
            return redirect(url_for("novo_equipamento"))

        tabela_equipamentos.salvar(nome=nome, responsavel=current_user.nome, quantidade=quantidade, nota_usuario=nota_usuario)
        return redirect(url_for("novo_equipamento"))

    equipamentos_lista = tabela_equipamentos.select_todos_equipamentos()
    print(equipamentos_lista)
    return render_template("novo_equipamento.html", equipamentos=equipamentos_lista)

@app.route("/equipamentos_editar/<id_equipamento>", methods=["GET", "POST"])
@roles_required("Administrador")
def editar_equipamentos(id_equipamento):
    equipamento = tabela_equipamentos.select_um_equipamento(id_equipamento)

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        quantidade = request.form.get("quantidade", "").strip()
        nota_usuario = request.form.get("nota_usuario", "").strip()

        if not nome:
            flash('Por favor, selecione o nome do equipamento', 'error')
        if not quantidade:
            flash('Por favor, selecione a quantidade de equipamentos', 'error')
        if not nota_usuario:
            flash('Por favor, escreva a nota do usuário', 'error')
        else:
            equipamento.nome = nome
            equipamento.quantidade = quantidade
            equipamento.nota_usuario = nota_usuario
            flash("Equipamento atualizado com sucesso", "success")
            db_session.commit()

    return render_template("editar_equipamentos.html",
                           equipamento=equipamento, editar=editar_equipamentos)

@app.route("/recursos/excluir/<id_recurso>", methods=["GET", "POST"])
@roles_required("Administrador")
def excluir_recurso(id_recurso):
    recurso = tabela_recurso.select_um_recurso(id_recurso)

    if recurso:
        id_excluido = recurso.id
        nome_excluido = recurso.nome
        responsavel_excluido = recurso.responsavel
        descricao_excluido = recurso.descricao
        flash("Equipamento excluido com sucesso", "success")
        db_session.delete(recurso)
        db_session.commit()

    #return render_template("listar_recursos.html", recurso=recurso, excluir = excluir_recurso)
    return redirect(url_for("listar_recursos", recurso=recurso, excluir=excluir_recurso))

@app.route("/recurso/novo", methods=["GET", "POST"])
@roles_required("Administrador", "Técnico")
def novo_recurso():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        descricao = request.form.get("descricao", "").strip()

        if not nome:
            flash('Por favor, insira o nome do recurso', 'error')
            return redirect(url_for("novo_recurso"))
        if not descricao:
            flash('Por favor, deixe uma nota de descrição', 'error')
            return redirect(url_for("novo_recurso"))
        else:
            tabela_recurso.salvar(nome=nome, responsavel=current_user.nome, descricao=descricao)
            db_session.commit()
            return redirect(url_for("novo_recurso"))

    recursos = tabela_recurso.select_todos_recursos()
    usuarios = tabela_usuario.select_todos_usuarios()
    print(recursos)
    return render_template("novo_recurso.html", novo_recurso=recursos, usuarios=usuarios)

@app.route("/recursos/<id_recurso>", methods=["GET", "POST"])
@roles_required("Administrador", "Técnico")
def editar_recursos(id_recurso):
    # Buscar a ordem no banco
    recurso = tabela_recurso.select_um_recurso(id_recurso)

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        descricao = request.form.get("descricao", "").strip()

        if not nome:
            flash('Por favor, selecione o nome do recurso', 'error')
        if not descricao:
            flash('Por favor, escreva a descrição', 'error')
        else:
            recurso.nome = nome
            recurso.descricao = descricao
            flash("Recurso atualizado com sucesso", "success")
            db_session.commit()

    return render_template("editar_recursos.html",
                           recurso=recurso, editar=editar_recursos)

@app.route("/ordem_servicos/nova", methods=["GET", "POST"])
@roles_required("Administrador", "Técnico", "Funcionário")
def nova_ordem_servicos():
    if request.method == "POST":
        executor = request.form.get("executor", "").strip()
        prioridade = request.form.get("prioridade", "").strip()
        estado = request.form.get("estado", "").strip()
        data_prazo = request.form.get("data_prazo", "").strip()
        descricao = request.form.get("descricao", "").strip()

        if not executor:
            flash('Por favor, selecione o executor da Ordem', 'error')
        if not prioridade:
            flash('Por favor, insira a prioridade', 'error')
            return redirect(url_for("nova_ordem_servicos"))
        if not estado:
            flash('Por favor, selecione o status da Ordem de Serviço', 'error')
            return redirect(url_for("nova_ordem_servicos"))
        if not data_prazo:
            flash('Por favor, insira a data do prazo', 'error')
            return redirect(url_for("nova_ordem_servicos"))
        if not descricao:
            flash('Por favor, digite a descrição da OS', 'error')
            return redirect(url_for("nova_ordem_servicos"))

        else:
            tabela_servico.salvar(responsavel=current_user.nome, executor=executor,
                                  prioridade=prioridade, estado=estado,
                                  data_prazo=data_prazo, descricao=descricao)
            db_session.commit()
            return redirect(url_for("nova_ordem_servicos"))

    nova_ordem_servicos = tabela_servico.select_todos_ordem()
    usuarios = tabela_usuario.select_todos_usuarios()

    return render_template("nova_ordem_servico.html", nova_ordem_servicos=nova_ordem_servicos, usuarios=usuarios)

@app.route("/ordem_servicos_editar/<id_ordem_servico>", methods=["GET", "POST"])
@roles_required("Administrador", "Técnico")
def editar_ordem_servicos(id_ordem_servico):
    #Buscar a ordem no banco
    ordem_servico = tabela_servico.select_um_ordem_servico(id_ordem_servico)
    usuarios = tabela_usuario.select_todos_usuarios()
    #Salvar as alterações
    if request.method == "POST":
        executor = request.form.get("executor", "").strip()
        prioridade = request.form.get("prioridade", "").strip()
        estado = request.form.get("estado", "").strip()
        data_prazo = request.form.get("data_prazo", "").strip()
        descricao = request.form.get("descricao", "").strip()

        # 2- Verificar se foi digitado
        if not executor:
            flash('Por favor, selecione o nome do executor', 'error')
        if not prioridade:
            flash('Por favor, selecione a prioridade', 'error')
        if not estado:
            flash('Por favor, selecione o status da OS', 'error')
        if not data_prazo:
            flash('Por favor, selecione a data do prazo', 'error')
        if not descricao:
            flash('Por favor, digite a descrição da OS', 'error')
        else:
            ordem_servico.executor = executor
            ordem_servico.prioridade = prioridade
            ordem_servico.estado = estado
            ordem_servico.data_prazo = data_prazo
            ordem_servico.descricao = descricao
            flash("Ordem de Serviço atualizada com sucesso", "success")
            db_session.commit()

    return render_template("editar_ordem_servicos.html", ordem_servico=ordem_servico,
                           usuarios=usuarios, editar=editar_ordem_servicos)

@app.route("/servicos/excluir/<id_ordem_servico>", methods=["GET", "POST"])
@roles_required("Administrador")
def excluir_servico(id_ordem_servico):
    servico = tabela_servico.select_um_ordem_servico(id_ordem_servico)

    if servico:
        id_excluido = servico.id
        responsavel_excluido = servico.responsavel
        executor_excluido = servico.executor
        prioridade_excluido = servico.prioridade
        estado_excluido = servico.estado
        data_abertura_excluido = servico.data_abertura
        data_prazo_excluido = servico.data_prazo
        descricao_excluido = servico.descricao
        flash("Ordem de serviço excluida com sucesso", "success")
        db_session.delete(servico)
        db_session.commit()

    #return render_template("listar_recursos.html", recurso=recurso, excluir = excluir_recurso)
    return redirect(url_for("listar_ordem_servicos", servico=servico, excluir=excluir_servico))

@app.route("/detalhes_os/<id_ordem_servico>", methods=["GET", "POST"])
@roles_required("Administrador", "Técnico")
def detalhes_os(id_ordem_servico):
    detalhes_ordem = tabela_servico.select_um_ordem_servico(id_ordem_servico)
    return render_template("detalhes_os.html", ordem_servico=detalhes_ordem)

@app.route("/usuario/excluir/<id_usuario>", methods=["GET", "POST"])
@roles_required("Administrador")
def excluir_usuario(id_usuario):
    usuario = tabela_servico.select_um_ordem_servico(id_usuario)

    if usuario:
        id_excluido = usuario.id
        nome_excluido = usuario.nome
        email_excluido = usuario.email
        papel_excluido = usuario.papel
        senha_hash_excluido = usuario.senha_hash
        criado_em_excluido = usuario.criado_em
        atualizado_em_excluido = usuario.atualizado_em
        descricao_excluido = usuario.descricao
        flash("Usuário excluido com sucesso", "success")
        db_session.delete(usuario)
        db_session.commit()

    #return render_template("listar_usuarios.html", usuario=usuario, excluir=excluir_usuario)
    return redirect(url_for("listar_usuarios", usuario=usuario, excluir=excluir_usuario))

@app.route("/detalhes_usuarios/<id_usuario>", methods=["GET", "POST"])
@roles_required("Administrador", "Técnico")
def detalhes_usuario(id_usuario):
    detalhes_usuario = tabela_usuario.select_um_usuario(id_usuario)
    return render_template("detalhes_usuarios.html", usuario=detalhes_usuario)

if __name__ == "__main__":
    app.run(debug=True)