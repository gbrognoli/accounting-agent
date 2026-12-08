# Aula 1 — O que é um Agente Inteligente

> *Engenharia de Agentes em Produção · I2A2 Brasil · Série IA para Experts*  
> *Instrutor: Celso Azevedo (`celso@i2a2.org.br`)*  
> *Do MVP ao Sistema: hardening para produção real*

---

## 1. Visão Geral do Curso e Projeto Integrador

- **Projeto Integrador:** `AccountingAgent` (`MeuAssistenteContábil`)
  1. **Recebe:** Documentos fiscais, extraindo as informações.
  2. **Interpreta:** Identifica a natureza da operação e consulta o conhecimento contábil e fiscal.
  3. **Propõe:** Classificação contábil e lançamentos estruturados, com evidências e justificativa.
  4. **Valida:** Verifica as próprias decisões e informa o nível de confiança.
  5. **Aprova:** Solicita aprovação humana e registra todo o processo para auditoria.
  6. **Opera:** Exposto por uma API e executado em ambiente containerizado.

- **Princípio orientador do curso:**
  > *Não use um agente quando uma função determinística resolve o problema.*

### Os 6 Ciclos (24 aulas)

| Ciclo | Aulas | Tema |
| --- | --- | --- |
| **Ciclo 1** | 1–4 | Fundamentos de Agentes (LLM isolado → agent loop, tools e planning) |
| **Ciclo 2** | 5–8 | Tools, Skills e Contexto (ferramentas, skills, context engineering, saída estruturada) |
| **Ciclo 3** | 9–12 | Memória e Conhecimento (memória persistente, RAG e Knowledge Agent) |
| **Ciclo 4** | 13–16 | Multiagentes (supervisor, comunicação entre agentes e integração) |
| **Ciclo 5** | 17–20 | Harness, Segurança e Evaluation (ambiente controlado, segurança, observabilidade e avaliação) |
| **Ciclo 6** | 21–24 | Produção e Demo Day (API, human-in-the-loop, deploy e prova final) |

---

## 2. Conceitos Fundamentais (4 Formas de Usar um LLM)

| Dimensão | LLM | Chatbot | Workflow | Agente |
| --- | --- | --- | --- | --- |
| **Quem decide o fluxo** | Ninguém (1 chamada) | O usuário, a cada turno | O código | O LLM |
| **Usa ferramentas** | Não | Raramente | Sim, chamadas pelo código | Sim, escolhidas pelo LLM |
| **Estado** | Nenhum | Histórico da conversa | Definido no código | Mantido ao longo do loop |
| **Fonte de conhecimento** | Treinamento e prompt | Treinamento, prompt e histórico | Dados que o código busca | Ferramentas, consultadas quando preciso |
| **Previsibilidade** | Uma resposta por chamada | Boa | Alta | Menor (exige controles) |

### Ciclo do Agente (Agent Loop)

1. **Perceber:** recebe a tarefa e o contexto.
2. **Raciocinar:** o LLM decide o próximo passo.
3. **Agir:** pede uma ferramenta; o código a executa.
4. **Observar:** lê o resultado e atualiza a memória.

> Repete até atingir o critério de encerramento ou o limite de iterações.  
> **Agente = modelo (LLM) + ferramentas + camada de orquestração** (instruções, memória, planejamento e loop).

### Padrões de Arquitetura no Ciclo 1
- **ReAct:** Raciocina → escolhe ferramenta → observa resultado → decide próximo passo.
- **Planejamento explícito:** Gera as etapas antes de agir para não se perder em tarefas longas.

---

## 3. Estrutura Oficial do Projeto Python (Slide 37)

```text
accounting-agent/
├── pyproject.toml
├── README.md
├── .env.example
├── .gitignore
├── LICENSE
├── src/
│   └── accounting_agent/
│       ├── llm/
│       ├── agents/
│       ├── tools/
│       ├── skills/
│       └── config.py
├── tests/
└── docs/
```

### Regras de Engenharia do Projeto
1. Um ambiente virtual por projeto.
2. Segredos fora do código: `.env` no `.gitignore`.
3. Git desde o primeiro commit.
4. Repositório no GitHub (os desafios pedem o link).
5. Licença MIT.

---

## 4. Atividade entre as Aulas (Aula 1 → Aula 2)

1. Criar o repositório no GitHub com a estrutura oficial do projeto (licença MIT desde o primeiro commit).
2. Rodar a primeira chamada a um LLM dentro do projeto (usando LangChain).
3. Registrar os **três experimentos** em `docs/experimentos.md`:
   - **Experimento 1 — Repita a pergunta:** Faça a mesma pergunta duas vezes (em sessões/chamadas diferentes ou entre LLMs) e compare (as respostas podem variar pelo caráter probabilístico).
   - **Experimento 2 — Peça um dado externo:** Pergunte o saldo de uma conta bancária (o LLM não tem acesso e pode recusar ou inventar/alucinar uma resposta).
   - **Experimento 3 — Dê contexto:** Inclua o plano de contas no prompt e compare com a resposta sem contexto.
4. Responder ao questionário da Aula 1 (`academia.i2a2.org.br`, 10 questões, 3 tentativas, prazo de 30 dias — substitui lista de presença).

---

## 5. Notas Complementares da Transcrição (Esclarecimentos do Instrutor)

- **Repositório evolutivo único:** Um único repositório no GitHub por aluno (ou dupla de no máximo 2 pessoas), evoluindo o mesmo `AccountingAgent` ao longo de todos os 6 ciclos.
- **Linguagem obrigatória:** **Python** em todo o projeto (padronização para correção pelo agente avaliador e instrutor).
- **Provedores de LLM aceitos:** Além da OpenAI (usada nos exemplos), o instrutor confirmou que é válido usar alternativas gratuitas ou locais (como **OpenRouter**, **Groq** ou modelos locais via LM Studio, ex.: `Lume 4B` do CEIA/UFG), desde que seja um LLM real integrado via LangChain.
- **Diferença entre Agente, Sistema Agêntico e Harness:**
  - **Agente:** Modelo (LLM) + Prompt + Memória + Ferramentas + Loop.
  - **Sistema Agêntico:** Um ou mais agentes coordenados (ex.: supervisor + especialistas) que decompõem objetivos complexos.
  - **Harness:** A camada externa de governança ("armadura / parede celular") ao redor do agente — guardrails contra *prompt injection*, controle de chamadas, observabilidade (tokens, tempo), logs e auditoria.
- **Propriedade intelectual:** Todo o código entregue no curso e no Hackathon está sob **licença MIT** (domínio público).

