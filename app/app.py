from database import criar_tabelas, popular_dados_iniciais
from flask import Flask, redirect, render_template, request, session, url_for
from models import Administrador, Aluno, Curso, Nota, Professor, Usuario

app = Flask(__name__)
app.secret_key = "3kr3jr4kmc9e3ndi83nejd83n32h"

DIAS_SEMANA = {
    1: "Segunda",
    2: "Terça",
    3: "Quarta",
    4: "Quinta",
    5: "Sexta",
    6: "Sábado",
    7: "Domingo",
}


def usuario_logado() -> Usuario | None:
    user_id = session.get("user_id")
    return Usuario.buscar_por_id(user_id) if user_id else None


def exigir_perfil(classe):
    usuario = usuario_logado()
    if not usuario:
        return None, redirect(url_for("login"))
    if not isinstance(usuario, classe):
        return None, ("Acesso negado para o seu perfil.", 403)
    return usuario, None


def ler_horarios_form() -> list[tuple[int, str, str]]:
    dias = request.form.getlist("dia_semana")
    inicios = request.form.getlist("hora_inicio")
    fims = request.form.getlist("hora_fim")
    total = min(len(dias), len(inicios), len(fims))
    horarios = []
    for i in range(total):
        dia = dias[i]
        inicio = inicios[i].strip()
        fim = fims[i].strip()
        if dia and inicio and fim:
            if fim <= inicio:
                raise ValueError("A hora final deve ser maior que a hora inicial.")
            horarios.append((int(dia), inicio, fim))
    return horarios


@app.route("/", methods=["GET", "POST"])
def login():
    erro = None
    if request.method == "POST":
        login_form = request.form.get("login", "").strip()
        senha_form = request.form.get("senha", "")

        usuario = Usuario.autenticar(login_form, senha_form)
        if not usuario:
            erro = "Login ou senha incorretos!"
            return render_template("login.html", erro=erro)

        session.clear()
        session["user_id"] = usuario.id
        return redirect(url_for(usuario.rota_inicial()))

    return render_template("login.html", erro=erro)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/admin", methods=["GET", "POST"])
def painel_admin():
    admin, bloqueio = exigir_perfil(Administrador)
    if bloqueio:
        return bloqueio

    erro = request.args.get("erro")
    sucesso = request.args.get("sucesso")

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        login_u = request.form.get("login", "").strip()
        senha = request.form.get("senha", "")
        perfil = request.form.get("perfil", "")
        matricula = request.form.get("matricula", "").strip()

        if (
            not nome
            or not login_u
            or not senha
            or perfil not in ("aluno", "professor", "admin")
        ):
            erro = "Preencha todos os campos obrigatórios."
        elif perfil == "aluno" and not matricula:
            erro = "Informe a matrícula para cadastrar um aluno."
        else:
            if perfil == "aluno":
                novo = Aluno(None, nome, login_u, senha, matricula)
            elif perfil == "professor":
                novo = Professor(None, nome, login_u, senha)
            else:
                novo = Administrador(None, nome, login_u, senha)

            if admin.cadastrar_usuario(novo):
                return redirect(
                    url_for("painel_admin", sucesso="Usuário cadastrado com sucesso!")
                )
            erro = "Não foi possível cadastrar (login ou matrícula já em uso)."

    return render_template(
        "admin.html",
        admin=admin,
        alunos=admin.listar_alunos(),
        professores=admin.listar_professores(),
        admins=admin.listar_admins(),
        erro=erro,
        sucesso=sucesso,
    )


@app.route("/admin/usuarios/editar/<int:id_usuario>", methods=["GET", "POST"])
def editar_usuario(id_usuario):
    admin, bloqueio = exigir_perfil(Administrador)
    if bloqueio:
        return bloqueio

    alvo = Usuario.buscar_por_id(id_usuario)
    if not alvo:
        return redirect(url_for("painel_admin", erro="Usuário não encontrado."))

    erro = None
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        login_u = request.form.get("login", "").strip()
        senha = request.form.get("senha", "")
        matricula = request.form.get("matricula", "").strip()

        if not nome or not login_u or (isinstance(alvo, Aluno) and not matricula):
            erro = "Preencha todos os campos obrigatórios."
        else:
            if isinstance(alvo, Aluno):
                editado = Aluno(
                    id_usuario, nome, login_u, senha, matricula, alvo.id_aluno
                )
            elif isinstance(alvo, Professor):
                editado = Professor(id_usuario, nome, login_u, senha, alvo.id_professor)
            else:
                editado = Administrador(id_usuario, nome, login_u, senha)

            if admin.atualizar_usuario(editado):
                return redirect(
                    url_for("painel_admin", sucesso="Usuário atualizado com sucesso!")
                )
            erro = "Não foi possível atualizar (login ou matrícula já em uso)."

    return render_template("editar_usuario.html", admin=admin, usuario=alvo, erro=erro)


@app.route("/admin/usuarios/excluir/<int:id_usuario>", methods=["POST"])
def excluir_usuario(id_usuario):
    admin, bloqueio = exigir_perfil(Administrador)
    if bloqueio:
        return bloqueio

    if id_usuario == admin.id:
        return redirect(
            url_for("painel_admin", erro="Você não pode excluir a própria conta.")
        )
    if admin.remover_usuario(id_usuario):
        return redirect(
            url_for("painel_admin", sucesso="Usuário excluído com sucesso!")
        )
    return redirect(
        url_for(
            "painel_admin",
            erro="Não foi possível excluir (se for professor, reatribua os cursos dele antes).",
        )
    )


@app.route("/admin/cursos", methods=["GET", "POST"])
def admin_cursos():
    admin, bloqueio = exigir_perfil(Administrador)
    if bloqueio:
        return bloqueio

    erro = request.args.get("erro")
    sucesso = request.args.get("sucesso")

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        carga = request.form.get("carga_horaria", "").strip()
        descricao = request.form.get("descricao", "").strip()
        id_professor = request.form.get("id_professor", "").strip()

        if not nome or not carga or not id_professor:
            erro = "Preencha nome, carga horária e professor responsável."
        else:
            try:
                horarios = ler_horarios_form()
                curso = Curso(
                    nome, int(carga), int(id_professor), descricao, horarios=horarios
                )
                if admin.cadastrar_curso(curso):
                    return redirect(
                        url_for("admin_cursos", sucesso="Curso cadastrado com sucesso!")
                    )
                erro = "Não foi possível cadastrar o curso."
            except ValueError as e:
                erro = str(e)

    return render_template(
        "cursos.html",
        admin=admin,
        cursos=admin.listar_cursos(),
        professores=admin.listar_professores(),
        dias_semana=DIAS_SEMANA,
        erro=erro,
        sucesso=sucesso,
    )


@app.route("/admin/cursos/editar/<int:id_curso>", methods=["GET", "POST"])
def editar_curso(id_curso):
    admin, bloqueio = exigir_perfil(Administrador)
    if bloqueio:
        return bloqueio

    curso = Curso.buscar_por_id(id_curso)
    if not curso:
        return redirect(url_for("admin_cursos", erro="Curso não encontrado."))

    erro = None
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        carga = request.form.get("carga_horaria", "").strip()
        descricao = request.form.get("descricao", "").strip()
        id_professor = request.form.get("id_professor", "").strip()

        try:
            horarios = ler_horarios_form()
            editado = Curso(
                nome,
                int(carga),
                int(id_professor),
                descricao,
                id_curso=id_curso,
                horarios=horarios,
            )
            if admin.atualizar_curso(editado):
                return redirect(
                    url_for("admin_cursos", sucesso="Curso atualizado com sucesso!")
                )
            erro = "Não foi possível atualizar o curso."
        except ValueError as e:
            erro = str(e)

    return render_template(
        "editar_curso.html",
        admin=admin,
        curso=curso,
        professores=admin.listar_professores(),
        dias_semana=DIAS_SEMANA,
        erro=erro,
    )


@app.route("/admin/cursos/excluir/<int:id_curso>", methods=["POST"])
def excluir_curso(id_curso):
    admin, bloqueio = exigir_perfil(Administrador)
    if bloqueio:
        return bloqueio

    if admin.remover_curso(id_curso):
        return redirect(url_for("admin_cursos", sucesso="Curso excluído com sucesso!"))
    return redirect(url_for("admin_cursos", erro="Não foi possível excluir o curso."))


@app.route("/admin/matriculas", methods=["GET", "POST"])
def admin_matriculas():
    admin, bloqueio = exigir_perfil(Administrador)
    if bloqueio:
        return bloqueio

    erro = request.args.get("erro")
    sucesso = request.args.get("sucesso")

    if request.method == "POST":
        id_aluno = request.form.get("id_aluno", type=int)
        id_curso = request.form.get("id_curso", type=int)

        if not id_aluno or not id_curso:
            erro = "Selecione um aluno e um curso."
        elif admin.matricular_aluno(id_aluno, id_curso):
            return redirect(
                url_for(
                    "admin_matriculas",
                    id_curso=id_curso,
                    sucesso="Aluno matriculado com sucesso!",
                )
            )
        else:
            erro = "Não foi possível matricular (matrícula duplicada ou choque de horários)."

    cursos = admin.listar_cursos()
    id_curso_sel = request.args.get("id_curso", type=int)
    if not id_curso_sel and cursos:
        id_curso_sel = cursos[0].id

    matriculados = admin.listar_alunos_do_curso(id_curso_sel) if id_curso_sel else []

    return render_template(
        "matriculas.html",
        admin=admin,
        alunos=admin.listar_alunos(),
        cursos=cursos,
        id_curso_sel=id_curso_sel,
        matriculados=matriculados,
        erro=erro,
        sucesso=sucesso,
    )


@app.route("/admin/matriculas/excluir/<int:id_aluno>/<int:id_curso>", methods=["POST"])
def cancelar_matricula(id_aluno, id_curso):
    admin, bloqueio = exigir_perfil(Administrador)
    if bloqueio:
        return bloqueio

    if admin.cancelar_matricula(id_aluno, id_curso):
        return redirect(
            url_for(
                "admin_matriculas",
                id_curso=id_curso,
                sucesso="Matrícula cancelada com sucesso!",
            )
        )
    return redirect(
        url_for(
            "admin_matriculas",
            id_curso=id_curso,
            erro="Não foi possível cancelar a matrícula.",
        )
    )


@app.route("/professor")
def painel_professor():
    prof, bloqueio = exigir_perfil(Professor)
    if bloqueio:
        return bloqueio

    return render_template(
        "professor.html",
        professor=prof,
        cursos=prof.listar_meus_cursos(),
        dias_semana=DIAS_SEMANA,
    )


@app.route("/professor/curso/<int:id_curso>", methods=["GET", "POST"])
def turma_professor(id_curso):
    prof, bloqueio = exigir_perfil(Professor)
    if bloqueio:
        return bloqueio

    alunos = prof.listar_alunos_do_curso(id_curso)
    if alunos is None:
        return "Acesso negado: você não é o professor responsável por este curso.", 403

    erro = request.args.get("erro")
    sucesso = request.args.get("sucesso")

    if request.method == "POST":
        id_aluno = request.form.get("id_aluno", type=int)
        try:
            nota = Nota(
                request.form.get("atividade_1"),
                request.form.get("atividade_2"),
                request.form.get("atividade_3"),
                request.form.get("trabalho_final"),
            )
            if prof.lancar_notas(id_aluno, id_curso, nota):
                return redirect(
                    url_for(
                        "turma_professor",
                        id_curso=id_curso,
                        sucesso="Notas salvas com sucesso!",
                    )
                )
            erro = "Não foi possível salvar as notas."
        except ValueError as e:
            erro = str(e)

    medias = [a["nota"].media for a in alunos if a["nota"].media is not None]
    resumo = {
        "total": len(alunos),
        "aprovados": sum(1 for a in alunos if a["nota"].situacao == "Aprovado"),
        "reprovados": sum(1 for a in alunos if a["nota"].situacao == "Reprovado"),
        "cursando": sum(1 for a in alunos if a["nota"].situacao == "Cursando"),
        "media_geral": round(sum(medias) / len(medias), 2) if medias else None,
    }

    return render_template(
        "professor_turma.html",
        professor=prof,
        curso=Curso.buscar_por_id(id_curso),
        alunos=alunos,
        resumo=resumo,
        erro=erro,
        sucesso=sucesso,
    )


@app.route("/aluno")
def painel_aluno():
    aluno, bloqueio = exigir_perfil(Aluno)
    if bloqueio:
        return bloqueio

    return render_template(
        "aluno.html",
        aluno=aluno,
        boletim=aluno.listar_meus_cursos(),
        dias_semana=DIAS_SEMANA,
    )


if __name__ == "__main__":
    if criar_tabelas() and popular_dados_iniciais():
        app.run(debug=True)
    else:
        print("Erro! Não foi possível inicializar o app!")
