import uuid
import streamlit as st
from agente import criar_agente, perguntar

EXEMPLOS = [
    "Qual foi o faturamento de novembro de 2026?",
    "Quais os 3 produtos mais vendidos em novembro e algum precisa de reposição?",
    "E em outubro, qual foi o faturamento da mesma categoria do campeão?",
    "O Mousepad Grande está abaixo do estoque mínimo?"
]


# --------------------------------------------------------------------------------------------------
# Configuração Página e Título 
# --------------------------------------------------------------------------------------------------

st.set_page_config(page_title="Analista de Vendas", page_icon="📊")
st.title("📊 Agente Analista de Vendas")
st.caption("Dados simulados (01/01 a 01/12/2026). Pergunte sobre vendas, ranking e estoque.")


# --------------------------------------------------------------------------------------------------
# Cachê e Session State
# --------------------------------------------------------------------------------------------------
@st.cache_resource
def obter_agente():
    """Cria o agente uma única vez, para a memória não se perder."""
    return criar_agente()


def nova_conversa():
    """Limpa a tela e cria um novo thread_id (memória vazia)."""
    st.session_state.mensagens = []
    st.session_state.thread_id = str(uuid.uuid4())


if "mensagens" not in st.session_state:
    nova_conversa()


# --------------------------------------------------------------------------------------------------
# Barra Lateral
# --------------------------------------------------------------------------------------------------

with st.sidebar:
    st.header("Exemplos")
    for exemplo in EXEMPLOS:
        if st.button(exemplo, use_container_width=True):
            st.session_state.pergunta_pendente = exemplo
    st.divider()
    st.button("🗑️ Nova conversa", on_click=nova_conversa, use_container_width=True)
    st.caption(f"ID da Conversa: {st.session_state.thread_id[:8]}")



try:
    agente = obter_agente()
except Exception as erro:
    st.error(f"Não foi possível iniciar o agente: {erro}")
    st.stop()


def mostrar_passos(passos: list[dict]) -> None:
    """Exibe o ciclo ReAct: ação (tool + argumentos) e observação."""
    with st.expander(f"🔎 Raciocínio do agente ({sum(p['tipo'] == 'acao' for p in passos)} chamadas)"):
        for passo in passos:
            if passo["tipo"] == "acao":
                st.markdown(f"**Ação:** `{passo['ferramenta']}`")
                st.json(passo["argumentos"])
            else:
                st.markdown(f"**Observação:** {passo['texto']}")


# --------------------------------------------------------------------------------------------------
# Histórico das mensagens
# --------------------------------------------------------------------------------------------------

for msg in st.session_state.mensagens:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        if msg.get("passos"):
            mostrar_passos(msg["passos"])


# --------------------------------------------------------------------------------------------------
# Nova pergunta
# --------------------------------------------------------------------------------------------------
pergunta = st.chat_input("Digite sua pergunta") or st.session_state.pop("pergunta_pendente", None)

if pergunta:
    st.session_state.mensagens.append({"role": "user", "content": pergunta})
    st.chat_message("user").write(pergunta)

    with st.chat_message("assistant"):
        with st.spinner("Analisando os dados..."):
            try:
                retorno = perguntar(agente, pergunta, st.session_state.thread_id)
            except Exception:  
                retorno = {
                    "resposta": "Falha ao consultar o agente. Tente novamente.",
                    "passos": []
                }
        st.write(retorno["resposta"])
        if retorno["passos"]:
            mostrar_passos(retorno["passos"])

    st.session_state.mensagens.append({
        "role": "assistant",
        "content": retorno["resposta"],
        "passos": retorno["passos"]
    })
