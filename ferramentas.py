import unicodedata
from pathlib import Path
from typing import Type
import pandas as pd
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

PASTA_DADOS = Path(__file__).parent / "dados"


def carregar_vendas() -> pd.DataFrame:
    """Lê vendas.csv e calcula a coluna `faturamento`."""
    vendas = pd.read_csv(PASTA_DADOS / "vendas.csv", parse_dates=["data"])
    vendas["faturamento"] = vendas["quantidade"] * vendas["preco_unitario"]
    vendas["mes"] = vendas["data"].dt.strftime("%Y-%m")
    return vendas


def carregar_estoque() -> pd.DataFrame:
    """Lê estoque.csv."""
    return pd.read_csv(PASTA_DADOS / "estoque.csv")


def normalizar(texto: str) -> str:
    """Minúsculas e sem acentos, para comparar nomes de forma tolerante."""
    sem_acento = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in sem_acento if not unicodedata.combining(c)).lower().strip()


def encontrar_produto(nome: str, produtos: list[str]) -> str | None:
    """Acha o produto cujo nome contém o texto buscado (ex: 'mouse')."""
    busca = normalizar(nome)
    for produto in produtos:
        if busca == normalizar(produto):
            return produto
    for produto in produtos:
        if busca and busca in normalizar(produto):
            return produto
    return None


def formatar_reais(valor: float) -> str:
    """Formata 1234.5 como 'R$ 1.234,50'."""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def filtrar_periodo(vendas: pd.DataFrame, mes: str) -> pd.DataFrame | str:
    """Filtra por 'AAAA-MM' (ou 'todos'). Devolve texto de erro se inválido."""
    if normalizar(mes) in ("todos", "todo", "tudo", ""):
        return vendas
    filtradas = vendas[vendas["mes"] == mes.strip()]
    if filtradas.empty:
        meses = ", ".join(sorted(vendas["mes"].unique()))
        return f"Mês '{mes}' sem dados. Use o formato AAAA-MM. Meses disponíveis: {meses}."
    return filtradas



# ----------------------------------------------------------------------
# Ferramenta 1: resumo de vendas
# ----------------------------------------------------------------------
class ResumoVendasInput(BaseModel):
    mes: str = Field(description="Mês no formato AAAA-MM (ex.: 2026-10) ou 'todos'")
    categoria: str = Field(
        default="todas",
        description="Categoria: Periféricos, Áudio, Monitores, Acessórios ou 'todas'")


class ResumoVendasTool(BaseTool):
    name: str = "resumir_vendas"
    description: str = (
        "Calcula faturamento total, unidades vendidas e número de produtos "
        "de um mês (AAAA-MM ou 'todos'), opcionalmente filtrando por categoria. "
        "Use para perguntas sobre totais e comparações entre meses ou categorias. "
        "NÃO use para saber estoque. Os dados são simulados."
    )
    args_schema: Type[BaseModel] = ResumoVendasInput

    def _run(self, mes: str, categoria: str = "todas") -> str:
        try:
            vendas = filtrar_periodo(carregar_vendas(), mes)
            if isinstance(vendas, str):
                return vendas
            if normalizar(categoria) not in ("todas", "todos", ""):
                vendas = vendas[vendas["categoria"].map(normalizar) == normalizar(categoria)]
                if vendas.empty:
                    return f"Categoria '{categoria}' não encontrada."
            return (
                f"Período {mes} | categoria {categoria}: "
                f"faturamento {formatar_reais(vendas['faturamento'].sum())}, "
                f"{int(vendas['quantidade'].sum())} unidades, "
                f"{vendas['produto'].nunique()} produtos (dados simulados)."
            )
        except Exception as erro:  
            return f"Falha ao resumir vendas: {erro}"



# ----------------------------------------------------------------------
# Ferramenta 2: Ranking de produtos
# ----------------------------------------------------------------------
class RankingInput(BaseModel):
    mes: str = Field(description="Mês no formato AAAA-MM ou 'todos'")
    criterio: str = Field(
        default="faturamento",
        description="'faturamento' (R$) ou 'unidades' (quantidade vendida)"
    )
    top_n: int = Field(default=3, description="Quantos produtos listar (1 a 12)")


class RankingProdutosTool(BaseTool):
    name: str = "ranking_produtos"
    description: str = (
        "Lista os produtos mais vendidos de um mês (AAAA-MM ou 'todos'), "
        "ordenados por 'faturamento' ou 'unidades'. Use para descobrir "
        "campeões de venda. NÃO informa estoque. Os dados são simulados."
    )
    args_schema: Type[BaseModel] = RankingInput

    def _run(self, mes: str, criterio: str = "faturamento", top_n: int = 3) -> str:
        try:
            vendas = filtrar_periodo(carregar_vendas(), mes)
            if isinstance(vendas, str):
                return vendas
            coluna = "quantidade" if normalizar(criterio).startswith("unid") else "faturamento"
            top_n = max(1, min(int(top_n), 12))
            ranking = (
                vendas.groupby("produto")[coluna].sum().sort_values(ascending=False).head(top_n)
            )
            linhas = [
                f"{pos}. {produto}: "
                + (f"{int(valor)} unidades" if coluna == "quantidade" else formatar_reais(valor))
                for pos, (produto, valor) in enumerate(ranking.items(), start=1)
            ]
            return f"Top {top_n} por {coluna} em {mes} (dados simulados):\n" + "\n".join(linhas)
        except Exception as erro:
            return f"Falha ao montar o ranking: {erro}"



# ----------------------------------------------------------------------
# Ferramenta 3: Consulta de estoque
# ----------------------------------------------------------------------
class EstoqueInput(BaseModel):
    produto: str = Field(description="Nome (ou parte do nome) do produto, ex.: 'mouse'")


class ConsultaEstoqueTool(BaseTool):
    name: str = "consultar_estoque"
    description: str = (
        "Consulta estoque atual, estoque mínimo e prazo de reposição "
        "de UM produto pelo nome. NÃO calcula vendas nem recomendações "
        "de compra. Os dados são simulados."
    )
    args_schema: Type[BaseModel] = EstoqueInput

    def _run(self, produto: str) -> str:
        try:
            estoque = carregar_estoque()
            nome = encontrar_produto(produto, estoque["produto"].tolist())
            if nome is None:
                return f"Produto '{produto}' não encontrado no estoque."
            linha = estoque[estoque["produto"] == nome].iloc[0]
            return (
                f"{nome}: estoque atual {int(linha['estoque_atual'])} un., "
                f"mínimo {int(linha['estoque_minimo'])} un., "
                f"prazo de reposição {int(linha['prazo_reposicao_dias'])} dias (simulado)."
            )
        except Exception as erro:
            return f"Falha ao consultar estoque: {erro}"
