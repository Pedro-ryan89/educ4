import sqlite3
from sqlite3 import Connection, Error


class BD:
    @staticmethod
    def conectar() -> Connection | None:
        """
        Inicia e retorna uma conexão com o Banco de dados SqLite.
        """

        try:
            conexao = sqlite3.connect("educ4_data_base.db")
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
        if not conexao:
            return False
        try:
            cursor = conexao.cursor()
            cursor.execute(query, params)
            conexao.commit()  # salvando de forma definitiva no BD
            return True
        except Error as e:
            print(f"Erro na consulta: {e}")
            return False
        finally:
            if conexao:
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


if __name__ == "__main__":
    if criar_tabelas():
        BD.listar_tabelas()

        if popular_dados_iniciais():
            print("Dados iniciais (perfis e admin) verificados com sucesso!")
        else:
            print("Erro ao inserir os dados iniciais.")
    else:
        print("Erro ao criar tabelas.")
