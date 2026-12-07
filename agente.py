import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from ferramentas import ConsultaEstoqueTool, RankingProdutosTool, ResumoVendasTool
from memoria import buffer_window


load_dotenv()  


PROMPT_DO_SISTEMA = (
    "Você é um analista de vendas de uma loja de periféricos de informática. "
    "Responda sempre em português do Brasil. "
    "Regras: "
    "1. Nunca invente números: use sempre as ferramentas para obter dados. "
    "2. Se a pergunta exigir vários passos (ex.: descobrir os mais vendidos "
    "e depois verificar o estoque deles), chame as ferramentas em sequência, "
    "uma observação de cada vez, e use o resultado de uma para decidir a próxima. "
    "3. Se uma ferramenta devolver erro ou 'não encontrado', explique o problema "
    "ao usuário e não chute valores. "
    "4. Os dados são simulados e cobrem de 01/01/2026 a 01/12/2026; informe isso. "
    "5. Use o histórico da conversa para entender referências como "
    "'esse produto' ou 'o mesmo mês'. "
    "6. Termine com uma recomendação objetiva quando houver decisão a tomar."
)



def carregar_llm():
    """Configura o modelo gpt-oss-20b, servido pela Groq."""
    return ChatOpenAI(
        model="openai/gpt-oss-20b",
        api_key=os.environ["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1",
        temperature=0
    )


def criar_agente():
    """Junta modelo, ferramentas e memória. O create_agent executa o ciclo ReAct."""
    return create_agent(
        model=carregar_llm(),
        tools=[ResumoVendasTool(), RankingProdutosTool(), ConsultaEstoqueTool()],
        checkpointer=InMemorySaver(),  
        middleware=[buffer_window],     
        system_prompt=PROMPT_DO_SISTEMA
    )

def extrair_passos(mensagens: list) -> list[dict]:
    """Lista as ações e observações feitas para responder à última pergunta."""
    inicio = max(i for i, m in enumerate(mensagens) if m.type == "human")
    passos = []
    for mensagem in mensagens[inicio + 1:]:
        if mensagem.type == "ai" and getattr(mensagem, "tool_calls", None):
            for chamada in mensagem.tool_calls:
                passos.append({
                    "tipo": "acao",
                    "ferramenta": chamada["name"],
                    "argumentos": chamada["args"]
                })
        elif mensagem.type == "tool":
            passos.append({"tipo": "observacao", "texto": str(mensagem.content)})
    return passos


def perguntar(agente, pergunta: str, thread_id: str):
    """Envia a pergunta ao agente; o thread_id identifica a conversa na memória."""
    config = {"configurable": {"thread_id": thread_id}}
    resultado = agente.invoke(
        {"messages": [{"role": "user", "content": pergunta}]},
        config=config
    )
    mensagens = resultado["messages"]

    return {
        "resposta": str(mensagens[-1].content),
        "passos": extrair_passos(mensagens),
    }