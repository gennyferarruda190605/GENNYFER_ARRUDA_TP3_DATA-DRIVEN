# 📊 Agente Analista de Vendas (LangChain + ReAct + Memória)

> ⚠️ Todos os dados são **simulados** (`gerar_dados.py`, 01/01/2026 a 01/12/2026), gerados com auxílio da ferramenta de IA (Citada no final deste documento).

---

## 1. Problema e solução

**Problema.** O gestor de uma loja precisa responder perguntas como *"quais produtos mais venderam em novembro e algum está para acabar?"*. Hoje isso exige abrir planilhas, filtrar o mês, ordenar, procurar o estoque de cada produto e comparar com o mínimo.

**Solução.** Um agente em linguagem natural que usa 3 ferramentas sobre arquivos CSV:

| Ferramenta | Função |
|---|---|
| `resumir_vendas` | Faturamento, unidades e nº de produtos de um mês/categoria |
| `ranking_produtos` | Top N produtos por faturamento ou unidades |
| `consultar_estoque` | Estoque atual, mínimo e prazo de reposição de um produto |

### Arquitetura

```
Usuário ─► app.py (Streamlit) ─► agente.py ── LLM gpt-oss-20b (Groq)
                                     │
                    ┌────────────────┼──────────────────┐
              ferramentas.py     memoria.py        create_agent
              (3 BaseTool,       (InMemorySaver +  (ciclo ReAct:
               pandas + CSV)      buffer window)    decisão→ação→observação)
```

* **ReAct**: `create_agent` repete *decisão → chamada de tool → observação → nova decisão* até ter dados suficientes. Na interface, o expander "🔎 Raciocínio do agente" mostra cada ação e observação.
* **Memória**: `InMemorySaver` guarda o histórico por `thread_id`, o middleware `buffer_window` mantém só os últimos 4 turnos para controlar tokens/custo.
* **Boas práticas**: módulos separados, ferramentas que devolvem texto de erro em vez de quebrar e interface que avisa quando a consulta ao agente falha.


## 2. Como executar

Pré-requisito: Python 3.11+ e uma chave gratuita da [Groq](https://console.groq.com).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python gerar_dados.py                      # (os CSVs já acompanham o projeto)
Copy-Item .env.example .env                # depois edite o .env e cole sua chave
python -m streamlit run app.py
```

Outros comandos:

```powershell
python testar_casos_de_uso.py   # executa os 4 casos de uso no terminal (precisa da chave)
```

---

## 3. Casos de uso testados

As observações são **saídas reais** das ferramentas. A resposta final em texto vem do LLM e
varia um pouco a cada execução.

| Caso | Pergunta | O que valida |
|---|---|---|
| 1. Consulta simples | "Qual foi o faturamento total de novembro de 2026?" | Uma ferramenta |
| 2. ReAct | "Quais os 3 produtos mais vendidos em novembro por unidades? Algum deles precisa de reposição?" | **Encadeamento de ações** |
| 3. Memória | "Faturamento da categoria Áudio em outubro?" → "E em novembro?" → "Qual dos dois foi melhor?" | **Histórico** |
| 4. Erro | "Quanto tenho em estoque de geladeira?" | **Produto inexistente** |

**Caso 1 | Consulta simples** — O agente chamou `resumir_vendas` e informou R$ 268.960,00.

**Caso 2 | Encadeamento ReAct** - Com uma única pergunta, o agente chamou `ranking_produtos` e, a partir dos três nomes observados, chamou `consultar_estoque` uma vez para cada produto. Concluiu que só o **Mouse Gamer** precisa de reposição (25 unidades, mínimo 30).

**Caso 3 | Memória conversacional** — Em "E em novembro?" o agente recuperou a categoria do histórico. A última pergunta foi respondida **sem chamar ferramenta**, comparando os valores já lembrados.

**Caso 4 | Tratamento de erro (produto inexistente)** — o agente informou que o produto não existe, sem inventar um número.

### Saída real da execução (`python testar_casos_de_uso.py`)

```text
----------------------------------------------------------------------
Consulta simples
----------------------------------------------------------------------

Usuário: Qual foi o faturamento total de novembro de 2026?
  [Ação] resumir_vendas({'mes': '2026-11'})
  [Observação] Período 2026-11 | categoria todas: faturamento R$ 268.960,00, 1312 unidades, 12 produtos (dados simulados).
Agente: O faturamento total de novembro de 2026 foi de **R$ 268.960,00** (dados simulados que cobrem o período de 01/01/2026 a 01/12/2026).

----------------------------------------------------------------------
Encadeamento ReAct (ranking -> estoque -> reposição)
----------------------------------------------------------------------

Usuário: Quais os 3 produtos mais vendidos em novembro por unidades? Algum deles precisa de reposição?
  [Ação] ranking_produtos({'criterio': 'unidades', 'mes': '2026-11', 'top_n': 3})
  [Observação] Top 3 por quantidade em 2026-11 (dados simulados):
1. Cabo HDMI: 251 unidades
2. Mouse Gamer: 192 unidades
3. Hub USB-C: 155 unidades
  [Ação] consultar_estoque({'produto': 'Cabo HDMI'})
  [Observação] Cabo HDMI: estoque atual 200 un., mínimo 80 un., prazo de reposição 5 dias (simulado).
  [Ação] consultar_estoque({'produto': 'Mouse Gamer'})
  [Observação] Mouse Gamer: estoque atual 25 un., mínimo 30 un., prazo de reposição 7 dias (simulado).
  [Ação] consultar_estoque({'produto': 'Hub USB-C'})
  [Observação] Hub USB-C: estoque atual 90 un., mínimo 40 un., prazo de reposição 6 dias (simulado).
Agente: **Top 3 produtos mais vendidos em novembro (por unidades)**  
| Rank | Produto          | Unidades vendidas |
|------|------------------|-------------------|
| 1    | Cabo HDMI        | 251 unidades |
| 2    | Mouse Gamer      | 192 unidades |
| 3    | Hub USB‑C        | 155 unidades |

**Verificação de estoque**

| Produto          | Estoque atual | Estoque mínimo | Precisa de reposição? |
|------------------|---------------|----------------|-----------------------|
| Cabo HDMI        | 200 un.       | 80 un.         | **Não** |
| Mouse Gamer      | 25 un.        | 30 un.         | **Sim** |
| Hub USB‑C        | 90 un.        | 40 un.         | **Não** |

*Os dados são simulados e cobrem o período de 01/01/2026 a 01/12/2026.*

**Recomendação objetiva**  
Recomendo iniciar a reposição do **Mouse Gamer** imediatamente, pois o estoque atual está abaixo do mínimo exigido. Isso garantirá que o produto continue disponível para atender à demanda de novembro.

----------------------------------------------------------------------
Memória conversacional
----------------------------------------------------------------------

Usuário: Qual o faturamento da categoria Áudio em outubro de 2026?
  [Ação] resumir_vendas({'categoria': 'Áudio', 'mes': '2026-10'})
  [Observação] Período 2026-10 | categoria Áudio: faturamento R$ 38.790,00, 170 unidades, 3 produtos (dados simulados).
Agente: O faturamento da categoria **Áudio** em outubro de 2026 foi de **R$ 38.790,00** (170 unidades vendidas, 3 produtos).  
> *Observação: esses valores são simulados e cobrem o período de 01/01/2026 a 01/12/2026.*

Usuário: E em novembro?
  [Ação] resumir_vendas({'categoria': 'Áudio', 'mes': '2026-11'})
  [Observação] Período 2026-11 | categoria Áudio: faturamento R$ 49.380,00, 217 unidades, 3 produtos (dados simulados).
Agente: Em **novembro de 2026**, a categoria **Áudio** gerou **R$ 49.380,00** de faturamento (217 unidades vendidas, 3 produtos).  
> *Observação: esses valores são simulados e cobrem o período de 01/01/2026 a 01/12/2026.*

Usuário: Qual dos dois meses foi melhor?
Agente: O mês **melhor** foi **novembro de 2026**, com faturamento de **R$ 49.380,00** (versus R$ 38.790,00 em outubro).  

**Recomendação objetiva:**  
- Analise os fatores que impulsionaram as vendas em novembro (promoções, lançamentos, sazonalidade) e aplique estratégias semelhantes em outubro ou em outros períodos de baixa.  
- Mantenha o estoque de produtos que tiveram maior desempenho em novembro para evitar rupturas.  

> *Observação: os valores são simulados e cobrem o período de 01/01/2026 a 01/12/2026.*

----------------------------------------------------------------------
Tratamento de erro (produto inexistente)
----------------------------------------------------------------------

Usuário: Quanto tenho em estoque de geladeira?
  [Ação] consultar_estoque({'produto': 'geladeira'})
  [Observação] Produto 'geladeira' não encontrado no estoque.
Agente: Desculpe, mas não encontrei nenhum produto chamado **geladeira** no nosso estoque simulado (dados disponíveis de 01/01/2026 a 01/12/2026).  

Pode ser que o nome esteja incompleto ou que o item não esteja cadastrado na loja. Se você tiver outra descrição ou quiser verificar produtos relacionados (por exemplo, “geladeira” em um nome mais longo ou “geladeira” dentro de uma categoria específica), me avise que eu faço a busca novamente.
```

---

## 4. Reflexão: agente × abordagem manual

**Sem o agente**: Usando como exemplo, como seria para responder o caso 2. Abrir `vendas.csv`, filtrar novembro, agrupar por produto, ordenar por unidades, abrir `estoque.csv`, procurar cada um dos produtos e comparar o estoque atual com o mínimo — ou escrever um script pandas novo para cada pergunta. Perguntas de acompanhamento ("e em novembro?") obrigam a
repetir o processo.

**Com o agente**: O gestor faz uma pergunta em português, o LLM escolhe as ferramentas, encadeia os resultados e explica a conclusão. As consultas e os cálculos ficam em código Python, e o LLM só decide o que chamar e como explicar, assim os números não são inventados. A memória evita repetir contexto, e o painel de raciocínio permite auditar cada passo.

**Limitações.** Cada ciclo ReAct custa tempo e tokens. O LLM pode escolher uma ferramenta errada (por isso as descrições dizem quando *não* usar), a janela de 4 turnos esquece conversas antigas, a memória é em RAM e se perde ao reiniciar e os dados são simulados.

---

## 5. Uso de IA e fontes

*  Neste projeto foi utilizado a ferramenta de IA  **Claude Code (Anthropic, modelo Claude Sonnet 5.5)**, como apoio na escrita de alguns códigos, na revisão ortográfica e para complementar possíveis lacunas deste documento.
