import requests
import uuid
import json
from datetime import datetime, timedelta, timezone
import time

# --- CONFIGURAÇÕES DE TESTE (SINCRONIZADAS) ---
BASE_URL = "http://localhost:8000"

TEST_TENANT_ID = "e4e57705-7cb6-4057-8b19-74f278b25b01" 
TEST_ADMIN_KEY = "admin_master_key_2025"
TEST_WRITE_KEY = "write_key_test_mylogs_2025"
TEST_READ_KEY = "read_key_stats_2025"

# --- UTILITÁRIOS ---

def print_separator(title, char="=", length=80):
    print(char * length)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {title}")
    print(char * length)

def check_api_status():
    """Verifica se a API está online antes de iniciar os testes."""
    try:
        response = requests.get(
            f"{BASE_URL}/health",
            headers={"X-API-Key": TEST_ADMIN_KEY},
            timeout=5
        )
        if response.status_code == 200:
            print("✅ API está online e Health Check OK.")
            return True
        else:
            print(f"❌ API online, mas Health Check falhou: Status {response.status_code}. Logs: {response.json()}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ ERRO DE CONEXÃO: Não foi possível conectar à API. A API está rodando?")
        return False
    except Exception as e:
        print(f"❌ Erro inesperado ao verificar o status: {e}")
        return False


def step_1_register_log():
    """Testa a rota POST /access-log com a chave de escrita correta, incluindo metadados."""
    print_separator("PASSO 1: REGISTRANDO USO DE TESTE (POST /access-log com METADADOS)")
    
    endpoint = f"{BASE_URL}/access-log"
    
    headers = {
        "X-Client-API-Key": TEST_WRITE_KEY, 
        "Content-Type": "application/json"
    }
    
    # PAYLOAD COM METADADOS
    payload = {
        "tenant_id": TEST_TENANT_ID,
        "user_id": str(uuid.uuid4()),
        "action_type": "TEST_INSERT_CONTEXT",
        "app_id": "backoffice_test_script",
        "metadata": {
            "geo_ip": "203.0.113.45",
            "user_type": "PREMIUM",
            "device": "Web/Chrome",
            "screen_name": "/dashboard/analytics"
        }
    }

    try:
        response = requests.post(endpoint, headers=headers, json=payload, timeout=5)
        
        print(f"Status HTTP: {response.status_code}")
        
        if response.status_code == 202:
            print(f"✅ REGISTRO BEM-SUCEDIDO. Log enviado com metadados.")
            return True
        else:
            error_response = response.json() if response.text else response.text
            print(f"❌ FALHA NO REGISTRO: Código {response.status_code}. Resposta: {error_response}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ ERRO DE CONEXÃO: Não foi possível alcançar a API durante a inserção.")
        return False
    except Exception as e:
        print(f"❌ Erro inesperado no Passo 1: {e}")
        return False

def step_2_query_stats():
    """Testa a rota GET /stats/... com a chave de leitura correta."""
    print_separator("PASSO 2: CONSULTANDO REGISTROS INCLUÍDOS (GET /stats/...)")

    endpoint = f"{BASE_URL}/stats/{TEST_TENANT_ID}/daily-access"
    
    headers = {
        "X-Client-Stats-Key": TEST_READ_KEY, 
    }

    try:
        response = requests.get(endpoint, headers=headers, timeout=5)
        
        print(f"Status HTTP: {response.status_code}")

        if response.status_code == 200:
            stats = response.json()
            
            # 💡 CORREÇÃO APLICADA AQUI: Busca o campo como '_id' (formato MongoDB)
            # para evitar o KeyError, caso a conversão do Pydantic falhe.
            is_found = any(item.get('_id') == 'TEST_INSERT_CONTEXT' for item in stats.get('today_stats_by_action', []))
            
            print(f"✅ CONSULTA BEM-SUCEDIDA.")
            print(f"Log de teste 'TEST_INSERT_CONTEXT' encontrado: {'SIM' if is_found else 'NÃO'}")
            
            if not is_found:
                 print("\n--- DEBUG DA RESPOSTA DE ESTATÍSTICAS (LOGS NÃO ENCONTRADOS) ---")
                 print(json.dumps(stats.get('today_stats_by_action', []), indent=4))
                 print("------------------------------------------")
                 
            return is_found
        else:
            error_response = response.json() if response.text else response.text
            print(f"❌ FALHA NA AUTENTICAÇÃO: Código {response.status_code}. Resposta: {error_response}")
            return False

    except Exception as e:
        print(f"❌ Erro inesperado no Passo 2: {e}")
        return False

def step_3_clean_logs():
    """Testa a rota DELETE /admin/logs/clean/ com a Chave Mestra."""
    print_separator("PASSO 3: TESTE DE LIMPEZA DE LOGS (DELETE /admin/logs/clean/)")
    
    yesterday_date = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")

    endpoint = f"{BASE_URL}/admin/logs/clean/{TEST_TENANT_ID}?date_until={yesterday_date}"
    
    headers = {
        "X-API-Key": TEST_ADMIN_KEY, # Chave Mestra é obrigatória
    }

    print(f"Tentando excluir logs do Tenant '{TEST_TENANT_ID}' anteriores a: {yesterday_date}")

    try:
        response = requests.delete(endpoint, headers=headers, timeout=5)
        
        print(f"Status HTTP: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            deleted_count = result.get('deleted_count', 0)
            
            print(f"✅ LIMPEZA BEM-SUCEDIDA. Contagem de Logs Excluídos: {deleted_count}")
            if deleted_count == 0:
                print("Obs: Logs criados hoje não foram afetados (Comportamento esperado).")

            return True
        else:
            error_response = response.json() if response.text else response.text
            print(f"❌ FALHA NA LIMPEZA: Código {response.status_code}. Resposta: {error_response}")
            return False

    except Exception as e:
        print(f"❌ Erro inesperado no Passo 3: {e}")
        return False
        
# --- FUNÇÃO PRINCIPAL ---

def main():
    print("=" * 50)
    print("🚀 INICIANDO TESTE AUTOMATIZADO DE PONTA A PONTA")
    print(f"   Tenant ID em Teste: {TEST_TENANT_ID}")
    print("=" * 50)

    if not check_api_status():
         print("🛑 O teste foi interrompido, API não está pronta.")
         return
         
    time.sleep(1)

    if step_1_register_log():
        time.sleep(1) 
        step_2_query_stats()
        
        time.sleep(1)
        step_3_clean_logs() 
    
    print("=" * 50)
    print("✅ TESTE AUTOMATIZADO CONCLUÍDO.")
    print("=" * 50)

if __name__ == "__main__":
    main()