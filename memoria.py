from langchain.agents.middleware import before_model
from langchain.messages import RemoveMessage
from langgraph.graph.message import REMOVE_ALL_MESSAGES


@before_model 
def buffer_window(state, runtime):
    """Mantém na memória apenas as últimas 4 perguntas e suas respostas."""
    mensagens = state["messages"]
    turnos = [i for i, m in enumerate(mensagens) if m.type == "human"]

    if len(turnos) > 4:
        return {
            "messages": [
                RemoveMessage(id=REMOVE_ALL_MESSAGES),
                *mensagens[turnos[-4]:]
            ]
        }