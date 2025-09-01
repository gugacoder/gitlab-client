"""
GitLab Client Module

Cliente para conectar ao GitLab e listar arquivos recursivamente.
Implementação com HTTP requests direto.
"""

import logging
import requests
import json
from typing import List, Dict, Any, Optional
from urllib.parse import quote


class GitlabClient:
    """Cliente para conectar ao GitLab e listar arquivos recursivamente."""
    
    def __init__(self, url: str, token: str, project_id: str):
        """
        Inicializa o cliente GitLab.
        
        Args:
            url: URL base do GitLab
            token: Token de autenticação
            project_id: ID ou path do projeto
        """
        self.url = url.rstrip('/')
        self.token = token
        self.project_id = project_id
        self.project_path = None
        self._session = self._create_session()
        
    def _create_session(self) -> requests.Session:
        """Cria sessão HTTP configurada."""
        session = requests.Session()
        session.headers.update({
            'PRIVATE-TOKEN': self.token
        })
        return session
        
    def connect(self) -> bool:
        """
        Conecta ao GitLab e valida as credenciais.
        
        Returns:
            True se conectado com sucesso, False caso contrário
        """
        try:
            # Validar conexão básica
            url = f"{self.url}/api/v4/user"
            response = self._session.get(url, timeout=10)
            response.raise_for_status()
            
            # Obter informações do projeto
            project_info = self._get_project_info()
            if not project_info:
                return False
                
            self.project_path = project_info.get('path_with_namespace', self.project_id)
            project_name = project_info.get('name', 'Unknown')
            
            logging.info(f"Conectado ao GitLab - Projeto: {project_name}")
            return True
            
        except Exception as e:
            logging.error(f"Erro ao conectar ao GitLab: {e}")
            return False
    
    def _get_project_info(self) -> Optional[Dict[str, Any]]:
        """Obtém informações do projeto."""
        try:
            if self.project_id.isdigit():
                # Se é ID numérico, buscar diretamente
                url = f"{self.url}/api/v4/projects/{self.project_id}"
            else:
                # Se é path, buscar por path
                encoded_path = quote(self.project_id, safe='')
                url = f"{self.url}/api/v4/projects/{encoded_path}"
                
            response = self._session.get(url, timeout=30)
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logging.error(f"Erro ao buscar informações do projeto: {e}")
            return None
    
    def list_files_recursive(self, folder_path: str, branch: str = "main") -> List[Dict[str, Any]]:
        """
        Lista recursivamente todos os arquivos de uma pasta no GitLab.
        
        Args:
            folder_path: Caminho da pasta no repositório
            branch: Branch a ser usado (padrão: main)
            
        Returns:
            Lista de dicionários com informações dos arquivos
        """
        files = []
        
        try:
            url = f"{self.url}/api/v4/projects/{self.project_id}/repository/tree"
            params = {
                "ref": branch,
                "per_page": 100,
                "recursive": True,
                "path": folder_path
            }
            
            response = self._session.get(url, params=params, timeout=30)
            response.raise_for_status()
            items = response.json()
            
            # Buscar todas as páginas se necessário
            while len(items) == 100:  # Assumindo que 100 é o limite por página
                params["page"] = params.get("page", 1) + 1
                response = self._session.get(url, params=params, timeout=30)
                response.raise_for_status()
                page_items = response.json()
                if not page_items:
                    break
                items.extend(page_items)
            
            # Filtra apenas arquivos (blobs), não diretórios
            # Exclui arquivos problemáticos como .gitkeep
            for item in items:
                if item['type'] == 'blob' and not item['name'].startswith('.git'):
                    files.append({
                        'path': item['path'],
                        'name': item['name'],
                        'id': item['id'],
                        'size': item.get('size', 0)
                    })
            
            logging.info(f"Encontrados {len(files)} arquivos na pasta '{folder_path}'")
            return files
            
        except Exception as e:
            logging.error(f"Erro ao listar arquivos da pasta '{folder_path}': {e}")
            return []
    
    def download_file(self, file_path: str, branch: str = "main") -> Optional[bytes]:
        """
        Baixa o conteúdo de um arquivo do GitLab usando URL raw.
        
        Args:
            file_path: Caminho do arquivo no repositório
            branch: Branch a ser usado (padrão: main)
            
        Returns:
            Conteúdo do arquivo em bytes ou None se erro
        """
        try:
            # Usar URL raw para download direto
            encoded_path = quote(file_path, safe='/')
            
            if self.project_path:
                # URL raw: /{project_path}/-/raw/{ref}/{file_path}
                url = f"{self.url}/{self.project_path}/-/raw/{branch}/{encoded_path}"
            else:
                # Fallback usando API
                url = f"{self.url}/api/v4/projects/{self.project_id}/repository/files/{quote(file_path, safe='')}/raw"
                params = {"ref": branch}
                response = self._session.get(url, params=params, timeout=60)
                response.raise_for_status()
                return response.content
            
            response = self._session.get(url, timeout=60)
            response.raise_for_status()
            
            logging.debug(f"Arquivo baixado: {file_path} ({len(response.content)} bytes)")
            return response.content
            
        except Exception as e:
            logging.error(f"Erro ao baixar arquivo '{file_path}': {e}")
            return None