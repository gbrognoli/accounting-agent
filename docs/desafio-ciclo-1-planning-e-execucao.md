# Desafio do Ciclo 1: Planning e Execução

> **AccountingAgent 0.4** — o primeiro workflow agentic completo  
> *Engenharia de Agentes em Produção · I2A2 Brasil · Série IA para Experts*  
> *Ciclo 1 · Fundamentos de Agentes · Aula 4*

---

## Metadados do Desafio

| Campo | Detalhe |
| --- | --- |
| **Curso** | Engenharia de Agentes em Produção (I2A2 Brasil, Série IA para Experts) |
| **Ciclo** | 1 · Fundamentos de Agentes (aulas 1 a 4) |
| **Versão do projeto** | AccountingAgent 0.4 |
| **Trilha** | Prática: o agente precisa rodar de verdade |
| **Prazo de entrega** | De 25/11/2026 a 05/01/2027 |
| **O que entregar** | Repositório atualizado no GitHub e relatório do plano, com evidências de execução e o link do repositório anexados |

---

## 1. Objetivo

Ao final deste desafio, você terá o primeiro workflow agentic completo do **AccountingAgent**: um agente que recebe uma operação contábil simples, monta um plano, executa esse plano com ferramentas e entrega um lançamento contábil correto, **rodando de verdade**.

O desafio reúne o que foi visto no Ciclo 1:
- A diferença entre LLM, chatbot, workflow e agente (Aula 1);
- O *agent loop* (Aula 2);
- *Tools* e *function calling* (Aula 3);
- *Planning* e execução (Aula 4).

---

## 2. A Operação Contábil

Seu agente recebe a operação em texto livre, como um usuário a escreveria, e precisa descobrir sozinho quais contas movimentar.

### Operação obrigatória

- **Operação A:** Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária.

### Operações opcionais

Servem para testar se o seu fluxo generaliza. **Não substituem a Operação A.**

- **Operação B:** Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro.
- **Operação C:** Recebimento de R$ 1.200,00 de um cliente, referente a uma duplicata, depositado na conta bancária.

### Plano de contas simplificado

Use este plano de contas, criado só para o desafio. **O agente deve consultá-lo por meio de uma ferramenta, e não ter o plano copiado dentro do prompt.**

| Código | Conta | Grupo |
| --- | --- | --- |
| `1.1.1` | Caixa | Ativo |
| `1.1.2` | Bancos conta movimento | Ativo |
| `1.1.3` | Clientes (duplicatas a receber) | Ativo |
| `2.1.1` | Fornecedores | Passivo |
| `3.1.1` | Receita de serviços | Receita |
| `4.1.1` | Despesa com material de escritório | Despesa |
| `4.1.2` | Despesa com aluguel | Despesa |

---

## 3. O que o seu agente deve fazer

### Requisitos obrigatórios

1. **Receber** a operação em texto livre.
2. **Planejar antes de agir.** Gerar explicitamente um plano, em forma de lista ordenada de etapas, e registrá-lo no log.
3. **Executar o plano com ferramentas**, por *function calling*. No mínimo duas ferramentas (por exemplo: consultar o plano de contas e registrar o lançamento).
4. **Funcionar em um agent loop**, com critério de encerramento e limite máximo de iterações.
5. **Tratar falhas.** Se uma ferramenta falhar ou devolver um dado inválido, o agente reage (tenta de novo, ajusta o plano ou encerra com uma mensagem clara), sem travar e sem inventar resultado.
6. **Entregar o lançamento em partidas dobradas**, com contas de débito e de crédito do plano de contas, valor, histórico e uma justificativa curta.
7. **Validar com código determinístico.** O total de débitos deve ser igual ao de créditos e as contas devem existir no plano. É o princípio do curso: *não use um agente quando uma função determinística resolve o problema*.
8. **Rodar de verdade**, com um LLM real, usando o **LangChain** como framework base. Resposta fixa no código ou mockup não vale.

### Boas práticas do projeto

- Mantenha a estrutura do projeto apresentada na Aula 1.
- A chave de API fica fora do código: variável de ambiente, com o arquivo `.env` no `.gitignore`.
- Faça commits frequentes e inclua um `README` explicando como executar.
- Todo o código do curso é de domínio público, sob a licença MIT.
- Recomendamos marcar a versão final com a tag `v0.4`.

---

## 4. O que entregar

1. **O repositório atualizado no GitHub**, com o `AccountingAgent 0.4`.
2. **O relatório do plano**, seguindo o roteiro da seção 5.
3. **As evidências de execução**, anexadas ao relatório: logs ou saída do terminal de uma execução completa, mostrando o plano, as chamadas de ferramentas e o lançamento final.
4. **O link do repositório**, anexado ao relatório.

> Entregue pela plataforma do curso, conforme orientação do instrutor.

---

## 5. Roteiro do Relatório

O relatório é a base para a verificação do gabarito. Seja objetivo: ele deve permitir que o instrutor entenda o que o seu agente faz sem precisar adivinhar.

| Seção | O que registrar |
| --- | --- |
| **1. Identificação** | Seu nome, o e-mail de inscrição, o link do repositório e o commit ou a tag entregue. |
| **2. Operação resolvida** | A operação A é obrigatória; as operações B e C são opcionais. Registre qual(is) você resolveu, o texto de entrada de cada uma e o resultado que você esperava. |
| **3. O plano do agente** | As etapas planejadas, a ordem e o motivo dela; como o plano é gerado e o que acontece se uma etapa falha. |
| **4. Execução** | As ferramentas criadas (nome, entrada e saída), o funcionamento do loop, o critério de encerramento e o limite de iterações. |
| **5. Resultado** | O lançamento gerado (débito, crédito, valor e histórico) e como ele foi validado. |
| **6. Evidências de execução** | Logs, saída do agente ou prints de uma execução completa. |
| **7. O que resolvi e o que não resolvi** | Sua autoavaliação diante do gabarito: o que funciona, quais são as limitações e o que você faria diferente. |

---

## 6. Como será avaliado

Sua entrega é verificada contra o gabarito deste desafio. O resultado é uma estrela, de 0 a 5, por competência.

- **Competências avaliadas:** `Agent loop` e `Tools`.

### Checklist de verificação

- [ ] Plano explícito, gerado antes da execução e coerente com a operação.
- [ ] Ferramentas chamadas por *function calling*, com entradas e saídas claras.
- [ ] *Agent loop* com critério de encerramento, limite de iterações e tratamento de falhas.
- [ ] Lançamento contábil correto e validado, com débitos iguais aos créditos.
- [ ] Execução real, comprovada pelas evidências anexadas.
- [ ] Repositório organizado, com segredos fora do código e instruções de execução.
- [ ] Relatório claro, inclusive sobre o que não foi resolvido.

---

## 7. Prazo

O prazo começa no primeiro dia do ciclo, **25/11/2026**, e termina no dia anterior ao início do ciclo seguinte, **05/01/2027**. O recesso de fim de ano (sem aula em 23 e 30/12) está dentro desse período.

---

## 8. Dicas

- Comece pela **Operação A**, com o caso mais simples funcionando de ponta a ponta. Só depois generalize.
- Faça o agente produzir o plano em formato estruturado (uma lista), para que o seu código consiga percorrê-lo.
- Imprima um log de cada passo: plano, ferramenta chamada, resultado. Ele será a sua evidência de execução.
- Defina o limite de iterações desde o início, para o agente nunca ficar em loop.
- Dúvidas sobre o desafio: envie sempre para `sac@i2a2.org.br`.
