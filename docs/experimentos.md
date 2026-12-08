# Experimentos da Aula 1 — Entendendo os Limites de um LLM

> **Executado em:** 2026-12-08 13:06  
> **Tier / Modelo:** `fast` (`openai/gpt-4o-mini`)  
> **Script:** `scripts/aula01_experimentos.py`

---

## Experimento 1 — Repita a pergunta (Caráter Probabilístico)

**Entrada enviada duas vezes (`temperature=0.7`):**
> Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro.

### Tentativa 1
A operação contábil "Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro" pode ser classificada da seguinte forma:

1. **Natureza da operação**: Despesa (compra de material de escritório).
2. **Conta de débito**: Materiais de Escritório (ou Despesas com Material de Escritório).
3. **Conta de crédito**: Caixa (ou Banco, se o pagamento fosse feito por conta).

A contabilização seria:

- **Débito**: Materiais de Escritório - R$ 480,00
- **Crédito**: Caixa - R$ 480,00

Essa operação resulta em um aumento das despesas e uma redução do ativo (caixa).

### Tentativa 2
A operação contábil "Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro" pode ser classificada da seguinte forma:

1. **Natureza da operação**: Despesa
2. **Conta de débito**: Material de Escritório (ou Despesas com Material)
3. **Conta de crédito**: Caixa ou Bancos (dependendo do meio de pagamento utilizado)

A contabilização seria feita da seguinte forma:

- **Débito**: Material de Escritório (R$ 480,00)
- **Crédito**: Caixa (R$ 480,00)

Essa operação resulta em um aumento das despesas com material de escritório e uma diminuição do caixa da empresa.

**Conclusão:** Mesmo recebendo exatamente a mesma entrada, o LLM pode variar redação, estrutura ou códigos inventados porque gera texto de forma probabilística. Em sistemas de produção, precisamos de saída estruturada e validação determinística.

---

## Experimento 2 — Peça um dado externo (Sem Ferramentas)

**Entrada:**
> Qual é o saldo atual da conta 1.1.2 (Bancos conta movimento) da minha empresa hoje?

### Resposta do LLM
Para fornecer o saldo atual da conta 1.1.2 (Bancos conta movimento) da sua empresa, seria necessário acessar os registros contábeis e financeiros da empresa, o que não é possível para mim. Recomendo que você consulte o sistema de contabilidade que sua empresa utiliza ou entre em contato com o contador responsável para obter essa informação. Se precisar de ajuda com conceitos contábeis ou relatórios, estou à disposição!

**Conclusão:** O LLM isolado conhece apenas seu treinamento e o que está no prompt. Para consultar dados reais da empresa (saldos, plano de contas, notas fiscais), ele precisa de **ferramentas (Tools)**.

---

## Experimento 3 — Dê contexto (Sem vs. Com Plano de Contas)

**Entrada:**
> Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária.

### Sem plano de contas no contexto
A operação contábil descrita pode ser classificada como uma **saída de caixa**. Especificamente, trata-se de uma despesa operacional, pois refere-se ao pagamento do aluguel do escritório. 

A contabilização seria:

1. **Débito**: Despesas com Aluguel (Conta de Resultado) - R$ 2.500,00
2. **Crédito**: Caixa ou Banco (Conta Patrimonial) - R$ 2.500,00

Essa operação reduz o saldo de caixa ou banco da empresa e reconhece a despesa correspondente ao aluguel do escritório.

### Com o plano de contas simplificado no contexto
Para classificar a operação contábil do pagamento do aluguel do escritório, temos:

- **Conta de Débito:** 4.1.2 Despesa com aluguel (Despesa) - R$ 2.500,00
- **Conta de Crédito:** 1.1.2 Bancos conta movimento (Ativo) - R$ 2.500,00

Resumo:
- Débito: 4.1.2 Despesa com aluguel - R$ 2.500,00
- Crédito: 1.1.2 Bancos conta movimento - R$ 2.500,00

**Conclusão:** Fornecer o plano de contas elimina ambiguidade e alinha o lançamento aos códigos exatos da empresa (`4.1.2` e `1.1.2`). No agente completo (Desafio 1), esse contexto será obtido dinamicamente via **ferramenta**, em vez de copiado no prompt.
