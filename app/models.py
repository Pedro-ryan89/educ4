from abc import ABC, abstractmethod

import database as db


class Usuario(ABC):
    def __init__(self, id: int | None, nome: str, login: str, senha: str = ""):
        self.__id = id
        self.nome = nome
        self.login = login
        self.__senha = senha

    @property
    def id(self):
        return self.__id

    @property
    def senha(self):
        return self.__senha

    @property
    @abstractmethod
    def perfil(self) -> str:
        pass

    @abstractmethod
    def rota_inicial(self) -> str:
        pass

    @staticmethod
    def _instanciar(dados) -> "Usuario | None":
        if not dados:
            return None
        if dados["tipo_perfil"] == "admin":
            return Administrador(dados["id_usuario"], dados["nome"], dados["login"])
        if dados["tipo_perfil"] == "professor":
            return Professor(
                dados["id_usuario"],
                dados["nome"],
                dados["login"],
                id_professor=dados["id_professor"],
            )
        if dados["tipo_perfil"] == "aluno":
            return Aluno(
                dados["id_usuario"],
                dados["nome"],
                dados["login"],
                matricula=dados["matricula"],
                id_aluno=dados["id_aluno"],
            )
        return None

    @staticmethod
    def autenticar(login: str, senha: str) -> "Usuario | None":
        return Usuario._instanciar(db.autenticar_usuario(login, senha))

    @staticmethod
    def buscar_por_id(id_usuario: int) -> "Usuario | None":
        return Usuario._instanciar(db.buscar_usuario_por_id(id_usuario))

    def __str__(self) -> str:
        return f"ID: {self.__id} | Nome: {self.nome} | Login: {self.login} | Perfil: {self.perfil}"


class Administrador(Usuario):
    @property
    def perfil(self) -> str:
        return "admin"

    def rota_inicial(self) -> str:
        return "painel_admin"

    def cadastrar_usuario(self, usuario: Usuario):
        if isinstance(usuario, Aluno):
            return db.cadastrar_aluno(
                usuario.nome, usuario.login, usuario.senha, usuario.matricula
            )
        if isinstance(usuario, Professor):
            return db.cadastrar_professor(usuario.nome, usuario.login, usuario.senha)
        return db.cadastrar_admin(usuario.nome, usuario.login, usuario.senha)

    def atualizar_usuario(self, usuario: Usuario) -> bool:
        ok = db.atualizar_usuario(
            usuario.id, usuario.nome, usuario.login, usuario.senha
        )
        if ok and isinstance(usuario, Aluno):
            return db.atualizar_matricula_aluno(usuario.id, usuario.matricula)
        return ok

    def remover_usuario(self, id_usuario: int) -> bool:
        if id_usuario == self.id:
            return False
        return db.remover_usuario(id_usuario)

    def listar_alunos(self) -> list["Aluno"]:
        return [
            Aluno(
                usuario["id_usuario"],
                usuario["nome"],
                usuario["login"],
                matricula=usuario["matricula"],
                id_aluno=usuario["id_aluno"],
            )
            for usuario in db.listar_alunos()
        ]

    def listar_professores(self) -> list["Professor"]:
        return [
            Professor(
                usuario["id_usuario"],
                usuario["nome"],
                usuario["login"],
                id_professor=usuario["id_professor"],
            )
            for usuario in db.listar_professores()
        ]

    def listar_admins(self) -> list["Administrador"]:
        return [
            Administrador(usuario["id_usuario"], usuario["nome"], usuario["login"])
            for usuario in db.listar_admins()
        ]

    def cadastrar_curso(self, curso: "Curso"):
        id_curso = db.cadastrar_curso(
            curso.id_professor, curso.nome, curso.carga_horaria, curso.descricao
        )
        if id_curso:
            for dia, inicio, fim in curso.horarios:
                db.adicionar_horario_curso(id_curso, dia, inicio, fim)
        return id_curso

    def atualizar_curso(self, curso: "Curso") -> bool:
        ok = db.atualizar_curso(
            curso.id,
            curso.id_professor,
            curso.nome,
            curso.carga_horaria,
            curso.descricao,
        )
        if ok and curso.horarios:
            db.remover_horarios_curso(curso.id)
            for dia, inicio, fim in curso.horarios:
                db.adicionar_horario_curso(curso.id, dia, inicio, fim)
        return ok

    def remover_curso(self, id_curso: int) -> bool:
        return db.remover_curso(id_curso)

    def listar_cursos(self) -> list["Curso"]:
        return Curso.listar_todos()

    def matricular_aluno(self, id_aluno: int, id_curso: int) -> bool:
        horarios_novo = db.listar_horarios_curso(id_curso)
        horarios_aluno = db.listar_horarios_aluno(id_aluno)
        for atual in horarios_aluno:
            for novo in horarios_novo:
                if (
                    atual["dia_semana"] == novo["dia_semana"]
                    and atual["hora_inicio"] < novo["hora_fim"]
                    and novo["hora_inicio"] < atual["hora_fim"]
                ):
                    return False
        return db.matricular_aluno(id_aluno, id_curso)

    def cancelar_matricula(self, id_aluno: int, id_curso: int) -> bool:
        return db.cancelar_matricula(id_aluno, id_curso)

    def listar_alunos_do_curso(self, id_curso: int) -> list:
        return db.listar_alunos_do_curso(id_curso)


class Professor(Usuario):
    def __init__(
        self,
        id: int | None,
        nome: str,
        login: str,
        senha: str = "",
        id_professor: int | None = None,
    ):
        super().__init__(id, nome, login, senha)
        self.__id_professor = id_professor

    @property
    def id_professor(self):
        return self.__id_professor

    @property
    def perfil(self) -> str:
        return "professor"

    def rota_inicial(self) -> str:
        return "painel_professor"

    def listar_meus_cursos(self) -> list["Curso"]:
        return [
            Curso(
                c["nome_curso"],
                c["carga_horaria"],
                c["id_professor"],
                c["descricao"],
                id_curso=c["id_curso"],
                nome_professor=self.nome,
                horarios=db.listar_horarios_curso(c["id_curso"]),
            )
            for c in db.listar_cursos_por_professor(self.__id_professor)
        ]

    def listar_alunos_do_curso(self, id_curso: int) -> list | None:
        curso = db.buscar_curso_por_id(id_curso)
        if not curso or curso["id_professor"] != self.__id_professor:
            return None
        return [
            {
                "id_aluno": aluno["id_aluno"],
                "matricula": aluno["matricula"],
                "nome": aluno["nome_aluno"],
                "nota": Nota(
                    aluno["atividade_1"],
                    aluno["atividade_2"],
                    aluno["atividade_3"],
                    aluno["trabalho_final"],
                ),
            }
            for aluno in db.listar_alunos_do_curso(id_curso)
        ]

    def lancar_notas(self, id_aluno: int, id_curso: int, nota: "Nota") -> bool:
        curso = db.buscar_curso_por_id(id_curso)
        if not curso or curso["id_professor"] != self.__id_professor:
            return False
        return db.salvar_notas(
            id_aluno,
            id_curso,
            nota.atividade_1,
            nota.atividade_2,
            nota.atividade_3,
            nota.trabalho_final,
        )


class Aluno(Usuario):
    def __init__(
        self,
        id: int | None,
        nome: str,
        login: str,
        senha: str = "",
        matricula: str = "",
        id_aluno: int | None = None,
    ):
        super().__init__(id, nome, login, senha)
        self.__matricula = matricula
        self.__id_aluno = id_aluno

    @property
    def id_aluno(self):
        return self.__id_aluno

    @property
    def matricula(self):
        return self.__matricula

    @property
    def perfil(self) -> str:
        return "aluno"

    def rota_inicial(self) -> str:
        return "painel_aluno"

    def listar_meus_cursos(self) -> list:
        return [
            {
                "curso": Curso(
                    boletim["nome_curso"],
                    boletim["carga_horaria"],
                    0,
                    boletim["descricao"],
                    id_curso=boletim["id_curso"],
                    nome_professor=boletim["nome_professor"],
                    horarios=db.listar_horarios_curso(boletim["id_curso"]),
                ),
                "nota": Nota(
                    boletim["atividade_1"],
                    boletim["atividade_2"],
                    boletim["atividade_3"],
                    boletim["trabalho_final"],
                ),
            }
            for boletim in db.listar_boletim_aluno(self.__id_aluno)
        ]

    def __str__(self) -> str:
        return f"{super().__str__()} | Matrícula: {self.__matricula}"


class Nota:
    def __init__(
        self,
        atividade_1=None,
        atividade_2=None,
        atividade_3=None,
        trabalho_final=None,
    ):
        for n in (atividade_1, atividade_2, atividade_3, trabalho_final):
            if n not in (None, "") and not (0 <= float(n) <= 10):
                raise ValueError("As notas devem estar entre 0 e 10.")
        self.__atividade_1 = None if atividade_1 in (None, "") else float(atividade_1)
        self.__atividade_2 = None if atividade_2 in (None, "") else float(atividade_2)
        self.__atividade_3 = None if atividade_3 in (None, "") else float(atividade_3)
        self.__trabalho_final = (
            None if trabalho_final in (None, "") else float(trabalho_final)
        )

    @property
    def atividade_1(self):
        return self.__atividade_1

    @property
    def atividade_2(self):
        return self.__atividade_2

    @property
    def atividade_3(self):
        return self.__atividade_3

    @property
    def trabalho_final(self):
        return self.__trabalho_final

    @property
    def media(self):
        if None in (
            self.__atividade_1,
            self.__atividade_2,
            self.__atividade_3,
            self.__trabalho_final,
        ):
            return None
        return round(
            (
                self.__atividade_1
                + self.__atividade_2
                + self.__atividade_3
                + (self.__trabalho_final * 2)
            )
            / 5,
            2,
        )

    @property
    def situacao(self) -> str:
        if self.media is None:
            return "Cursando"
        return "Aprovado" if self.media >= 7.0 else "Reprovado"

    def __str__(self) -> str:
        return (
            f"A1: {self.__atividade_1} | A2: {self.__atividade_2} | "
            f"A3: {self.__atividade_3} | TF: {self.__trabalho_final} | "
            f"Média: {self.media} ({self.situacao})"
        )


class Curso:
    def __init__(
        self,
        nome: str,
        carga_horaria: int,
        id_professor: int,
        descricao: str = "",
        id_curso: int | None = None,
        nome_professor: str = "",
        horarios: list | None = None,
    ):
        if int(carga_horaria) <= 0:
            raise ValueError("Carga horária deve ser maior que zero.")
        self.__id = id_curso
        self.__nome = nome
        self.__carga_horaria = int(carga_horaria)
        self.__id_professor = id_professor
        self.__descricao = descricao or ""
        self.__nome_professor = nome_professor
        self.__horarios = horarios or []

    @property
    def id(self):
        return self.__id

    @property
    def nome(self):
        return self.__nome

    @property
    def carga_horaria(self):
        return self.__carga_horaria

    @property
    def id_professor(self):
        return self.__id_professor

    @property
    def descricao(self):
        return self.__descricao

    @property
    def nome_professor(self):
        return self.__nome_professor

    @property
    def horarios(self):
        return self.__horarios

    @staticmethod
    def listar_todos() -> list["Curso"]:
        return [
            Curso(
                curso["nome_curso"],
                curso["carga_horaria"],
                curso["id_professor"],
                curso["descricao"],
                id_curso=curso["id_curso"],
                nome_professor=curso["nome_professor"],
                horarios=db.listar_horarios_curso(curso["id_curso"]),
            )
            for curso in db.listar_cursos()
        ]

    @staticmethod
    def buscar_por_id(id_curso: int) -> "Curso | None":
        curso = db.buscar_curso_por_id(id_curso)
        if not curso:
            return None

        return Curso(
            curso["nome_curso"],
            curso["carga_horaria"],
            curso["id_professor"],
            curso["descricao"],
            id_curso=curso["id_curso"],
            nome_professor=curso["nome_professor"],
            horarios=db.listar_horarios_curso(curso["id_curso"]),
        )

    def __str__(self) -> str:
        return f"ID: {self.__id} | Curso: {self.__nome} ({self.__carga_horaria}h) | Professor: {self.__nome_professor}"


if __name__ == "__main__":
    admin = Administrador(1, "Admin", "admin@educ4.com")
    prof = Professor(2, "Carlos", "carlos@prof.educ4.com", id_professor=1)
    aluno = Aluno(
        3, "Pedro Ryan", "pedro@aluno.educ4.com", matricula="2026111001", id_aluno=1
    )
    nota = Nota(6.0, 6.0, 6.0, 9.0)

    for usuario in (admin, prof, aluno):
        print(f"{usuario} -> {usuario.rota_inicial()}")
    print(nota)
