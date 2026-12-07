from agente import criar_agente, perguntar

ARQUIVO_SAIDA = "saida_casos.txt"

CASOS = {
    "Consulta simples": [
        "Qual foi o faturamento total de novembro de 2026?"
    ],
    "Encadeamento ReAct (ranking -> estoque -> reposição)": [
        "Quais os 3 produtos mais vendidos em novembro por unidades? "
        "Algum deles precisa de reposição?"
    ],
    "Memória conversacional": [
        "Qual o faturamento da categoria Áudio em outubro de 2026?",
        "E em novembro?",
        "Qual dos dois meses foi melhor?"
    ],
    "Tratamento de erro (produto inexistente)": [
        "Quanto tenho em estoque de geladeira?"
    ]
}


def main() -> None:
    agente = criar_agente()

    with open(ARQUIVO_SAIDA, "w", encoding="utf-8") as arquivo:

        def emitir(texto: str = "") -> None:
            print(texto)
            arquivo.write(texto + "\n")

        for titulo, perguntas in CASOS.items():
            emitir()
            emitir("-" * 70)
            emitir(titulo)
            emitir("-" * 70)
            for pergunta in perguntas:
                retorno = perguntar(agente, pergunta, thread_id=titulo)
                emitir()
                emitir(f"Usuário: {pergunta}")
                for passo in retorno["passos"]:
                    if passo["tipo"] == "acao":
                        emitir(f"  [Ação] {passo['ferramenta']}({passo['argumentos']})")
                    else:
                        emitir(f"  [Observação] {passo['texto']}")
                emitir(f"Agente: {retorno['resposta']}")
    print(f"Saída salva em {ARQUIVO_SAIDA}")


if __name__ == "__main__":
    main()
