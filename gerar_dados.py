import random
from datetime import date, timedelta
from pathlib import Path
import pandas as pd

PASTA_DADOS = Path(__file__).parent / "dados"

# produto: (categoria, preço unitário, vendas médias/dia, estoque atual, estoque mínimo, prazo de reposição em dias)
CATALOGO = {
    "Teclado Mecânico": ("Periféricos", 320.0, 3.0, 40, 20, 10),
    "Mouse Gamer": ("Periféricos", 150.0, 5.0, 25, 30, 7),
    "Webcam Full HD": ("Periféricos", 280.0, 1.5, 60, 15, 15),
    "Headset USB": ("Áudio", 210.0, 2.5, 18, 15, 12),
    "Caixa de Som Bluetooth": ("Áudio", 180.0, 2.0, 70, 20, 8),
    "Microfone Condensador": ("Áudio", 390.0, 0.8, 22, 10, 20),
    "Monitor 24 pol": ("Monitores", 980.0, 1.2, 15, 8, 20),
    "Monitor 27 pol": ("Monitores", 1450.0, 0.7, 9, 6, 25),
    "Hub USB-C": ("Acessórios", 120.0, 4.0, 90, 40, 6),
    "Cabo HDMI": ("Acessórios", 35.0, 6.0, 200, 80, 5),
    "Mousepad Grande": ("Acessórios", 60.0, 3.5, 12, 25, 6),
    "Suporte para Notebook": ("Acessórios", 95.0, 2.2, 55, 20, 9),
}


INICIO = date(2026, 1, 1)
FIM = date(2026, 12, 1)


def gerar_vendas() -> pd.DataFrame:
    """Cria uma linha por (dia, produto) com quantidade vendida."""
    sorteio = random.Random(42)
    linhas = []
    dia = INICIO
    while dia <= FIM:
        for produto, (categoria, preco, media, *_) in CATALOGO.items():
            # Black Friday: vendas dobram no fim de novembro
            fator = 2.0 if date(2026, 11, 20) <= dia <= date(2026, 11, 30) else 1.0
            quantidade = max(0, round(sorteio.gauss(media * fator, media * 0.4)))
            if quantidade:
                linhas.append({
                    "data": dia.isoformat(),
                    "produto": produto,
                    "categoria": categoria,
                    "quantidade": quantidade,
                    "preco_unitario": preco,
                })
        dia += timedelta(days=1)
    return pd.DataFrame(linhas)


def gerar_estoque() -> pd.DataFrame:
    """Cria a posição atual de estoque de cada produto."""
    return pd.DataFrame([
        {
            "produto": produto,
            "estoque_atual": estoque,
            "estoque_minimo": minimo,
            "prazo_reposicao_dias": prazo,
        }
        for produto, (_, _, _, estoque, minimo, prazo) in CATALOGO.items()
    ])


if __name__ == "__main__":
    PASTA_DADOS.mkdir(exist_ok=True)
    vendas = gerar_vendas()
    vendas.to_csv(PASTA_DADOS / "vendas.csv", index=False)
    gerar_estoque().to_csv(PASTA_DADOS / "estoque.csv", index=False)
    print(f"vendas.csv: {len(vendas)} linhas | estoque.csv: {len(CATALOGO)} produtos")
