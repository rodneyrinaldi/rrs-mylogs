# 🚀 mylogs - Serviço de Log Auditável Multi-Tenant (SaaS Headless MVP)

O projeto mylogs é uma arquitetura base para a criação de um serviço de auditoria/log centralizado, focado na escalabilidade (FastAPI/MongoDB) e baixo custo operacional (Oracle Always Free VM).

---

## 🛠️ Arquitetura e Tecnologia

| Componente               | Tecnologia                   | Função                                                                                |
| :----------------------- | :--------------------------- | :-------------------------------------------------------------------------------------- |
| **API (Core)**     | **Python (FastAPI)**   | Recebe logs, aplica autenticação e faz enriquecimento de dados.                       |
| **Banco de Dados** | **MongoDB**            | Armazenamento de alta performance para logs (coleções `tenants` e `access_logs`). |
| **Infraestrutura** | **Docker Compose**     | Empacotamento para ambiente local e deploy futuro na**Oracle Always Free VM**.    |
| **Gerenciamento**  | **Back-office Python** | Scripts manuais de CRUD para criação e gestão de clientes (Tenants).                 |

## 🎯 Endpoints Implementados (API - :8000)

| Método        | Endpoint                            | Descrição                                                                                      | Foco                                |
| :------------- | :---------------------------------- | :----------------------------------------------------------------------------------------------- | :---------------------------------- |
| **POST** | `/access-log`                     | Recebe logs de qualquer aplicação cliente (Fire-and-Forget, status 202). Requer `X-API-KEY`. | **Ingestão de Dados**        |
| **GET**  | `/stats/{tenant_id}/daily-access` | Devolve estatísticas de uso (contagem de ações) para o Front-end. Requer `X-API-KEY`.       | **Motivação/Estatísticas** |

## ⚙️ Setup Local (Usando Docker)

### 1. Pre-requisitos

* Docker e Docker Compose instalados.
* Python 3.x (para o script de Back-office).

### 2. Iniciando os Serviços

Abra o terminal na raiz do projeto (`mylogs/`) e execute:

```bash
docker-compose up --build -d
```
