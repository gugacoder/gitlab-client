#!/bin/bash

set -euo pipefail

[TODO: Função do script]

# Navegar para diretório raiz do projeto
cd "$(dirname "$0")"
[ -d "scripts" ] || cd ..

# Carregar .env base se existir
if [ -f ".env" ]; then
   set -a
   source .env
   set +a
fi

# Processar argumentos de linha de comando
while [[ $# -gt 0 ]]; do
   case $1 in
       -p|--production)
           ENVIRONMENT="production"
           shift
           ;;
       -d|--development)
           ENVIRONMENT="development"
           shift
           ;;
       *)
           echo "Argumento desconhecido: $1"
           echo "Use: $0 [-p|--production] [-d|--development]"
           exit 1
           ;;
   esac
done

# Carregar .env específico do ambiente se existir
if [ -n "${ENVIRONMENT:-}" ] && [ -f ".env.$ENVIRONMENT" ]; then
   set -a
   source ".env.$ENVIRONMENT"
   set +a
fi

# Ativar ambiente virtual se existir
if [ -d ".venv" ]; then
   source .venv/bin/activate
fi

[TODO: Implementar o algoritmo]