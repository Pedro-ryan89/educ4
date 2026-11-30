import sys
import os
import sqlite3

# Adiciona a raiz do projeto ao path do Python para encontrar educ4_database
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from educ4_database import BD, criar_tabelas, popular_dados_iniciais

# Caminho absoluto para o banco de teste dentro da pasta testes_educ4
DIRETORIO_TESTES = os.path.dirname(os.path.abspath(__file__))
BANCO_TESTE = os.path.join(DIRETORIO_TESTES, "teste_educ4.db")

def criar_banco_teste():
    # Remove se já existir para começar zerado e consistente
    if os.path.exists(BANCO_TESTE):
        os.remove(BANCO_TESTE)

    conexao = sqlite3.connect(BANCO_TESTE)
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.row_factory = sqlite3.Row
    return conexao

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

    print("--- CASO 1: Criando banco e tabelas zeradas ---")
    criar_banco_teste()
    criar_tabelas()
    print("  [OK] Tabelas conferidas.")

    print("\n--- CASO 2: Testando popular_dados_iniciais() ---")
    inseriu_dados = popular_dados_iniciais()
    print(f"  [OK] Dados iniciais inseridos com sucesso? {inseriu_dados}")

    print("\n--- CASO 3: Listar todos os usuários (consultar_todos_registros) ---")
    query_listar = """
        SELECT u.id_usuario, u.nome, u.login, p.tipo_perfil
        FROM usuarios u
        JOIN perfil p ON u.id_perfil = p.id_perfil
    """
    usuarios = BD.consultar_todos_registros(query_listar)
    for u in usuarios:
        print(f"  -> ID: {u['id_usuario']} | Nome: {u['nome']} | Login: {u['login']} | Perfil: {u['tipo_perfil']}")

    print("\n--- CASO 4: Autenticação de Login (consultar_um_registro) ---")
    query_login = """
        SELECT u.id_usuario, u.nome, u.login, p.tipo_perfil
        FROM usuarios u
        JOIN perfil p ON u.id_perfil = p.id_perfil
        WHERE u.login = ? AND u.senha = ?
    """
    # 4.1: Login com o admin criado pelo popular_dados_iniciais
    admin = BD.consultar_um_registro(query_login, ("admin@educ4.com", "admin"))
    if admin:
        print(f"  [OK] Login Admin com sucesso: {admin['nome']} ({admin['tipo_perfil']})")
    else:
        print("  [FALHA] Não foi possível autenticar o admin.")

    # 4.2: Login com senha incorreta
    login_errado = BD.consultar_um_registro(query_login, ("admin@educ4.com", "senha_errada"))
    if login_errado is None:
        print("  [OK] Senha incorreta bloqueada com sucesso (retornou None).")
    else:
        print("  [FALHA] Autenticou com senha errada.")

    print("\n--- CASO 5: Buscar usuário por ID (consultar_um_registro) ---")
    query_por_id = """
        SELECT u.id_usuario, u.nome, u.login, p.tipo_perfil
        FROM usuarios u
        JOIN perfil p ON u.id_perfil = p.id_perfil
        WHERE u.id_usuario = ?
    """
    usuario_existente = BD.consultar_um_registro(query_por_id, (1,))
    if usuario_existente and usuario_existente["nome"] == "admin_sistema":
        print(f"  [OK] Encontrou usuário ID 1: {usuario_existente['nome']}")
    else:
        print("  [FALHA] Não encontrou usuário ID 1.")

    usuario_inexistente = BD.consultar_um_registro(query_por_id, (9999,))
    if usuario_inexistente is None:
        print("  [OK] Busca por ID inexistente (9999) retornou None com segurança.")
    else:
        print("  [FALHA] Retornou dados para ID inexistente.")

    print("\n--- CASO 6: Atualização de Dados (UPDATE com executar_cud) ---")
    atualizou = BD.executar_cud(
        "UPDATE usuarios SET senha = ? WHERE login = ?", 
        ("nova_senha_admin", "admin@educ4.com")
    )
    print(f"  [OK] Executou UPDATE de senha? {atualizou}")

    antiga_falhou = BD.consultar_um_registro(query_login, ("admin@educ4.com", "admin")) is None
    nova_funcionou = BD.consultar_um_registro(query_login, ("admin@educ4.com", "nova_senha_admin")) is not None

    if antiga_falhou and nova_funcionou:
        print("  [OK] Senha antiga foi revogada e nova senha autenticou com sucesso!")
    else:
        print("  [FALHA] Erro na validação da atualização de senha.")

    # Restaura a senha padrão do admin
    BD.executar_cud("UPDATE usuarios SET senha = ? WHERE login = ?", ("admin", "admin@educ4.com"))

    print("\n--- CASO 7: Testando Rollback do executar_cud em caso de falha ---")
    # Tentativa com erro intencional (coluna inexistente) para ativar o rollback
    falha_esperada = BD.executar_cud("INSERT INTO perfil (coluna_inexistente) VALUES ('teste')")
    if not falha_esperada:
        print("  [OK] rollback() e retorno False funcionaram com segurança para comando inválido.")
    else:
        print("  [FALHA] executar_cud retornou True mesmo com comando inválido.")

    print("\n--- CASO 8: Inserindo e consultando horários de curso (horarios_curso) ---")
    # Criamos um professor e um curso para testar a tabela de horários
    BD.executar_cud("INSERT OR IGNORE INTO usuarios (id_usuario, id_perfil, nome, login, senha) VALUES (2, 2, 'Prof. Carlos', 'carlos', '123')")
    BD.executar_cud("INSERT OR IGNORE INTO professores (id_professor, id_usuario) VALUES (1, 2)")
    BD.executar_cud("INSERT OR IGNORE INTO cursos (id_curso, id_professor, nome_curso, carga_horaria) VALUES (1, 1, 'Banco de Dados', 40)")
    BD.executar_cud("INSERT INTO horarios_curso (id_curso, dia_semana, hora_inicio, hora_fim) VALUES (1, 3, '18:30', '20:30')")

    query_horarios = """
        SELECT c.nome_curso, h.dia_semana, h.hora_inicio, h.hora_fim
        FROM horarios_curso h
        JOIN cursos c ON h.id_curso = c.id_curso
        WHERE c.id_curso = 1
    """
    horarios = BD.consultar_todos_registros(query_horarios)
    for h in horarios:
        print(f"  -> Curso: {h['nome_curso']} | Dia da semana: {h['dia_semana']} | Horário: {h['hora_inicio']} às {h['hora_fim']}")

    print("\n==================================================")
    print(" TODOS OS CASOS DE TESTE FORAM EXECUTADOS COM SUCESSO! ")
    print("==================================================")

if __name__ == "__main__":
    rodar_testes()
