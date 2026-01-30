import mysql.connector
from typing import Dict, Any
from config import DB_CONFIG

class Database:
    def __init__(self):
        self.config = DB_CONFIG
    
    def get_connection(self):
        """Cria uma conexão com o banco de dados"""
        return mysql.connector.connect(**self.config)
    
    def execute_query(self, query: str, params: tuple = None) -> list:
        """Executa uma query e retorna os resultados"""
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            result = cursor.fetchall()
            conn.commit()
            return result
        finally:
            cursor.close()
            conn.close()
    
    def execute_single(self, query: str, params: tuple = None) -> Dict[str, Any]:
        """Executa uma query e retorna um único resultado"""
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            result = cursor.fetchone()
            conn.commit()
            return result
        finally:
            cursor.close()
            conn.close()
    
    def execute_update(self, query: str, params: tuple = None) -> int:
        """Executa um INSERT/UPDATE/DELETE e retorna o número de linhas afetadas"""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            conn.commit()
            return cursor.rowcount
        finally:
            cursor.close()
            conn.close()

# Instância global
db = Database()
