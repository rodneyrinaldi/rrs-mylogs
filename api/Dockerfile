# Use uma imagem oficial do Python para a API
FROM python:3.11-slim

# Define o diretorio de trabalho dentro do container
WORKDIR /app

# Copia o arquivo de requisitos e instala as dependencias
# Esta etapa utiliza o cache do Docker de forma eficiente
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o restante do codigo da aplicacao (incluindo main.py)
COPY . .

# Expõe a porta que o Uvicorn irá usar
EXPOSE 8000

# Comando para rodar a aplicacao (Uvicorn - ASGI)
# Garante que a aplicação FastAPI (app) no arquivo main.py seja iniciada
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]