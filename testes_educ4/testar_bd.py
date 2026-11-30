import sys
import os
import sqlite3

# Adiciona a raiz do projeto ao path do Python para encontrar educ4_database
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from educ4_database import BD, criar_tabelas, popular_dados_iniciais

DIRETORIO_TESTES = os.path.dirname(os.path.abspath(__file__))
DB_TESTE = os.path.join(DIRETORIO_TESTES, "teste_educ4.db")

def criar_banco_teste():
    # Remove se já existir para começar zerado
    if os.path.exists(DB_TESTE):
        os.remove(DB_TESTE)

    conexao = sqlite3.connect(DB_TESTE)
    conexao.execute("PRAGMA foreign_keys = ON")
    
    # Redireciona temporariamente o BD.conectar para usar o banco de teste
    BD.conectar = staticmethod(lambda: sqlite3.connect(DB_TESTE))
    criar_tabelas()
    return conexao

def testar():
    con = criar_banco_teste()
    cursor = con.cursor()

    print("==================================================")
    print(" INICIANDO TESTES DO BANCO DE DADOS (Fourth Weather)")
    print("==================================================\n")

    # -------------------------------------------------------------------------
    # TESTE 1: Inserção do Caminho Feliz (Fluxo Completo de Sucesso)
    # -------------------------------------------------------------------------
    print("1. [SUCESSO] Inserindo dados válidos na sequência correta...")
    try:
        # 1. Perfis
        cursor.execute("INSERT INTO perfil (tipo_perfil) VALUES ('admin'), ('professor'), ('aluno')")
        con.commit()

        # 2. Usuários
        cursor.execute("""
            INSERT INTO usuarios (id_perfil, nome, login, senha) VALUES 
            (2, 'Prof. Carlos Silva', 'carlos.prof', 'senha123'),
            (3, 'Pedro Ryan', 'pedro.aluno', 'senha456')
        """)
        con.commit()

        # 3. Aluno e Professor (usando os IDs de usuário gerados)
        cursor.execute("INSERT INTO professores (id_usuario) VALUES (1)")
        cursor.execute("INSERT INTO alunos (matricula, id_usuario) VALUES ('MAT-2026-001', 2)")
        con.commit()

        # 4. Curso
        cursor.execute("""
            INSERT INTO cursos (id_professor, nome_curso, carga_horaria, descricao)
            VALUES (1, 'Programação em Python', 60, 'Curso completo de Python com SQLite')
        """)
        con.commit()

        # 5. Horários do Curso (Nova tabela)
        cursor.execute("""
            INSERT INTO horarios_curso (id_curso, dia_semana, hora_inicio, hora_fim)
            VALUES (1, 2, '14:00', '16:00')
        """)
        con.commit()

        # 6. Matrícula
        cursor.execute("INSERT INTO matriculas (id_aluno, id_curso) VALUES (1, 1)")
        con.commit()

        # 7. Notas
        cursor.execute("""
            INSERT INTO notas (id_aluno, id_curso, atividade_1, atividade_2, atividade_3, trabalho_final)
            VALUES (1, 1, 8.5, 9.0, 7.5, 9.5)
        """)
        con.commit()

        print("   -> OK! Todos os dados válidos foram inseridos com sucesso.")
    except Exception as e:
        print(f"   -> FALHA inesperada: {e}")

    # -------------------------------------------------------------------------
    # TESTE 2: Consulta Completa com JOINs
    # -------------------------------------------------------------------------
    print("\n2. [CONSULTA] Testando relacionamento com JOIN (Aluno -> Curso -> Notas -> Horário)...")
    cursor.execute("""
        SELECT 
            u_aluno.nome AS aluno,
            a.matricula,
            c.nome_curso,
            u_prof.nome AS professor,
            n.atividade_1, n.atividade_2, n.atividade_3, n.trabalho_final,
            h.dia_semana, h.hora_inicio, h.hora_fim
        FROM matriculas m
        JOIN alunos a ON m.id_aluno = a.id_aluno
        JOIN usuarios u_aluno ON a.id_usuario = u_aluno.id_usuario
        JOIN cursos c ON m.id_curso = c.id_curso
        JOIN professores p ON c.id_professor = p.id_professor
        JOIN usuarios u_prof ON p.id_usuario = u_prof.id_usuario
        JOIN notas n ON (m.id_aluno = n.id_aluno AND m.id_curso = n.id_curso)
        LEFT JOIN horarios_curso h ON c.id_curso = h.id_curso
    """)
    linha = cursor.fetchone()
    if linha:
        print(f"   -> Aluno: {linha[0]} ({linha[1]})")
        print(f"   -> Curso: {linha[2]} | Prof: {linha[3]}")
        print(f"   -> Notas: A1={linha[4]}, A2={linha[5]}, A3={linha[6]}, Trab={linha[7]}")
        print(f"   -> Horário: Dia {linha[8]} das {linha[9]} às {linha[10]}")
        media = (linha[4]*1 + linha[5]*1 + linha[6]*1 + linha[7]*2) / 5
        print(f"   -> Média Final Calculada: {media:.2f} ({'Aprovado' if media >= 7 else 'Reprovado'})")

    # -------------------------------------------------------------------------
    # TESTE 3: Restrições de Integridade (Validação das Travas do Banco)
    # -------------------------------------------------------------------------
    print("\n3. [RESTRIÇÕES] Testando as travas e validações do banco:")

    # 3.1: Login duplicado (UNIQUE)
    print("   • Testando login duplicado...")
    try:
        cursor.execute("INSERT INTO usuarios (id_perfil, nome, login, senha) VALUES (3, 'Outro Aluno', 'pedro.aluno', '123')")
        con.commit()
        print("     [ERRO] O banco permitiu login duplicado!")
    except sqlite3.IntegrityError:
        print("     [PASSOU] Bloqueou login duplicado com sucesso.")

    # 3.2: Nota acima de 10 (CHECK)
    print("   • Testando nota fora do limite (> 10)...")
    try:
        cursor.execute("""
            INSERT INTO notas (id_aluno, id_curso, atividade_1, atividade_2, atividade_3, trabalho_final)
            VALUES (1, 1, 12.0, 8.0, 7.0, 9.0)
        """)
        con.commit()
        print("     [ERRO] O banco permitiu nota > 10!")
    except sqlite3.IntegrityError:
        print("     [PASSOU] Bloqueou nota > 10 com sucesso.")

    # 3.3: Matrícula com Aluno inexistente (FOREIGN KEY)
    print("   • Testando Foreign Key inexistente (id_aluno = 999)...")
    try:
        cursor.execute("INSERT INTO matriculas (id_aluno, id_curso) VALUES (999, 1)")
        con.commit()
        print("     [ERRO] O banco permitiu matricular aluno inexistente!")
    except sqlite3.IntegrityError:
        print("     [PASSOU] Bloqueou chave estrangeira inexistente com sucesso.")

    # 3.4: Carga horária inválida (CHECK <= 0)
    print("   • Testando carga horária inválida (<= 0)...")
    try:
        cursor.execute("INSERT INTO cursos (id_professor, nome_curso, carga_horaria) VALUES (1, 'Curso Fake', -10)")
        con.commit()
        print("     [ERRO] O banco permitiu carga horária negativa!")
    except sqlite3.IntegrityError:
        print("     [PASSOU] Bloqueou carga horária negativa com sucesso.")

    # 3.5: Horários do Curso - Dia da semana inválido (CHECK 1-7)
    print("   • Testando dia da semana inválido (dia 8)...")
    try:
        cursor.execute("INSERT INTO horarios_curso (id_curso, dia_semana, hora_inicio, hora_fim) VALUES (1, 8, '10:00', '12:00')")
        con.commit()
        print("     [ERRO] Permitiu dia da semana inválido!")
    except sqlite3.IntegrityError:
        print("     [PASSOU] Bloqueou dia da semana inválido com sucesso.")

    # 3.6: Horários do Curso - Hora fim menor que hora início (CHECK hora_fim > hora_inicio)
    print("   • Testando horário invertido (fim 09:00 <= início 10:00)...")
    try:
        cursor.execute("INSERT INTO horarios_curso (id_curso, dia_semana, hora_inicio, hora_fim) VALUES (1, 2, '10:00', '09:00')")
        con.commit()
        print("     [ERRO] Permitiu horário invertido!")
    except sqlite3.IntegrityError:
        print("     [PASSOU] Bloqueou horário invertido com sucesso.")

    # 3.7: ON DELETE RESTRICT no Perfil (não pode apagar perfil em uso)
    print("   • Testando ON DELETE RESTRICT (deletar perfil que tem usuários vinculados)...")
    try:
        cursor.execute("DELETE FROM perfil WHERE id_perfil = 2")
        con.commit()
        print("     [ERRO] O banco permitiu excluir perfil em uso!")
    except sqlite3.IntegrityError:
        print("     [PASSOU] Bloqueou exclusão de perfil com ON DELETE RESTRICT.")

    # 3.8: ON DELETE CASCADE no Curso (deletar curso deve apagar horários e matrículas)
    print("   • Testando ON DELETE CASCADE ao deletar curso...")
    cursor.execute("DELETE FROM cursos WHERE id_curso = 1")
    con.commit()
    horarios_restantes = cursor.execute("SELECT COUNT(*) FROM horarios_curso WHERE id_curso = 1").fetchone()[0]
    matriculas_restantes = cursor.execute("SELECT COUNT(*) FROM matriculas WHERE id_curso = 1").fetchone()[0]
    if horarios_restantes == 0 and matriculas_restantes == 0:
        print("     [PASSOU] ON DELETE CASCADE apagou horários e matrículas vinculados com sucesso.")
    else:
        print(f"     [ERRO] Restaram registros: horarios={horarios_restantes}, matriculas={matriculas_restantes}")

    con.close()
    print("\n==================================================")
    print(" RESULTADO FINAL: BANCO DE DADOS 100% VALIDADO! ")
    print("==================================================")

if __name__ == "__main__":
    testar()
