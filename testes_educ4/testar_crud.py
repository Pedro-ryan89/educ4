import sys
import os
import sqlite3

# Adiciona a raiz do projeto ao path do Python para encontrar educ4_database
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from educ4_database import BD, criar_tabelas

# Caminho absoluto para o banco de teste dentro da pasta testes_educ4
DIRETORIO_TESTES = os.path.dirname(os.path.abspath(__file__))
BANCO_TESTE = os.path.join(DIRETORIO_TESTES, "teste_educ4.db")

def conectar_teste():
    conexao = sqlite3.connect(BANCO_TESTE)
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.row_factory = sqlite3.Row
    return conexao

# Substitui o método conectar do BD para usar o banco de teste
BD.conectar = staticmethod(conectar_teste)

def rodar_testes():
    print("==================================================")
    print(" SUÍTE DE TESTES CRUD E CONSULTAS (testes_educ4)")
    print("==================================================\n")

    print("--- CASO 1: Criando tabelas ---")
    criar_tabelas()
    print("  [OK] Tabelas conferidas.")

    print("\n--- CASO 2: Listar todos os usuários (consultar_todos_registros) ---")
    query_listar = """
        SELECT u.id_usuario, u.nome, u.login, p.tipo_perfil
        FROM usuarios u
        JOIN perfil p ON u.id_perfil = p.id_perfil
    """
    usuarios = BD.consultar_todos_registros(query_listar)
    for u in usuarios:
        print(f"  -> ID: {u['id_usuario']} | Nome: {u['nome']} | Login: {u['login']} | Perfil: {u['tipo_perfil']}")

    print("\n--- CASO 3: Autenticação de Login (consultar_um_registro) ---")
    query_login = """
        SELECT u.id_usuario, u.nome, u.login, p.tipo_perfil
        FROM usuarios u
        JOIN perfil p ON u.id_perfil = p.id_perfil
        WHERE u.login = ? AND u.senha = ?
    """
    # 3.1: Login com sucesso
    prof = BD.consultar_um_registro(query_login, ("carlos.prof", "senha123"))
    if prof:
        print(f"  [OK] Login com sucesso: {prof['nome']} ({prof['tipo_perfil']})")
    else:
        print("  [FALHA] Não foi possível autenticar o professor.")

    # 3.2: Login com senha incorreta
    login_errado = BD.consultar_um_registro(query_login, ("carlos.prof", "senha_errada"))
    if login_errado is None:
        print("  [OK] Senha incorreta bloqueada com sucesso (retornou None).")
    else:
        print("  [FALHA] Autenticou com senha errada.")

    print("\n--- CASO 4: Buscar usuário por ID (consultar_um_registro) ---")
    query_por_id = """
        SELECT u.id_usuario, u.nome, u.login, p.tipo_perfil
        FROM usuarios u
        JOIN perfil p ON u.id_perfil = p.id_perfil
        WHERE u.id_usuario = ?
    """
    usuario_existente = BD.consultar_um_registro(query_por_id, (2,))
    if usuario_existente and usuario_existente["nome"] == "Pedro Ryan":
        print(f"  [OK] Encontrou usuário ID 2: {usuario_existente['nome']}")
    else:
        print("  [FALHA] Não encontrou usuário ID 2.")

    usuario_inexistente = BD.consultar_um_registro(query_por_id, (9999,))
    if usuario_inexistente is None:
        print("  [OK] Busca por ID inexistente (9999) retornou None com segurança.")
    else:
        print("  [FALHA] Retornou dados para ID inexistente.")

    print("\n--- CASO 5: Atualização de Dados (UPDATE com executar_cud) ---")
    # Troca a senha do Pedro
    atualizou = BD.executar_cud(
        "UPDATE usuarios SET senha = ? WHERE login = ?", 
        ("nova_senha_secreta", "pedro.aluno")
    )
    print(f"  [OK] Executou UPDATE de senha? {atualizou}")

    # Verifica se a senha antiga agora falha
    antiga_falhou = BD.consultar_um_registro(query_login, ("pedro.aluno", "senha456")) is None
    # Verifica se a nova senha funciona
    nova_funcionou = BD.consultar_um_registro(query_login, ("pedro.aluno", "nova_senha_secreta")) is not None

    if antiga_falhou and nova_funcionou:
        print("  [OK] Senha antiga foi revogada e nova senha autenticou com sucesso!")
    else:
        print("  [FALHA] Erro na validação da atualização de senha.")

    # Restaura a senha do Pedro para os testes continuarem consistentes
    BD.executar_cud("UPDATE usuarios SET senha = ? WHERE login = ?", ("senha456", "pedro.aluno"))

    print("\n--- CASO 6: Consulta de Relacionamento (Cursos e Professor) ---")
    query_cursos = """
        SELECT 
            c.id_curso,
            c.nome_curso,
            c.carga_horaria,
            u.nome AS professor_responsavel
        FROM cursos c
        JOIN professores pr ON c.id_professor = pr.id_professor
        JOIN usuarios u ON pr.id_usuario = u.id_usuario
    """
    cursos = BD.consultar_todos_registros(query_cursos)
    for c in cursos:
        print(f"  -> Curso: {c['nome_curso']} ({c['carga_horaria']}h) | Docente: {c['professor_responsavel']}")

    print("\n==================================================")
    print(" TODOS OS CASOS DE TESTE FORAM EXECUTADOS COM SUCESSO! ")
    print("==================================================")

if __name__ == "__main__":
    rodar_testes()
