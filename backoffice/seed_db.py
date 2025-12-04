import os
import uuid
from pymongo import MongoClient
from dotenv import load_dotenv

# --- VARIÁVEIS DE TESTE (SINCRONIZADAS) ---
TEST_TENANT_ID = "e4e57705-7cb6-4057-8b19-74f278b25b01"
TEST_API_KEY = "write_key_test_mylogs_2025"      
TEST_STATS_KEY = "read_key_stats_2025"           
TEST_ADMIN_KEY = "admin_master_key_2025"         

# Carrega as configurações de conexão (do .env na raiz)
load_dotenv(dotenv_path='../.env')

# Variáveis para a conexão (rodando no Host, acessando o Docker via localhost)
DB_HOST = os.getenv("DB_HOST", "localhost") 
DB_PORT = int(os.getenv("DB_PORT", 27017))
DB_NAME = os.getenv("DB_NAME", "mylogs_db")
MONGO_USER = os.getenv("MONGO_USER", "user_admin") 
MONGO_PASS = os.getenv("MONGO_PASS", "secret_password")

def seed_tenant():
    print(f"--- INICIANDO SEEDING DO TENANT DE TESTE ({TEST_TENANT_ID}) ---")
    
    try:
        # Conexão com AUTENTICAÇÃO
        client = MongoClient(
            DB_HOST, 
            DB_PORT, 
            username=MONGO_USER,
            password=MONGO_PASS,
            authSource='admin',
            serverSelectionTimeoutMS=5000 
        )
        client.admin.command('ping') 
        
        db = client[DB_NAME]
        
        tenant_data = {
            "tenant_id": TEST_TENANT_ID,
            "name": "Tenant de Teste Automático",
            "client_api_key": TEST_API_KEY,
            "client_stats_key": TEST_STATS_KEY,
            "status": "active"
        }
        
        db['tenants'].replace_one(
            {"tenant_id": TEST_TENANT_ID}, 
            tenant_data, 
            upsert=True
        )
        
        print(f"✅ Tenant de Teste ({TEST_TENANT_ID}) inserido/atualizado com sucesso.")
        
    except Exception as e:
        print(f"❌ ERRO DURANTE O SEEDING: {e}")
        print("Verifique a conexão (localhost:27017) e credenciais do MongoDB.")
        
    finally:
        if 'client' in locals():
            client.close()

if __name__ == "__main__":
    seed_tenant()