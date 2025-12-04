API_KEY="SUA_CHAVE_MESTRA_AQUI"
TENANT_ID="UUID_DO_CLIENTE_AQUI"


--- LISTA DE CLIENTES ---
-------------------------
Nome: Tenant de Teste Automático
ID: e4e57705-7cb6-4057-8b19-74f278b25b01
Status: active
Chave Escrita: write_key_test_mylogs_2025
Chave Leitura: read_key_stats_2025
-------------------------



curl -X POST "http://localhost:8000/access-log"
  -H "X-API-Key: ${API_KEY}"
  -H "Content-Type: application/json"
  -d '{"tenant_id": "'"${TENANT_ID}"'", "action_type": "CREATE_APPOINTMENT", "app_id": "vercel-frontend-app"}'


pip install -r api/requirements.txt
pip install fastapi uvicorn pydantic python-dotenv pymongo

py -3.12 -m venv .venv  
./.venv/Scripts/activate

docker-compose up --build -d
docker-compose up --build --force-recreate -d
python backoffice/seed_db.py
python backoffice/manage_tenants.py
python backoffice/manage_endpoints.py
python backoffice/manage_test.py
docker-compose up

