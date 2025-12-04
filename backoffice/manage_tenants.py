import os
import uuid
from pymongo import MongoClient
from dotenv import load_dotenv
import json 
from datetime import datetime
import subprocess # Importado para executar comandos de shell (docker run)
import time

# --- VARIÁVEIS DE CONEXÃO E AUTENTICAÇÃO ---

# Carrega variáveis do arquivo .env no diretório pai
load_dotenv(dotenv_path='../.env')

# DB_HOST para acesso local deve ser 'localhost'
DB_HOST = os.getenv("DB_HOST", "localhost") 
DB_PORT = int(os.getenv("DB_PORT", 27017))
DB_NAME = os.getenv("DB_NAME", "mylogs_db")

MONGO_USER = os.getenv("MONGO_USER", "user_admin") 
MONGO_PASS = os.getenv("MONGO_PASS", "secret_password")

# --- CONFIGURAÇÃO DE BACKUP ---
# ⚠️ IMPORTANTE: Use o prefixo 'r' para strings brutas no Windows para evitar SyntaxWarning
# Altere o caminho abaixo para o seu diretório real de backups
BACKUP_DIR = r"D:\Sincronizado\repositorios\mylogs.rrs.net.br\DbBackups"

# ⚠️ Verifique o nome da sua rede Docker. Geralmente é [nome_da_pasta]_default.
DOCKER_NETWORK = "mylogs_default"

# --- CONEXÃO MONGODB ---
CLIENT = None
TENANTS_COLLECTION = None
DB = None 

try:
    # Tenta conectar usando localhost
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
    print(f"❌ ERRO FATAL DE CONEXÃO: {DB_HOST}:{DB_PORT}: {e}")
    CLIENT = None 
    DB = None
    TENANTS_COLLECTION = None 

# --- FUNÇÕES CRUD, LOGS E BACKUP ---

def generate_tenant_keys():
    """Gera UUIDs para o tenant e chaves."""
    return {
        "tenant_id": str(uuid.uuid4()),
        "client_api_key": str(uuid.uuid4()),
        "client_stats_key": str(uuid.uuid4())
    }

def create_tenant():
    """Cria um novo cliente (tenant)."""
    if TENANTS_COLLECTION is None: return
    
    print("\n--- CRIAR NOVO CLIENTE ---")
    name = input("Nome do Cliente: ")
    
    keys = generate_tenant_keys()
    
    tenant_data = {
        "name": name,
        "status": "active",
        **keys
    }
    
    try:
        TENANTS_COLLECTION.insert_one(tenant_data)
        print("\n✅ Cliente criado com sucesso!")
        print(f"Tenant ID: {keys['tenant_id']}")
        print(f"Chave Escrita: {keys['client_api_key']}")
        print(f"Chave Leitura: {keys['client_stats_key']}")
    except Exception as e:
        print(f"❌ Erro ao inserir cliente: {e}")


def read_tenants():
    """Lista clientes com opção de filtragem."""
    if TENANTS_COLLECTION is None: return
    
    print("\n--- BUSCA DE CLIENTES ---")
    
    query = {} 
    
    name_filter = input("Nome do Cliente (deixe vazio para todos): ").strip()
    if name_filter:
        query["name"] = {"$regex": name_filter, "$options": "i"} 

    status_filter = input("Status (active/inactive/vazio para todos): ").strip().lower()
    if status_filter in ["active", "inactive"]:
        query["status"] = status_filter
    
    print(f"\nProcurando com o filtro: {query if query else 'Nenhum filtro (Listando Todos)'}")
    
    try:
        tenants = list(TENANTS_COLLECTION.find(query, {"_id": 0}))
        
        if not tenants:
            print("Nenhum cliente encontrado com os critérios fornecidos.")
            return

        print("\n--- RESULTADOS (CONFIGURAÇÃO DE CLIENTES) ---")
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

def default_serializer(obj):
    """Auxiliar para serializar objetos de data e outros tipos não-nativos do JSON."""
    if isinstance(obj, datetime):
        return obj.isoformat() 
    raise TypeError(f"Objeto do tipo {obj.__class__.__name__} não é serializável em JSON")

def read_access_logs():
    """Lista os logs mais recentes da coleção access_logs, incluindo metadados."""
    if DB is None: return

    ACCESS_LOGS_COLLECTION = DB['access_logs']

    print("\n--- VISUALIZAR LOGS DETALHADOS (DEBUG) ---")
    
    tenant_id_filter = input("Tenant ID para filtrar (deixe vazio para todos): ").strip()

    query = {}
    if tenant_id_filter:
        query["tenant_id"] = tenant_id_filter
        
    print(f"Procurando {query if query else 'todos os logs'}...")

    try:
        logs = list(ACCESS_LOGS_COLLECTION.find(query, {"_id": 0}).sort("timestamp", -1).limit(10))
        
        if not logs:
            print("Nenhum log encontrado com os critérios fornecidos.")
            return

        print(f"\n--- ÚLTIMOS {len(logs)} LOGS GRAVADOS ---")
        for log in logs:
            print("=" * 50)
            print(f"Timestamp: {log.get('timestamp')}")
            print(f"Ação: {log.get('action_type')}")
            
            metadata = log.get('metadata', {})
            
            if metadata:
                print("   [METADADOS ENCONTRADOS E FORMATADOS]")
                print(f"   -> Geo IP: {metadata.get('geo_ip', 'N/A')}")
                print(f"   -> User Type: {metadata.get('user_type', 'N/A')}")
                print(f"   -> Dispositivo: {metadata.get('device', 'N/A')}")
                print(f"   -> Tela: {metadata.get('screen_name', 'N/A')}")
            else:
                print("   [SEM METADADOS - IMPRIMINDO LOG BRUTO PARA DEBUG]")
                print("\n--- ESTRUTURA BRUTA DO LOG ---")
                
                pretty_log = json.dumps(log, indent=4, default=default_serializer)
                print(pretty_log)
                print("--------------------------------")


        print("=" * 50)
            
    except Exception as e:
        print(f"❌ Erro ao listar logs: {e}")

def backup_database():
    """
    Executa o comando mongodump via Docker para criar um backup da base de dados MyLogs.
    Requer que o Docker esteja rodando e que o volume do host esteja mapeado.
    """
    print("\n--- EXECUTANDO BACKUP DA BASE DE DADOS VIA DOCKER ---")
    
    # 1. Cria o diretório de backup se não existir
    os.makedirs(BACKUP_DIR, exist_ok=True)
    
    # 2. Define o nome da pasta de destino com timestamp 
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"mylogs_backup_{timestamp}"
    
    # 3. Monta o comando docker run
    # Nota: Usamos o hostname 'mongo' aqui porque o comando 'docker run' será executado 
    # DENTRO da rede Docker, onde 'mongo' é resolúvel.
    command = [
        "docker", "run", "--rm",
        f"--network={DOCKER_NETWORK}",
        # Mapeia o diretório local para /dump dentro do contêiner
        f"-v", f"{BACKUP_DIR}:/dump",
        "mongo:latest",
        "mongodump",
        f"--host=mongo:{DB_PORT}", 
        f"--db={DB_NAME}",
        f"--username={MONGO_USER}",
        f"--password={MONGO_PASS}",
        f"--authenticationDatabase=admin",
        f"--out=/dump/{backup_name}" # O arquivo de saída é relativo ao volume mapeado /dump
    ]
    
    output_path = os.path.join(BACKUP_DIR, backup_name)
    print(f"📂 Destino do Dump: {output_path}")
    print("⏳ Iniciando docker run mongodump...")

    try:
        # Executa o comando. shell=True é usado no Windows para garantir a execução do Docker CLI
        result = subprocess.run(command, capture_output=True, text=True, check=True, shell=True) 
        
        print("\n✅ BACKUP CONCLUÍDO COM SUCESSO!")
        print(f"O dump foi salvo em: {os.path.join(output_path, DB_NAME)}")
        
    except subprocess.CalledProcessError as e:
        print(f"\n❌ FALHA NO BACKUP! Erro do Docker/mongodump:")
        print(f"Comando executado: {' '.join(command)}")
        print(f"Mensagem de erro: {e.stderr.strip()}") 
    except Exception as e:
        print(f"\n❌ Erro Inesperado ao executar subprocesso: {e}")


# --- FUNÇÃO PRINCIPAL ---

def main():
    if TENANTS_COLLECTION is None:
        print("\n🛑 Não é possível iniciar: Falha na conexão com o MongoDB.")
        print(f"Verifique se o container 'mongo' está rodando e se a porta {DB_PORT} está mapeada para localhost.")
        return

    while True:
        print("\n--- Gerenciador de Clientes e Logs ---")
        print("1. Criar Novo Cliente")
        print("2. Listar Clientes (Tenant Configs)")
        print("3. Visualizar Logs Detalhados") 
        print("4. **Gerar Backup da Base de Dados (mongodump)** 💾")
        print("5. Sair")
        
        choice = input("Escolha uma opcao: ").strip()
        
        if choice == '1':
            create_tenant()
        elif choice == '2':
            read_tenants() 
        elif choice == '3':
            read_access_logs()
        elif choice == '4':
            backup_database() 
        elif choice == '5':
            print("Saindo.")
            break
        else:
            print("Opção inválida. Tente novamente.")

if __name__ == "__main__":
    main()
    if CLIENT:
        CLIENT.close()