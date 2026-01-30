from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class OperadoraBase(BaseModel):
    cnpj: str
    razao_social: str
    modalidade: Optional[str] = None
    uf: str

class Operadora(OperadoraBase):
    operadora_id: int
    data_criacao: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class DespesaConsolidada(BaseModel):
    despesa_id: int
    operadora_id: int
    descricao_despesa: str
    trimestre: int
    ano: int
    valor_despesas: float
    data_criacao: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class Estatisticas(BaseModel):
    total_despesas: float
    media_despesas: float
    quantidade_operadoras: int
    quantidade_despesas: int
    top_5_operadoras: List[dict]
    
    class Config:
        from_attributes = True

class PaginacaoResponse(BaseModel):
    page: int
    limit: int
    total: int
    total_pages: int
    data: List[dict]
