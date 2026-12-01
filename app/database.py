import os
import sqlite3
from sqlite3 import Connection, Error

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "educ4_data_base.db",
)


class BD:
    @staticmethod
    def conectar() -> Connection | None:
        """
        Inicia e retorna uma conexão com o Banco de dados SqLite.
        """

        try:
            conexao = sqlite3.connect(DB_PATH)
            conexao.execute("PRAGMA foreign_keys = ON")
            conexao.row_factory = sqlite3.Row  # bascimente faz o retorno nao ser mais uma tupla cega, se tornando um objeto que permite acessar as colunas pelo nome
            return conexao
        except Error as e:
            print(e)
            return None

    @staticmethod
    def criar_tabelas(queries: list[str]) -> bool:
        """
        Recebe uma lista de queries que são executadas para a criação das tabelas.
        """

        for query in queries:
            if not BD.executar_cud(query):
                return False
        return True

    @staticmethod
    def listar_tabelas() -> list[str]:
        """
        Lista o nome de todas as tabelas existentes no banco sqLite.
        """

        query = """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%';
        """
        linhas = BD.consultar_todos_registros(query)
        nomes_tabelas = [linha["name"] for linha in linhas]
        print(f"Tabelas encontradas: {nomes_tabelas}\n")
        return nomes_tabelas

    @staticmethod
    def consultar_um_registro(query: str, params: tuple = ()):
        """
        Retorna apenas um valor a partir da query e parametros inseridos.
        """

        conexao = BD.conectar()
        if not conexao:
            return None
        try:
            cursor = conexao.cursor()
            cursor.execute(query, params)
            return cursor.fetchone()  # vai pegar o primeiro registro encontrado ou retorna None se nao achar nada na hora
        except Error as e:
            print(f"Erro na consulta: {e}")
            return None
        finally:
            if conexao:
                conexao.close()  # garantia de que a conexão vai fechar se der algum erro na hora

    @staticmethod
    def consultar_todos_registros(query: str, params: tuple = ()) -> list:
        """
        Retorna uma lista de valores a partir da query e parametros inseridos.
        """

        conexao = BD.conectar()
        if not conexao:
            return []
        try:
            cursor = conexao.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()  # devolve uma lista com todas as linhas da tabela
        except Error as e:
            print(f"Erro na consulta: {e}")
            return []
        finally:
            if conexao:
                conexao.close()

    @staticmethod
    # faz o CREATE,UPDATE e o DELETE
    def executar_cud(query: str, params: tuple = ()) -> bool:
        """
        Permite realizar queries de:
            - Criação (CREATE)
            - Atualização (UPDATE)
            - Deleção (DELETE)
        """

        conexao = BD.conectar()
        if conexao is None:
            return False
        try:
            cursor = conexao.cursor()
            cursor.execute(query, params)
            conexao.commit()  # salvando de forma definitiva no BD
            return True
        except Error as e:
            conexao.rollback()
            print(f"Erro na consulta: {e}")
            return False
        finally:
            conexao.close()

    @staticmethod
    def executar_insert(query: str, params: tuple = ()) -> int | None:
        """
        Executa uma query INSERT e retorna o ID (lastrowid) gerado.
        Retorna None em caso de erro.
        """

        conexao = BD.conectar()
        if conexao is None:
            return None
        try:
            cursor = conexao.cursor()
            cursor.execute(query, params)
            conexao.commit()
            return cursor.lastrowid
        except Error as e:
            conexao.rollback()
            print(f"Erro na inserção: {e}")
            return None
        finally:
            conexao.close()


def criar_tabelas() -> bool:
    """
    Criar todas as tabelas necessárias para o sistema funcionar adequadamente.
    """

    return BD.criar_tabelas(
        queries=[
            """
            CREATE TABLE IF NOT EXISTS perfil (
                id_perfil INTEGER PRIMARY KEY,
                tipo_perfil VARCHAR(100) UNIQUE NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id_usuario INTEGER PRIMARY KEY,
                id_perfil INTEGER NOT NULL,
                nome TEXT NOT NULL,
                login VARCHAR(100) UNIQUE NOT NULL,
                senha TEXT NOT NULL,

                FOREIGN KEY (id_perfil)
                REFERENCES perfil(id_perfil)
                ON UPDATE CASCADE
                ON DELETE RESTRICT
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS alunos (
                id_aluno INTEGER PRIMARY KEY,
                matricula TEXT NOT NULL UNIQUE,
                id_usuario INTEGER NOT NULL UNIQUE,

                FOREIGN KEY (id_usuario)
                REFERENCES usuarios(id_usuario)
                ON UPDATE CASCADE
                ON DELETE CASCADE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS professores (
                id_professor INTEGER PRIMARY KEY,
                id_usuario INTEGER NOT NULL UNIQUE,

                FOREIGN KEY (id_usuario)
                REFERENCES usuarios(id_usuario)
                ON UPDATE CASCADE
                ON DELETE CASCADE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS cursos (
                id_curso INTEGER PRIMARY KEY,
                id_professor INTEGER NOT NULL,
                nome_curso TEXT NOT NULL,
                carga_horaria INTEGER NOT NULL CHECK(carga_horaria > 0),
                descricao TEXT,

                FOREIGN KEY (id_professor)
                REFERENCES professores(id_professor)
                ON UPDATE CASCADE
                ON DELETE RESTRICT
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS horarios_curso (
                id_horario INTEGER PRIMARY KEY AUTOINCREMENT,
                id_curso INTEGER NOT NULL,
                dia_semana INTEGER NOT NULL,
                hora_inicio TEXT NOT NULL,
                hora_fim TEXT NOT NULL,

                CHECK (dia_semana BETWEEN 1 AND 7),
                CHECK (hora_fim > hora_inicio),

                FOREIGN KEY (id_curso)
                REFERENCES cursos(id_curso)
                ON UPDATE CASCADE
                ON DELETE CASCADE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS matriculas (
                id_aluno INTEGER NOT NULL,
                id_curso INTEGER NOT NULL,

                PRIMARY KEY(id_aluno, id_curso),

                FOREIGN KEY (id_aluno)
                REFERENCES alunos(id_aluno)
                ON UPDATE CASCADE
                ON DELETE CASCADE,

                FOREIGN KEY (id_curso)
                REFERENCES cursos(id_curso)
                ON UPDATE CASCADE
                ON DELETE CASCADE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS notas (
                id_aluno INTEGER NOT NULL,
                id_curso INTEGER NOT NULL,
                atividade_1 DECIMAL CHECK (atividade_1 BETWEEN 0 AND 10),
                atividade_2 DECIMAL CHECK (atividade_2 BETWEEN 0 AND 10),
                atividade_3 DECIMAL CHECK (atividade_3 BETWEEN 0 AND 10),
                trabalho_final DECIMAL CHECK (trabalho_final BETWEEN 0 AND 10),

                PRIMARY KEY(id_aluno, id_curso),

                FOREIGN KEY (id_aluno, id_curso)
                REFERENCES matriculas(id_aluno, id_curso)
                ON UPDATE CASCADE
                ON DELETE CASCADE
            )
            """,
        ]
    )


def popular_dados_iniciais() -> bool:
    """
    Insere os perfis básicos e o usuário admin inicial caso não existam.
    """

    inserir_perfil_admin = BD.executar_cud(
        "INSERT OR IGNORE INTO perfil (id_perfil, tipo_perfil) VALUES (1, 'admin')"
    )
    inserir_perfil_professor = BD.executar_cud(
        "INSERT OR IGNORE INTO perfil (id_perfil, tipo_perfil) VALUES (2, 'professor')"
    )
    inserir_perfil_aluno = BD.executar_cud(
        "INSERT OR IGNORE INTO perfil (id_perfil, tipo_perfil) VALUES (3, 'aluno')"
    )
    inserir_admin = BD.executar_cud(
        """
        INSERT OR IGNORE INTO usuarios (id_usuario, id_perfil, nome, login, senha)
        VALUES (1, 1, 'admin_sistema', 'admin@educ4.com', 'admin')
        """
    )

    return (
        inserir_perfil_admin
        and inserir_perfil_professor
        and inserir_perfil_aluno
        and inserir_admin
    )


def autenticar_usuario(login: str, senha: str):
    """
    Autentica um usuário por login e senha, retornando seus dados básicos,
    o tipo de perfil e os IDs especializados (id_aluno/matricula ou id_professor).
    """

    query = """
        SELECT
            u.id_usuario,
            u.nome,
            u.login,
            p.tipo_perfil,
            a.id_aluno,
            a.matricula,
            pr.id_professor
        FROM usuarios u
        JOIN perfil p ON u.id_perfil = p.id_perfil
        LEFT JOIN alunos a ON a.id_usuario = u.id_usuario
        LEFT JOIN professores pr ON pr.id_usuario = u.id_usuario
        WHERE u.login = ? AND u.senha = ?
    """
    return BD.consultar_um_registro(query, (login, senha))


def cadastrar_admin(nome: str, login: str, senha: str) -> int | None:
    """
    Cadastra um usuário administrativo (id_perfil = 1) e retorna id_usuario.
    """

    query = """
        INSERT INTO usuarios (id_perfil, nome, login, senha)
        VALUES (1, ?, ?, ?)
    """
    return BD.executar_insert(query, (nome, login, senha))


def cadastrar_professor(nome: str, login: str, senha: str) -> int | None:
    """
    Cadastra um professor em usuarios (id_perfil = 2) e professores na mesma
    transação. Retorna id_professor ou None em caso de erro.
    """

    conexao = BD.conectar()
    if conexao is None:
        return None
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "INSERT INTO usuarios (id_perfil, nome, login, senha) VALUES (2, ?, ?, ?)",
            (nome, login, senha),
        )
        id_usuario = cursor.lastrowid
        cursor.execute(
            "INSERT INTO professores (id_usuario) VALUES (?)",
            (id_usuario,),
        )
        id_professor = cursor.lastrowid
        conexao.commit()
        return id_professor
    except Error as e:
        conexao.rollback()
        print(f"Erro ao cadastrar professor: {e}")
        return None
    finally:
        conexao.close()


def cadastrar_aluno(nome: str, login: str, senha: str, matricula: str) -> int | None:
    """
    Cadastra um aluno em usuarios (id_perfil = 3) e alunos na mesma transação.
    Retorna id_aluno ou None em caso de erro.
    """

    conexao = BD.conectar()
    if conexao is None:
        return None
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "INSERT INTO usuarios (id_perfil, nome, login, senha) VALUES (3, ?, ?, ?)",
            (nome, login, senha),
        )
        id_usuario = cursor.lastrowid
        cursor.execute(
            "INSERT INTO alunos (matricula, id_usuario) VALUES (?, ?)",
            (matricula, id_usuario),
        )
        id_aluno = cursor.lastrowid
        conexao.commit()
        return id_aluno
    except Error as e:
        conexao.rollback()
        print(f"Erro ao cadastrar aluno: {e}")
        return None
    finally:
        conexao.close()


def listar_alunos() -> list:
    """
    Retorna todos os alunos cadastrados ordenados por nome.
    """

    query = """
        SELECT a.id_aluno, a.matricula, u.id_usuario, u.nome, u.login
        FROM alunos a
        JOIN usuarios u ON a.id_usuario = u.id_usuario
        ORDER BY u.nome
    """
    return BD.consultar_todos_registros(query)


def listar_professores() -> list:
    """
    Retorna todos os professores cadastrados ordenados por nome.
    """

    query = """
        SELECT pr.id_professor, u.id_usuario, u.nome, u.login
        FROM professores pr
        JOIN usuarios u ON pr.id_usuario = u.id_usuario
        ORDER BY u.nome
    """
    return BD.consultar_todos_registros(query)


def listar_admins() -> list:
    """
    Retorna todos os usuários administrativos ordenados por nome.
    """

    query = """
        SELECT u.id_usuario, u.nome, u.login
        FROM usuarios u
        WHERE u.id_perfil = 1
        ORDER BY u.nome
    """
    return BD.consultar_todos_registros(query)


def buscar_usuario_por_id(id_usuario: int):
    """
    Busca um usuário por id_usuario já trazendo seu perfil e IDs especializados
    (id_aluno/matricula ou id_professor).
    """

    query = """
        SELECT
            u.id_usuario,
            u.nome,
            u.login,
            p.tipo_perfil,
            a.id_aluno,
            a.matricula,
            pr.id_professor
        FROM usuarios u
        JOIN perfil p ON u.id_perfil = p.id_perfil
        LEFT JOIN alunos a ON a.id_usuario = u.id_usuario
        LEFT JOIN professores pr ON pr.id_usuario = u.id_usuario
        WHERE u.id_usuario = ?
    """
    return BD.consultar_um_registro(query, (id_usuario,))


def atualizar_usuario(id_usuario: int, nome: str, login: str, senha: str = "") -> bool:
    """
    Atualiza nome, login e (se informada) senha de um usuário de qualquer perfil.
    """

    if senha:
        query = (
            "UPDATE usuarios SET nome = ?, login = ?, senha = ? WHERE id_usuario = ?"
        )
        return BD.executar_cud(query, (nome, login, senha, id_usuario))

    query = "UPDATE usuarios SET nome = ?, login = ? WHERE id_usuario = ?"
    return BD.executar_cud(query, (nome, login, id_usuario))


def atualizar_matricula_aluno(id_usuario: int, matricula: str) -> bool:
    """
    Atualiza o código de matrícula de um aluno a partir do seu id_usuario.
    """

    query = "UPDATE alunos SET matricula = ? WHERE id_usuario = ?"
    return BD.executar_cud(query, (matricula, id_usuario))


def remover_usuario(id_usuario: int) -> bool:
    """
    Remove um usuário (admin, professor ou aluno) a partir da tabela usuarios.
    - Para aluno: ON DELETE CASCADE remove alunos, matriculas e notas.
    - Para professor com cursos vinculados: ON DELETE RESTRICT bloqueia (retorna False).
    """

    query = "DELETE FROM usuarios WHERE id_usuario = ?"
    return BD.executar_cud(query, (id_usuario,))


def cadastrar_curso(
    id_professor: int, nome_curso: str, carga_horaria: int, descricao: str = ""
) -> int | None:
    """
    Cadastra um curso vinculado a um único professor responsável e retorna id_curso.
    """

    query = """
        INSERT INTO cursos (id_professor, nome_curso, carga_horaria, descricao)
        VALUES (?, ?, ?, ?)
    """
    return BD.executar_insert(
        query, (id_professor, nome_curso, carga_horaria, descricao)
    )


def adicionar_horario_curso(
    id_curso: int, dia_semana: int, hora_inicio: str, hora_fim: str
) -> int | None:
    """
    Adiciona um horário (dia_semana 1..7, hora_inicio e hora_fim em 'HH:MM') a um curso.
    Retorna id_horario ou None em caso de erro.
    """

    query = """
        INSERT INTO horarios_curso (id_curso, dia_semana, hora_inicio, hora_fim)
        VALUES (?, ?, ?, ?)
    """
    return BD.executar_insert(query, (id_curso, dia_semana, hora_inicio, hora_fim))


def listar_cursos() -> list:
    """
    Lista todos os cursos cadastrados com o nome do professor responsável.
    """

    query = """
        SELECT
            c.id_curso,
            c.nome_curso,
            c.carga_horaria,
            c.descricao,
            c.id_professor,
            u.nome AS nome_professor
        FROM cursos c
        JOIN professores pr ON c.id_professor = pr.id_professor
        JOIN usuarios u ON pr.id_usuario = u.id_usuario
        ORDER BY c.nome_curso
    """
    return BD.consultar_todos_registros(query)


def listar_cursos_por_professor(id_professor: int) -> list:
    """
    Lista apenas os cursos sob responsabilidade de um professor específico (HU5).
    """

    query = """
        SELECT id_curso, id_professor, nome_curso, carga_horaria, descricao
        FROM cursos
        WHERE id_professor = ?
        ORDER BY nome_curso
    """
    return BD.consultar_todos_registros(query, (id_professor,))


def buscar_curso_por_id(id_curso: int):
    """
    Busca os dados de um curso específico pelo id_curso, incluindo o nome do professor.
    """

    query = """
        SELECT
            c.id_curso,
            c.id_professor,
            c.nome_curso,
            c.carga_horaria,
            c.descricao,
            u.nome AS nome_professor
        FROM cursos c
        JOIN professores pr ON c.id_professor = pr.id_professor
        JOIN usuarios u ON pr.id_usuario = u.id_usuario
        WHERE c.id_curso = ?
    """
    return BD.consultar_um_registro(query, (id_curso,))


def listar_horarios_curso(id_curso: int) -> list:
    """
    Lista todos os horários cadastrados para um curso específico.
    """

    query = """
        SELECT id_horario, id_curso, dia_semana, hora_inicio, hora_fim
        FROM horarios_curso
        WHERE id_curso = ?
        ORDER BY dia_semana, hora_inicio
    """
    return BD.consultar_todos_registros(query, (id_curso,))


def atualizar_curso(
    id_curso: int,
    id_professor: int,
    nome_curso: str,
    carga_horaria: int,
    descricao: str = "",
) -> bool:
    """
    Atualiza os dados e/ou o professor responsável de um curso existente.
    """

    query = """
        UPDATE cursos
        SET id_professor = ?, nome_curso = ?, carga_horaria = ?, descricao = ?
        WHERE id_curso = ?
    """
    return BD.executar_cud(
        query, (id_professor, nome_curso, carga_horaria, descricao, id_curso)
    )


def remover_horarios_curso(id_curso: int) -> bool:
    """
    Remove todos os horários vinculados a um curso (útil ao atualizar a grade).
    """

    query = "DELETE FROM horarios_curso WHERE id_curso = ?"
    return BD.executar_cud(query, (id_curso,))


def remover_curso(id_curso: int) -> bool:
    """
    Remove um curso do sistema (ON DELETE CASCADE apaga horários, matrículas e notas).
    """

    query = "DELETE FROM cursos WHERE id_curso = ?"
    return BD.executar_cud(query, (id_curso,))


def listar_horarios_aluno(id_aluno: int) -> list:
    """
    Lista todos os horários dos cursos em que o aluno já está matriculado.
    Serve para exibir a grade do aluno (HU4) e validar choque de horários (HU12).
    """

    query = """
        SELECT c.id_curso, c.nome_curso, h.dia_semana, h.hora_inicio, h.hora_fim
        FROM matriculas m
        JOIN cursos c ON c.id_curso = m.id_curso
        JOIN horarios_curso h ON h.id_curso = c.id_curso
        WHERE m.id_aluno = ?
        ORDER BY h.dia_semana, h.hora_inicio
    """
    return BD.consultar_todos_registros(query, (id_aluno,))


def matricular_aluno(id_aluno: int, id_curso: int) -> bool:
    """
    Realiza a matrícula de um aluno em um curso.
    A chave primária composta (id_aluno, id_curso) impede matrícula duplicada.
    """

    query = "INSERT INTO matriculas (id_aluno, id_curso) VALUES (?, ?)"
    return BD.executar_cud(query, (id_aluno, id_curso))


def cancelar_matricula(id_aluno: int, id_curso: int) -> bool:
    """
    Remove a matrícula de um aluno em um curso (ON DELETE CASCADE remove as notas).
    """

    query = "DELETE FROM matriculas WHERE id_aluno = ? AND id_curso = ?"
    return BD.executar_cud(query, (id_aluno, id_curso))


def listar_alunos_do_curso(id_curso: int) -> list:
    """
    Lista os alunos matriculados em um curso junto com suas 4 notas (LEFT JOIN).
    Atende ao Administrativo (HU12) e ao Professor (HU6 e HU8).
    """

    query = """
        SELECT
            a.id_aluno,
            a.matricula,
            u.id_usuario,
            u.nome AS nome_aluno,
            u.login AS login_aluno,
            n.atividade_1,
            n.atividade_2,
            n.atividade_3,
            n.trabalho_final
        FROM matriculas m
        JOIN alunos a ON a.id_aluno = m.id_aluno
        JOIN usuarios u ON u.id_usuario = a.id_usuario
        LEFT JOIN notas n ON n.id_aluno = m.id_aluno AND n.id_curso = m.id_curso
        WHERE m.id_curso = ?
        ORDER BY u.nome
    """
    return BD.consultar_todos_registros(query, (id_curso,))


def salvar_notas(
    id_aluno: int,
    id_curso: int,
    atividade_1: float | None,
    atividade_2: float | None,
    atividade_3: float | None,
    trabalho_final: float | None,
) -> bool:
    """
    Cadastra ou altera as 4 notas de um aluno matriculado em um curso (HU7).
    Aceita None para avaliações ainda não lançadas; CHECK (0..10) valida os valores.
    """

    query = """
        INSERT OR REPLACE INTO notas
            (id_aluno, id_curso, atividade_1, atividade_2, atividade_3, trabalho_final)
        VALUES (?, ?, ?, ?, ?, ?)
    """
    return BD.executar_cud(
        query,
        (id_aluno, id_curso, atividade_1, atividade_2, atividade_3, trabalho_final),
    )


def listar_boletim_aluno(id_aluno: int) -> list:
    """
    Lista os cursos em que o aluno está matriculado com dados do curso,
    professor responsável e suas 4 notas (HU2, HU3 e HU4).
    """

    query = """
        SELECT
            c.id_curso,
            c.nome_curso,
            c.descricao,
            c.carga_horaria,
            u_prof.nome AS nome_professor,
            u_prof.login AS login_professor,
            n.atividade_1,
            n.atividade_2,
            n.atividade_3,
            n.trabalho_final
        FROM matriculas m
        JOIN cursos c ON c.id_curso = m.id_curso
        JOIN professores pr ON pr.id_professor = c.id_professor
        JOIN usuarios u_prof ON u_prof.id_usuario = pr.id_usuario
        LEFT JOIN notas n ON n.id_aluno = m.id_aluno AND n.id_curso = m.id_curso
        WHERE m.id_aluno = ?
        ORDER BY c.nome_curso
    """
    return BD.consultar_todos_registros(query, (id_aluno,))


if __name__ == "__main__":
    if criar_tabelas():
        BD.listar_tabelas()

        if popular_dados_iniciais():
            print("Dados iniciais (perfis e admin) verificados com sucesso!")
        else:
            print("Erro ao inserir os dados iniciais.")
    else:
        print("Erro ao criar tabelas.")
