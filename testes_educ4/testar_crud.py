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
    print("=== 1. CRIANDO / CONFERINDO TABELAS ===")
    criar_tabelas()

    print("\n=== 2. LISTANDO TODOS OS USUÁRIOS EXISTENTES (consultar_todos_registros) ===")
    query_listar = """
        SELECT 
            u.id_usuario,
            u.nome,
            u.login,
            p.tipo_perfil
        FROM usuarios u
        JOIN perfil p ON u.id_perfil = p.id_perfil
    """
    usuarios = BD.consultar_todos_registros(query_listar)
    for u in usuarios:
        print(f"  -> ID: {u['id_usuario']} | Nome: {u['nome']} | Login: {u['login']} | Perfil: {u['tipo_perfil']}")

    print("\n=== 3. TESTANDO LOGIN DO PROFESSOR (consultar_um_registro) ===")
    query_login = """
        SELECT 
            u.id_usuario,
            u.nome,
            u.login,
            p.tipo_perfil
        FROM usuarios u
        JOIN perfil p ON u.id_perfil = p.id_perfil
        WHERE u.login = ? AND u.senha = ?
    """
    
    # Teste de login do Carlos
    prof = BD.consultar_um_registro(query_login, ("carlos.prof", "senha123"))
    if prof:
        print("Login com sucesso do Professor!")
        print(f"  Nome: {prof['nome']}")
        print(f"  Perfil: {prof['tipo_perfil']}")
    else:
        print("Falha no login do Professor.")

    print("\n=== 4. TESTANDO LOGIN DO ALUNO ===")
    # Teste de login do Pedro
    aluno = BD.consultar_um_registro(query_login, ("pedro.aluno", "senha456"))
    if aluno:
        print("Login com sucesso do Aluno!")
        print(f"  Nome: {aluno['nome']}")
        print(f"  Perfil: {aluno['tipo_perfil']}")
    else:
        print("Falha no login do Aluno.")

    print("\n=== 5. TESTANDO LOGIN COM SENHA ERRADA ===")
    login_errado = BD.consultar_um_registro(query_login, ("pedro.aluno", "senha_incorreta"))
    if login_errado is None:
        print("Resultado: None (Senha rejeitada corretamente!)")

if __name__ == "__main__":
    rodar_testes()
