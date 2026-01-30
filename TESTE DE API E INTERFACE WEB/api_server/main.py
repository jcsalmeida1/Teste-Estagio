from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from database import db
from models import PaginacaoResponse, Estatisticas
from typing import List, Dict, Any

# Criar app com documentação habilitada
app = FastAPI(
    title="API de Despesas de Operadoras",
    description="API para gerenciar despesas de operadoras de planos de saúde",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# GET /api/operadoras - Lista todas as operadoras com paginação
# ============================================================================
@app.get("/api/operadoras")
async def listar_operadoras(
    page: int = Query(1, ge=1, description="Número da página"),
    limit: int = Query(10, ge=1, le=100, description="Quantidade por página")
) -> PaginacaoResponse:
    """
    Lista todas as operadoras com paginação.
    
    Parâmetros:
    - **page**: Número da página (padrão: 1)
    - **limit**: Quantidade de registros por página (padrão: 10, máx: 100)
    """
    try:
        # Calcular offset
        offset = (page - 1) * limit
        
        # Contar total
        count_result = db.execute_single(
            "SELECT COUNT(*) as total FROM operadoras"
        )
        total = count_result['total'] if count_result else 0
        
        # Buscar dados com paginação
        query = """
            SELECT 
                operadora_id,
                cnpj,
                razao_social,
                modalidade,
                uf,
                data_criacao
            FROM operadoras
            ORDER BY razao_social ASC
            LIMIT %s OFFSET %s
        """
        operadoras = db.execute_query(query, (limit, offset))
        
        # Calcular páginas totais
        total_pages = (total + limit - 1) // limit
        
        return PaginacaoResponse(
            page=page,
            limit=limit,
            total=total,
            total_pages=total_pages,
            data=operadoras
        )
    except Exception as e:
        return {"error": str(e)}

# ============================================================================
# GET /api/operadoras/{cnpj} - Detalhes de uma operadora específica
# ============================================================================
@app.get("/api/operadoras/{cnpj}")
async def detalhe_operadora(cnpj: str) -> Dict[str, Any]:
    """
    Retorna detalhes de uma operadora específica pelo CNPJ.
    """
    try:
        query = """
            SELECT 
                operadora_id,
                cnpj,
                razao_social,
                modalidade,
                uf,
                data_criacao
            FROM operadoras
            WHERE cnpj = %s
        """
        operadora = db.execute_single(query, (cnpj,))
        
        if not operadora:
            return {"error": "Operadora não encontrada", "cnpj": cnpj}
        
        # Adicionar estatísticas da operadora
        stats_query = """
            SELECT 
                COUNT(*) as total_despesas,
                SUM(valor_despesas) as total_gasto,
                AVG(valor_despesas) as media_despesa,
                MIN(valor_despesas) as menor_despesa,
                MAX(valor_despesas) as maior_despesa
            FROM despesas_consolidadas
            WHERE operadora_id = %s
        """
        stats = db.execute_single(stats_query, (operadora['operadora_id'],))
        
        return {
            **operadora,
            "estatisticas": stats
        }
    except Exception as e:
        return {"error": str(e)}

# ============================================================================
# GET /api/operadoras/{cnpj}/despesas - Histórico de despesas
# ============================================================================
@app.get("/api/operadoras/{cnpj}/despesas")
async def despesas_operadora(
    cnpj: str,
    ano: int = Query(None, ge=2000, le=2100, description="Filtro por ano"),
    trimestre: int = Query(None, ge=1, le=3, description="Filtro por trimestre"),
    page: int = Query(1, ge=1, description="Número da página"),
    limit: int = Query(20, ge=1, le=100, description="Quantidade por página")
) -> Dict[str, Any]:
    """
    Retorna histórico de despesas de uma operadora específica.
    
    Parâmetros opcionais:
    - **ano**: Filtrar por ano
    - **trimestre**: Filtrar por trimestre (1-3)
    - **page**: Número da página
    - **limit**: Quantidade por página
    """
    try:
        # Buscar operadora
        op_query = "SELECT operadora_id FROM operadoras WHERE cnpj = %s"
        operadora = db.execute_single(op_query, (cnpj,))
        
        if not operadora:
            return {"error": "Operadora não encontrada", "cnpj": cnpj}
        
        operadora_id = operadora['operadora_id']
        offset = (page - 1) * limit
        
        # Construir query com filtros opcionais
        filters = ["operadora_id = %s"]
        params = [operadora_id]
        
        if ano:
            filters.append("ano = %s")
            params.append(ano)
        
        if trimestre:
            filters.append("trimestre = %s")
            params.append(trimestre)
        
        where_clause = " AND ".join(filters)
        
        # Contar total
        count_query = f"SELECT COUNT(*) as total FROM despesas_consolidadas WHERE {where_clause}"
        count_result = db.execute_single(count_query, tuple(params))
        total = count_result['total'] if count_result else 0
        
        # Buscar despesas
        despesas_query = f"""
            SELECT 
                despesa_id,
                descricao_despesa,
                trimestre,
                ano,
                valor_despesas,
                data_criacao
            FROM despesas_consolidadas
            WHERE {where_clause}
            ORDER BY ano DESC, trimestre DESC
            LIMIT %s OFFSET %s
        """
        
        params.extend([limit, offset])
        despesas = db.execute_query(despesas_query, tuple(params))
        
        total_pages = (total + limit - 1) // limit
        
        return {
            "cnpj": cnpj,
            "operadora_id": operadora_id,
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": total_pages,
            "filtros": {
                "ano": ano,
                "trimestre": trimestre
            },
            "despesas": despesas
        }
    except Exception as e:
        return {"error": str(e)}

# ============================================================================
# GET /api/estatisticas - Estatísticas agregadas
# ============================================================================
@app.get("/api/estatisticas")
async def estatisticas() -> Dict[str, Any]:
    """
    Retorna estatísticas agregadas:
    - Total de despesas
    - Média de despesas
    - Quantidade de operadoras
    - Top 5 operadoras por despesa
    """
    try:
        # Estatísticas gerais
        stats_query = """
            SELECT 
                COUNT(DISTINCT dc.operadora_id) as quantidade_operadoras,
                COUNT(dc.despesa_id) as quantidade_despesas,
                SUM(dc.valor_despesas) as total_despesas,
                AVG(dc.valor_despesas) as media_despesas,
                MIN(dc.valor_despesas) as menor_despesa,
                MAX(dc.valor_despesas) as maior_despesa
            FROM despesas_consolidadas dc
        """
        stats = db.execute_single(stats_query)
        
        # Top 5 operadoras
        top5_query = """
            SELECT 
                o.operadora_id,
                o.cnpj,
                o.razao_social,
                o.uf,
                COUNT(dc.despesa_id) as quantidade_despesas,
                SUM(dc.valor_despesas) as total_despesas,
                AVG(dc.valor_despesas) as media_despesa
            FROM operadoras o
            LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
            GROUP BY o.operadora_id, o.cnpj, o.razao_social, o.uf
            ORDER BY total_despesas DESC
            LIMIT 5
        """
        top5 = db.execute_query(top5_query)
        
        # Despesas por estado
        estados_query = """
            SELECT 
                o.uf,
                COUNT(DISTINCT o.operadora_id) as quantidade_operadoras,
                COUNT(dc.despesa_id) as quantidade_despesas,
                SUM(dc.valor_despesas) as total_despesas,
                AVG(dc.valor_despesas) as media_despesa
            FROM operadoras o
            LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
            GROUP BY o.uf
            ORDER BY total_despesas DESC
        """
        por_estado = db.execute_query(estados_query)
        
        # Despesas por ano
        anos_query = """
            SELECT 
                ano,
                COUNT(DISTINCT operadora_id) as quantidade_operadoras,
                COUNT(despesa_id) as quantidade_despesas,
                SUM(valor_despesas) as total_despesas,
                AVG(valor_despesas) as media_despesa
            FROM despesas_consolidadas
            GROUP BY ano
            ORDER BY ano DESC
        """
        por_ano = db.execute_query(anos_query)
        
        return {
            "total_despesas": stats.get('total_despesas', 0),
            "media_despesas": stats.get('media_despesas', 0),
            "quantidade_operadoras": stats.get('quantidade_operadoras', 0),
            "quantidade_despesas": stats.get('quantidade_despesas', 0),
            "menor_despesa": stats.get('menor_despesa', 0),
            "maior_despesa": stats.get('maior_despesa', 0),
            "top_5_operadoras": top5,
            "despesas_por_estado": por_estado,
            "despesas_por_ano": por_ano
        }
    except Exception as e:
        return {"error": str(e)}

# Health check
@app.get("/api/health")
async def health_check():
    """Verifica se a API está funcionando"""
    return {"status": "ok"}

# Alias dos endpoints para compatibilidade
@app.get("/health")
async def health_check_root():
    """Verifica se a API está funcionando (root)"""
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
