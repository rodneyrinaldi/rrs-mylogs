import os
import uuid
from pymongo import MongoClient
from dotenv import load_dotenv

# --- VARIÁVEIS DE CONEXÃO E AUTENTICAÇÃO ---

load_dotenv(dotenv_path='../.env')

DB_HOST = os.getenv("DB_HOST", "localhost") 
DB_PORT = int(os.getenv("DB_PORT", 27017))
DB_NAME = os.getenv("DB_NAME", "mylogs_db")

MONGO_USER = os.getenv("MONGO_USER", "user_admin") 
MONGO_PASS = os.getenv("MONGO_PASS", "secret_password")

# --- CONEXÃO MONGODB ---
CLIENT = None
TENANTS_COLLECTION = None

try:
    CLIENT = MongoClient(
        DB_HOST, 
        DB_PORT, 
        username=MONGO_USER,
        password=MONGO_PASS,
        authSource='admin',
        serverSelectionTimeoutMS=5000 
    )
    CLIENT.admin.command('ping') 
    
    DB = CLIENT[DB_NAME]
    TENANTS_COLLECTION = DB['tenants']
    
except Exception as e:
    print(f"❌ ERRO FATAL DE CONEXÃO: {e}")
    CLIENT = None 
    TENANTS_COLLECTION = None 

# --- FUNÇÃO DE LISTAGEM CORRIGIDA ---

def read_tenants():
    """
    Lista clientes com opção de filtragem.
    Se todas as perguntas forem respondidas com Enter, lista todos os clientes.
    """
    if TENANTS_COLLECTION is None: return
    
    print("\n--- BUSCA DE CLIENTES ---")
    
    # Dicionário que armazena os critérios de busca
    query = {} 
    
    # 1. Pergunta sobre o Nome (Permite Enter para ignorar)
    name_filter = input("Nome do Cliente (deixe vazio para todos): ").strip()
    if name_filter:
        # Usa regex para buscar por partes do nome (case-insensitive)
        query["name"] = {"$regex": name_filter, "$options": "i"} 

    # 2. Pergunta sobre o Status (Permite Enter para ignorar)
    status_filter = input("Status (active/inactive/vazio para todos): ").strip().lower()
    if status_filter in ["active", "inactive"]:
        query["status"] = status_filter
    
    print(f"\nProcurando com o filtro: {query}")
    
    try:
        # A busca agora utiliza o dicionário 'query'
        tenants = list(TENANTS_COLLECTION.find(query, {"_id": 0}))
        
        if not tenants:
            print("Nenhum cliente encontrado com os critérios fornecidos.")
            return

        print("\n--- RESULTADOS ---")
        for tenant in tenants:
            print("--------------------------------------------------")
            print(f"Nome: {tenant.get('name', 'N/A')}")
            print(f"ID: {tenant.get('tenant_id', 'N/A')}")
            print(f"Status: {tenant.get('status', 'N/A')}")
            print(f"Chave Escrita: {tenant.get('client_api_key', 'N/A')}")
            print(f"Chave Leitura: {tenant.get('client_stats_key', 'N/A')}")
        print("--------------------------------------------------")
            
    except Exception as e:
        print(f"❌ Erro ao listar clientes: {e}")

# --- FUNÇÕES AUXILIARES (create_tenant) e MAIN ---

def create_tenant():
    """Cria um novo cliente (tenant)."""
    if TENANTS_COLLECTION is None: return
    
    print("\n--- CRIAR NOVO CLIENTE ---")
    name = input("Nome do Cliente: ")
    
    # Lógica de criação de chaves e inserção...

def main():
    if TENANTS_COLLECTION is None:
        print("\n🛑 Não é possível iniciar: Falha na conexão com o MongoDB.")
        return

    while True:
        print("\n--- Gerenciador de Clientes (CRUD) ---")
        print("1. Criar Novo Cliente")
        print("2. Listar Clientes (com Filtro)")
        print("3. Sair")
        
        choice = input("Escolha uma opcao: ").strip()
        
        if choice == '1':
            create_tenant()
        elif choice == '2':
            read_tenants() # <--- Função corrigida é chamada aqui
        elif choice == '3':
            print("Saindo.")
            break
        else:
            print("Opção inválida. Tente novamente.")

if __name__ == "__main__":
    main()
    if CLIENT:
        CLIENT.close()