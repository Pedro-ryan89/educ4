import os
import sqlite3
import sys

# Adiciona a raiz do projeto ao path para importar app.database
RAIZ_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ_PROJETO)

import app.database as db

DIRETORIO_TESTES = os.path.dirname(os.path.abspath(__file__))
BANCO_TESTE = os.path.join(DIRETORIO_TESTES, "teste_educ4.db")


def preparar_banco_teste() -> None:
    """Recria o banco de teste zerado e aponta app.database para ele."""
    if os.path.exists(BANCO_TESTE):
        os.remove(BANCO_TESTE)

    db.DB_PATH = BANCO_TESTE
    assert db.criar_tabelas(), "Falha ao criar tabelas no banco de teste."


def inserir_dados_teste(cursor: sqlite3.Cursor) -> None:
    """Seção 5: popula o banco de teste com dados em ordem de chave estrangeira."""
    cursor.execute(
        """
        INSERT INTO perfil (id_perfil, tipo_perfil) VALUES
            (1, 'admin'),
            (2, 'professor'),
            (3, 'aluno')
        """
    )

    cursor.execute(
        """
        INSERT INTO usuarios (id_usuario, id_perfil, nome, login, senha) VALUES
            (1, 1, 'admin_sistema', 'admin@educ4.com', 'admin'),
            (2, 2, 'Carlos Mendes', 'carlos@prof.educ4.com', 'prof123'),
            (3, 2, 'Marina Souza', 'marina@prof.educ4.com', 'prof456'),
            (4, 3, 'Pedro Ryan', 'pedro@aluno.educ4.com', 'aluno123'),
            (5, 3, 'Ana Clara', 'ana@aluno.educ4.com', 'aluno456'),
            (6, 3, 'Lucas Lima', 'lucas@aluno.educ4.com', 'aluno789')
        """
    )

    cursor.execute(
        """
        INSERT INTO professores (id_professor, id_usuario) VALUES
            (1, 2),
            (2, 3)
        """
    )

    cursor.execute(
        """
        INSERT INTO alunos (id_aluno, matricula, id_usuario) VALUES
            (1, '2026111001', 4),
            (2, '2026111002', 5),
            (3, '2026111003', 6)
        """
    )

    cursor.execute(
        """
        INSERT INTO cursos (id_curso, id_professor, nome_curso, carga_horaria, descricao) VALUES
            (1, 1, 'Banco de Dados', 60, 'Modelagem relacional, SQL e normalização.'),
            (2, 2, 'Programação Web', 80, 'Desenvolvimento de aplicações web com Python e Flask.')
        """
    )

    cursor.execute(
        """
        INSERT INTO horarios_curso (id_curso, dia_semana, hora_inicio, hora_fim) VALUES
            (1, 2, '19:00', '21:00'),
            (2, 4, '19:00', '21:30')
        """
    )

    cursor.execute(
        """
        INSERT INTO matriculas (id_aluno, id_curso) VALUES
            (1, 1),
            (1, 2),
            (2, 1),
            (3, 2)
        """
    )

    cursor.execute(
        """
        INSERT INTO notas (id_aluno, id_curso, atividade_1, atividade_2, atividade_3, trabalho_final) VALUES
            (1, 1, 8.0, 7.5, 9.0, 8.5),
            (2, 1, 5.0, 4.5, 6.0, 5.5),
            (1, 2, 8.5, 9.0, NULL, NULL)
        """
    )


def testar_inserts_sistema(cursor: sqlite3.Cursor) -> tuple[int, int, int]:
    """Seção 6.1: testa criação de credenciais, cadastros, matrícula e lançamento de notas."""
    cursor.execute(
        """
        INSERT INTO usuarios (id_perfil, nome, login, senha)
        VALUES (1, 'Administrador Auxiliar', 'auxiliar@educ4.com', 'admin456')
        """
    )

    cursor.execute(
        """
        INSERT INTO usuarios (id_perfil, nome, login, senha)
        VALUES (2, 'Rafael Costa', 'rafael@prof.educ4.com', 'senha123')
        """
    )
    id_user_prof = cursor.lastrowid
    cursor.execute("INSERT INTO professores (id_usuario) VALUES (?)", (id_user_prof,))
    id_prof_extra = cursor.lastrowid

    cursor.execute(
        """
        INSERT INTO usuarios (id_perfil, nome, login, senha)
        VALUES (3, 'Juliana Alves', 'juliana@aluno.educ4.com', 'senha456')
        """
    )
    id_user_aluno = cursor.lastrowid
    cursor.execute(
        "INSERT INTO alunos (matricula, id_usuario) VALUES ('2026111004', ?)",
        (id_user_aluno,),
    )
    id_aluno_extra = cursor.lastrowid

    cursor.execute(
        """
        INSERT INTO cursos (id_professor, nome_curso, carga_horaria, descricao)
        VALUES (1, 'Engenharia de Software', 60, 'Requisitos, arquitetura e testes de software.')
        """
    )
    id_curso_extra = cursor.lastrowid

    cursor.execute(
        """
        INSERT INTO horarios_curso (id_curso, dia_semana, hora_inicio, hora_fim)
        VALUES (?, 5, '19:00', '21:00')
        """,
        (id_curso_extra,),
    )

    cursor.execute(
        "INSERT INTO matriculas (id_aluno, id_curso) VALUES (?, ?)",
        (id_aluno_extra, id_curso_extra),
    )

    cursor.execute(
        """
        INSERT INTO notas (id_aluno, id_curso, atividade_1, atividade_2, atividade_3, trabalho_final)
        VALUES (3, 2, 7.0, 8.0, 7.5, 8.0)
        """
    )

    return id_user_prof, id_user_aluno, id_curso_extra


def testar_selects_sistema(cursor: sqlite3.Cursor) -> None:
    """Seção 6.2: testa consultas de alunos por curso, notas, médias e situação final."""
    alunos_bd = cursor.execute(
        """
        SELECT c.nome_curso, a.id_aluno, a.matricula, u.nome AS nome_aluno
        FROM matriculas m
        JOIN alunos a ON a.id_aluno = m.id_aluno
        JOIN usuarios u ON u.id_usuario = a.id_usuario
        JOIN cursos c ON c.id_curso = m.id_curso
        WHERE m.id_curso = 1
        ORDER BY u.nome
        """
    ).fetchall()
    assert len(alunos_bd) == 2

    relatorio = cursor.execute(
        """
        SELECT
            u.nome AS aluno,
            a.matricula,
            c.nome_curso AS curso,
            n.atividade_1,
            n.atividade_2,
            n.atividade_3,
            n.trabalho_final,
            CASE
                WHEN n.atividade_1 IS NOT NULL
                 AND n.atividade_2 IS NOT NULL
                 AND n.atividade_3 IS NOT NULL
                 AND n.trabalho_final IS NOT NULL
                THEN ROUND(
                    (n.atividade_1 + n.atividade_2 + n.atividade_3 + n.trabalho_final * 2.0) / 5.0,
                    2
                )
                ELSE NULL
            END AS media_final,
            CASE
                WHEN n.atividade_1 IS NULL
                  OR n.atividade_2 IS NULL
                  OR n.atividade_3 IS NULL
                  OR n.trabalho_final IS NULL
                THEN 'Cursando'
                WHEN (n.atividade_1 + n.atividade_2 + n.atividade_3 + n.trabalho_final * 2.0) / 5.0 >= 7.0
                THEN 'Aprovado'
                ELSE 'Reprovado'
            END AS situacao
        FROM matriculas m
        JOIN alunos a ON a.id_aluno = m.id_aluno
        JOIN usuarios u ON u.id_usuario = a.id_usuario
        JOIN cursos c ON c.id_curso = m.id_curso
        LEFT JOIN notas n ON n.id_aluno = m.id_aluno AND n.id_curso = m.id_curso
        ORDER BY c.nome_curso, u.nome
        """
    ).fetchall()

    situacoes = {(row["aluno"], row["curso"]): (row["media_final"], row["situacao"]) for row in relatorio}
    assert situacoes[("Pedro Ryan", "Banco de Dados")] == (8.3, "Aprovado")
    assert situacoes[("Ana Clara", "Banco de Dados")] == (5.3, "Reprovado")
    assert situacoes[("Pedro Ryan", "Programação Web")] == (None, "Cursando")
    assert situacoes[("Lucas Lima", "Programação Web")] == (7.7, "Aprovado")

    for row in relatorio:
        print(
            f"  -> {row['curso']} | {row['aluno']} ({row['matricula']}) | "
            f"Média: {row['media_final']} | Situação: {row['situacao']}"
        )


def testar_updates_sistema(cursor: sqlite3.Cursor) -> None:
    """Seção 6.3: testa edição de cadastros e alteração de notas."""
    cursor.execute(
        """
        UPDATE usuarios
        SET nome = 'Lucas Lima Oliveira', login = 'lucas.oliveira@aluno.educ4.com', senha = 'nova_senha'
        WHERE id_usuario = 6
        """
    )
    cursor.execute(
        "UPDATE alunos SET matricula = '2026111099' WHERE id_usuario = 6"
    )
    cursor.execute(
        """
        UPDATE cursos
        SET carga_horaria = 80, descricao = 'Desenvolvimento web com Python, Flask e SQLite.'
        WHERE id_curso = 2
        """
    )
    cursor.execute(
        """
        UPDATE notas
        SET atividade_3 = 8.5, trabalho_final = 9.0
        WHERE id_aluno = 3 AND id_curso = 2
        """
    )

    nota_atualizada = cursor.execute(
        "SELECT atividade_3, trabalho_final FROM notas WHERE id_aluno = 3 AND id_curso = 2"
    ).fetchone()
    assert tuple(nota_atualizada) == (8.5, 9.0)


def testar_deletes_sistema(
    cursor: sqlite3.Cursor, id_user_prof: int, id_user_aluno: int, id_curso_extra: int
) -> None:
    """Seção 6.4: testa remoção de aluno, curso e professor (incluindo ON DELETE RESTRICT)."""
    # Remove o aluno extra e valida cascata em alunos e matriculas
    cursor.execute("DELETE FROM usuarios WHERE id_usuario = ?", (id_user_aluno,))
    assert cursor.execute(
        "SELECT COUNT(*) FROM alunos WHERE id_usuario = ?", (id_user_aluno,)
    ).fetchone()[0] == 0

    # Remove o curso extra e valida cascata em horarios_curso e matriculas
    cursor.execute("DELETE FROM cursos WHERE id_curso = ?", (id_curso_extra,))
    assert cursor.execute(
        "SELECT COUNT(*) FROM horarios_curso WHERE id_curso = ?", (id_curso_extra,)
    ).fetchone()[0] == 0

    # Tentar remover professor com curso vinculado (id_usuario = 2) deve falhar por ON DELETE RESTRICT
    bloqueou_prof_com_curso = False
    try:
        cursor.execute("DELETE FROM usuarios WHERE id_usuario = 2")
    except sqlite3.IntegrityError:
        bloqueou_prof_com_curso = True
    assert bloqueou_prof_com_curso, "ON DELETE RESTRICT deveria bloquear remoção de professor com curso."

    # Remove o professor extra (sem cursos vinculados)
    cursor.execute("DELETE FROM usuarios WHERE id_usuario = ?", (id_user_prof,))
    assert cursor.execute(
        "SELECT COUNT(*) FROM professores WHERE id_usuario = ?", (id_user_prof,)
    ).fetchone()[0] == 0


def rodar_testes() -> None:
    print("==================================================")
    print(" TESTES DOS DADOS E COMANDOS SQL DO SISTEMA (Educ4)")
    print("==================================================\n")

    preparar_banco_teste()
    con = db.BD.conectar()
    assert con is not None
    con.row_factory = sqlite3.Row
    cursor = con.cursor()

    try:
        print("1. Inserindo dados de teste (Seção 5)...")
        inserir_dados_teste(cursor)
        print("   [OK] Dados iniciais de teste inseridos.")

        print("\n2. Testando comandos INSERT do sistema (Seção 6.1)...")
        id_user_prof, id_user_aluno, id_curso_extra = testar_inserts_sistema(cursor)
        print("   [OK] Credenciais, cursos, horários, matrículas e notas inseridos.")

        print("\n3. Testando comandos SELECT e relatório de desempenho (Seção 6.2)...")
        testar_selects_sistema(cursor)
        print("   [OK] Consultas de alunos, médias e situações validadas.")

        print("\n4. Testando comandos UPDATE (Seção 6.3)...")
        testar_updates_sistema(cursor)
        print("   [OK] Edições de usuário, matrícula, curso e notas validadas.")

        print("\n5. Testando comandos DELETE (Seção 6.4)...")
        testar_deletes_sistema(cursor, id_user_prof, id_user_aluno, id_curso_extra)
        print("   [OK] Remoções de aluno, curso e professor validadas.")

        con.commit()
    finally:
        con.close()

    print("\n==================================================")
    print(f" BANCO DE TESTE ATUALIZADO EM: {BANCO_TESTE}")
    print("==================================================")


if __name__ == "__main__":
    rodar_testes()
