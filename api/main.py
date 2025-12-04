import os
import uuid
from typing import Dict, Any, List
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Depends, HTTPException, status, Header, Query
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from pymongo import MongoClient
from pymongo.errors import ConnectionFailure as PyMongoConnectionError 
from pymongo.errors import OperationFailure 
from bson.objectid import ObjectId

# --- CONFIGURAÇÃO ---
load_dotenv(dotenv_path='../.env')

API_SECRET_KEY = os.getenv("API_SECRET_KEY")
DB_HOST = os.getenv("DB_HOST", "mongo")
DB_PORT = int(os.getenv("DB_PORT", 27017))
DB_NAME = os.getenv("DB_NAME", "mylogs_db")

MONGO_USER = os.getenv("MONGO_USER", "user_admin") 
MONGO_PASS = os.getenv("MONGO_PASS", "secret_password")

# --- CONEXÃO MONGODB ---
mongo_client: MongoClient | None = None
db: Any = None
MONGO_STATUS = "Aguardando Conexão"

try:
    mongo_client = MongoClient(
        DB_HOST, 
        DB_PORT, 
        username=MONGO_USER,
        password=MONGO_PASS,
        authSource='admin', 
        serverSelectionTimeoutMS=3000
    )
    
    mongo_client.admin.command('ping') 
    
    db = mongo_client[DB_NAME]
    
    # Criação de índices
    db['access_logs'].create_index([("tenant_id", 1), ("timestamp", 1)])
    db['access_logs'].create_index([("tenant_id", 1), ("action_type", 1)])
    
    MONGO_STATUS = "OK"
except PyMongoConnectionError as e:
    mongo_client = None
    db = None
    MONGO_STATUS = f"Falha: {e}"
except OperationFailure as e:
    mongo_client = None
    db = None
    MONGO_STATUS = f"Falha: {e}"

app = FastAPI(title="MyLogs API - Multi-Tenant Access Logger")

# --- MODELOS ---

class LogMetadata(BaseModel):
    geo_ip: str | None = Field(None, description="Endereço IP ou dado de geolocalização.")
    user_type: str | None = Field(None, description="Tipo de usuário (ex: FREE, PREMIUM, ADMIN).")
    device: str | None = Field(None, description="Tipo de dispositivo/SO (ex: Android, iOS, Web).")
    screen_name: str | None = Field(None, description="Tela onde a ação ocorreu (ex: home, checkout, relatorio).")

class LogEntry(BaseModel):
    tenant_id: str = Field(..., description="UUID do Cliente/Tenant.")
    user_id: str | None = Field(None, description="ID do usuário que realizou a ação.")
    action_type: str = Field(..., description="Tipo de ação (ex: USER_LOGIN, DOWNLOAD_PDF).")
    app_id: str = Field(..., description="ID da aplicação que enviou o log.")
    
    metadata: LogMetadata | None = Field(None, description="Metadados contextuais da audiência e dispositivo.")

class LogResponse(BaseModel):
    message: str
    tenant_id: str
    timestamp: datetime

class StatsEntry(BaseModel):
    # CORREÇÃO Pydantic V2/MongoDB: Configura para aceitar o '_id' do Mongo.
    model_config = {
        'populate_by_name': True,
        'json_encoders': {
            ObjectId: str
        }
    }
    id: str = Field(..., alias="_id") 
    count: int

class DailyStats(BaseModel):
    date: str
    total_logs: int
    today_stats_by_action: List[StatsEntry]


# --- DEPENDÊNCIAS DE SEGURANÇA ---

async def verify_admin_key(x_api_key: str = Header(..., alias="X-API-Key")):
    """Verifica a Chave Mestra para rotas administrativas (X-API-Key)."""
    if x_api_key != API_SECRET_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acesso negado. Chave Mestra (X-API-Key) inválida."
        )
    return True

async def verify_tenant_write_key(x_client_api_key: str = Header(..., alias="X-Client-API-Key")):
    """Verifica a Chave de Escrita do Tenant (X-Client-API-Key)."""
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Banco de dados indisponível.")
        
    tenant_data = db['tenants'].find_one({"client_api_key": x_client_api_key})
    
    if not tenant_data or tenant_data.get('status') != 'active':
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acesso negado. Chave de Escrita (X-Client-API-Key) inválida ou inativa."
        )
    return tenant_data.get('tenant_id')

async def verify_tenant_read_key(x_client_stats_key: str = Header(..., alias="X-Client-Stats-Key")):
    """Verifica a Chave de Leitura do Tenant (X-Client-Stats-Key)."""
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Banco de dados indisponível.")

    tenant_data = db['tenants'].find_one({"client_stats_key": x_client_stats_key})

    if not tenant_data or tenant_data.get('status') != 'active':
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acesso negado. Chave de Leitura (X-Client-Stats-Key) inválida ou inativa."
        )
    return tenant_data.get('tenant_id')


# --- ROTAS DA API ---

@app.get("/health", response_model=Dict[str, Any])
async def health_check(is_admin: bool = Depends(verify_admin_key)):
    """Verifica a saúde da API e do MongoDB."""
    return {
        "api_status": "UP",
        "db_status": MONGO_STATUS,
        "timestamp": datetime.now(timezone.utc)
    }

@app.post("/access-log", status_code=status.HTTP_202_ACCEPTED, response_model=LogResponse)
async def register_access_log(
    log: LogEntry,
    authenticated_tenant_id: str = Depends(verify_tenant_write_key)
):
    """Registra um novo log de acesso, incluindo metadados."""
    
    if db is None: 
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, 
            detail="Banco de dados está indisponível ou falhou na inicialização."
        )
    
    if log.tenant_id != authenticated_tenant_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tenant ID no payload não corresponde à chave de autenticação (X-Client-API-Key)."
        )

    log_data = log.model_dump(exclude_none=True) 
    log_data['timestamp'] = datetime.now(timezone.utc)

    db['access_logs'].insert_one(log_data)
    
    return LogResponse(
        message="Log aceito e registrado.",
        tenant_id=log.tenant_id,
        timestamp=log_data['timestamp']
    )

@app.get("/stats/{tenant_id}/daily-access", response_model=DailyStats)
async def get_daily_access_stats(
    tenant_id: str,
    authenticated_tenant_id: str = Depends(verify_tenant_read_key)
):
    """Retorna estatísticas diárias de acesso por tipo de ação para um Tenant."""
    
    if tenant_id != authenticated_tenant_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tenant ID na URL não corresponde à chave de autenticação (X-Client-Stats-Key)."
        )
    
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Banco de dados indisponível.")

    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    
    # 1. Total de logs hoje
    total_logs = db['access_logs'].count_documents({
        "tenant_id": tenant_id,
        "timestamp": {"$gte": today}
    })
    
    # 2. Agregação por action_type hoje
    pipeline = [
        {"$match": {"tenant_id": tenant_id, "timestamp": {"$gte": today}}},
        {"$group": {"_id": "$action_type", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    
    stats_by_action = list(db['access_logs'].aggregate(pipeline))

    return DailyStats(
        date=today.strftime("%Y-%m-%d"),
        total_logs=total_logs,
        today_stats_by_action=stats_by_action
    )

@app.delete("/admin/logs/clean/{tenant_id}", status_code=status.HTTP_200_OK)
async def clean_old_logs(
    tenant_id: str,
    is_admin: bool = Depends(verify_admin_key), 
    date_until: str = Query(..., description="Data limite de exclusão (formato YYYY-MM-DD). Todos os logs antes desta data serão excluídos.")
):
    """
    Exclui todos os logs de um tenant até uma data limite (date_until).
    Acesso restrito à Chave Mestra (X-API-Key).
    """
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Banco de dados indisponível.")

    try:
        # Converte a string de data para um objeto datetime
        limit_date = datetime.strptime(date_until, "%Y-%m-%d").replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=timezone.utc)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Formato de data inválido. Use YYYY-MM-DD."
        )

    # Query de exclusão
    query = {
        "tenant_id": tenant_id,
        "timestamp": {"$lt": limit_date} # $lt: "less than" (anterior a)
    }
    
    # Executa a exclusão
    result = db['access_logs'].delete_many(query)

    return {
        "message": f"Limpeza concluída para o Tenant ID: {tenant_id}",
        "deleted_count": result.deleted_count,
        "date_until": date_until
    }