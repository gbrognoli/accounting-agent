# Aula 2 — O Agent Loop: Percepção, Raciocínio e Ação, Estado e Critérios de Encerramento

> *Engenharia de Agentes em Produção · I2A2 Brasil · Série IA para Experts*  
> *Versão de referência da aula: `AccountingAgent 0.2`*

---

## 1. Pipeline Básico no LangChain (Chain)

```python
from langchain_core.output_parsers import StrOutputParser

chain = prompt | llm | StrOutputParser()
```

- O operador `|` encadeia componentes (`entrada (dict) → prompt → modelo → parser → saída (str)`).
- Toda chain responde a `.invoke()`, `.batch()` e `.stream()`.
- **Diferença para o agente:** a chain roda uma única vez; o agente repete chamadas dentro de um **loop** até haver motivo para parar.

---

## 2. Engenharia de Prompts para Agentes

### Estrutura mínima de um prompt
| Parte | Pergunta que responde | Exemplo no `AccountingAgent` |
| --- | --- | --- |
| **Contexto** | Qual é a situação? | Lançamentos contábeis de uma empresa pequena |
| **Papel** | Quem o modelo deve ser? | Contador que classifica operações |
| **Instrução** | O que fazer, e em que passos? | Escolher a conta de débito e a de crédito |
| **Entrada** | Quais dados processar? | `"Conta de luz, R$ 890,00"` |
| **Formato** | Como responder? | JSON com débito, crédito e valor |

### Boas práticas essenciais
1. **Separe instrução de dados:** use delimitadores (`###`, `"""` ou tags XML como `<instrucao>` / `<operacao>`) para mitigar *prompt injection*. **A saída de ferramentas entra no contexto e também deve ser tratada como dado.**
2. **Use placeholders (`{variavel}`):** no LangChain, variáveis faltantes geram erro; chaves JSON literais no template devem ser duplicadas (`{{` e `}}`).
3. **Dê exemplos** (*one-shot* / *few-shot*), **instrua positivamente** (diga o que fazer, não só o que proibir) e **peça saída estruturada** validável por código.
4. **Cuidados em produção:** não enviar informação sensível, validar sempre contra alucinações, proteger contra *prompt injection* e respeitar janela de contexto e orçamento de tokens (atenção a `reasoning.effort` em modelos com raciocínio como `gpt-6-luna`).

### Prompt base do `AccountingAgent` (Slide 25)
```text
### PAPEL
Você é o AccountingAgent, assistente contábil.

### OBJETIVO
Lançar uma operação por vez.

### REGRAS
1. Consulte o plano de contas antes de lançar.
2. Dê uma ação por vez e explique o raciocínio.
3. Só finalize depois de registrar o lançamento.
4. Responda só no formato abaixo.

### FORMATO
{"pensamento": "...", "acao": "...", ...}
```

---

## 3. O Agent Loop

> **Regra de ouro:** *O modelo propõe. O código valida.*  
> O `while` e as regras de parada ficam **no código**, nunca apenas no prompt.

### Ciclo de 4 passos (equivalente ao ReAct)
1. **Perceber** (*Pergunta e contexto*): recebe a tarefa, o contexto e o último resultado.
2. **Raciocinar** (*Thought*): o modelo decide o próximo passo.
3. **Agir** (*Action*): o código executa a ação/ferramenta pedida.
4. **Observar** (*Observation*): o resultado volta ao estado e ao contexto.

### Estrutura do loop em código (Slide 29)
```python
estado = Estado(objetivo=objetivo)

while estado.status == "em_andamento":
    decisao = decidir(estado)              # raciocinar: o modelo propõe
    resultado = executar(decisao)          # agir: o código executa
    estado.registrar(decisao, resultado)   # observar: atualiza o estado
    verificar_parada(estado)               # encerrar?
```

### Tipos de loop de agente
1. **ReAct:** execução iterativa de ferramentas.
2. **Evaluator-Optimizer:** verificação e reflexão com feedback.
3. **Human-in-the-loop:** pausa para confirmação/aprovação humana.
4. **Event-driven:** disparado por eventos/webhooks.
5. **Scheduled:** agendado ou de monitoramento.
6. **Planner-Executor:** planeja subtarefas, executa/delega e consolida resultados.

---

## 4. Estado, Contexto e Memória

| Conceito | O que é | Onde vive |
| --- | --- | --- |
| **Estado** | Dados de controle da execução | No código, em um objeto |
| **Contexto** | O que o modelo enxerga em cada chamada (projeção do estado) | Montado a cada volta, dentro da janela de contexto |
| **Memória de curto prazo** | Histórico da sessão atual | No estado e no contexto |
| **Memória de longo prazo** | Conhecimento que persiste entre sessões | Em armazenamento externo |

### Modelo de Estado em Python (Slide 34)
```python
from dataclasses import dataclass, field

@dataclass
class Estado:
    objetivo: str
    passos: list = field(default_factory=list)
    iteracao: int = 0
    status: str = "em_andamento"
    motivo_parada: str | None = None

    def registrar(self, decisao, resultado):
        self.iteracao += 1
        self.passos.append((decisao, resultado))
```

---

## 5. Critérios de Encerramento e Tratamento de Erros

### Quem decide parar é o código (Slide 37)
```python
def verificar_parada(estado):
    if estado.iteracao >= MAX_ITERACOES:
        return "limite_de_iteracoes"
    if estado.repetiu_acao():
        return "sem_progresso"
    if estado.erros_seguidos >= MAX_ERROS:
        return "erros_repetidos"
    return None

# "finalizar" só vale com lançamento registrado
if decisao.acao == "finalizar" and estado.lancamento:
    estado.encerrar("concluido")
```

### 6 condições de parada
1. **Sucesso (Resposta final):** o modelo propõe finalizar **e** o código confirma que o objetivo foi atingido (há lançamento registrado e validado).
2. **Limite de iterações:** impede loop infinito e custo descontrolado.
3. **Orçamento:** limite de tokens, tempo ou custo por execução.
4. **Sem progresso:** a mesma ação se repete sem alterar o estado.
5. **Erro irrecuperável / erros repetidos:** contador de falhas consecutivas atingiu o limite ou erro sem recuperação.
6. **Aprovação humana:** pausa em pontos críticos ou bloqueios.

### Tratamento de erros dentro do loop (Slide 38)
- **Erro de ferramenta → Vira observação:** a falha volta ao modelo como texto para que ele possa corrigir ou tentar outro caminho.
- **Erro de formato → Valide e repita:** se a saída não seguir o formato esperado, o código rejeita e solicita nova tentativa (em número limitado).
- **Erro irrecuperável → Pare com motivo:** interrompe o loop, grava `motivo_parada` no estado e devolve o que foi feito até o momento.

---

## 6. Entregável da Aula 2 (`AccountingAgent 0.2`)

- Implementar a classe `Estado` (`objetivo`, `passos`, `iteracao`, `status`, `motivo_parada`, `lancamento`, `erros_seguidos`).
- Implementar `verificar_parada` com limite de iterações, detecção de repetição (`sem_progresso`) e limite de erros seguidos.
- Converter falhas de ferramenta em observação e contar erros consecutivos.
- Testar todos os motivos de parada (inclusive com decisor roteirizado/testes unitários).
- *Nota:* Esta atividade semanal e os 3 notebooks da Aula 2 são **opcionais para prática**; as entregas obrigatórias são os desafios ao final de cada ciclo.

---

## 7. Notas Complementares da Transcrição (Esclarecimentos do Instrutor)

- **Como o agente avaliador corrigirá os desafios no GitHub (IMPORTANTE):**
  - O repositório no GitHub **precisa ser público** e ter a **licença MIT** (checada na validação).
  - Criar pastas por desafio dentro do repositório (ex.: `desafio-1`, `desafio-2`, ..., `desafio-5`), onde a IA avaliadora vai entrar para ler os arquivos e aplicar os critérios de avaliação; o 6º desafio é o projeto completo no repositório.
  - Não entregar os desafios caracteriza desistência (mesmo que a nota não seja máxima, entregar é obrigatório para a certificação junto com >= 75% de presença via questionários).
- **Prompts e portabilidade entre modelos:**
  - Prompts não são totalmente portáveis entre famílias de modelos (ex.: tags XML otimizadas para Claude podem se comportar diferente no GPT) — testar sempre no modelo alvo.
  - **Markdown** (`###`, listas numeradas) é um excelente formato nativo para estruturar prompts.
  - **Instruções positivas:** preferir dizer *o que fazer* em vez de usar negações ("não faça X"), devido ao mecanismo de atenção dos LLMs.
- **Controle de custo no `gpt-6-luna`:**
  - Ajustar `reasoning_effort` (ex.: `"low"` ou `"none"` quando suportado) em tarefas simples para evitar consumo excessivo de tokens de raciocínio (que contam como tokens de saída).
- **Compactação de contexto:**
  - Como cada volta do loop reenvia o contexto, usar técnicas de compactação/resumo quando o histórico crescer, evitando degradação de qualidade e estouro de custo/janela.
- **Flexibilidade de provedor LLM:**
  - Confirmado novamente que qualquer provedor compatível com LangChain (OpenAI, Gemini, Anthropic, OpenRouter, Groq ou modelo local) pode ser usado trocando apenas o pacote e a classe do chat model.
- **Andamento:** A Aula 2 avançou até o slide 32; os slides 33+ serão retomados na Aula 3.

