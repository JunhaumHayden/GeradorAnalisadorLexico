# 0001 — GAL e GAS como pacotes independentes, ligados por `integration`

**Status:** aceita

## Contexto

O trabalho tem duas partes encadeadas: analisador léxico (GAL) e sintático (GAS). O sintático
consome a saída do léxico, o que convida a importar um módulo do outro.

## Decisão

- `gal` e `gas` têm as mesmas cinco camadas (`domain`, `algorithms`, `application`,
  `infrastructure`, `presentation`) e **não se importam**.
- O contrato do GAS com o mundo é o `Protocol` `TokenLike` (`pattern`, `lexeme`, `line`,
  `column`): quem tiver esses atributos serve, inclusive o `Token` do GAL, sem herança nem import.
- O pacote `integration` é o único que conhece os dois. Nele ficam a tabela de símbolos, a
  conversão token GAL -> terminal GAS, o projeto (diretório com as tabelas geradas) e o comando
  `analyzer`.
- Dentro de cada pacote, as camadas só dependem para baixo (domain < algorithms < application;
  infrastructure depende só de domain; presentation vê todas).
- A tabela de símbolos fica no `integration` porque nem o léxico nem o sintático precisam dela.

## Consequências

- Cada parte é testável e utilizável sozinha (`gal`, `gas`).
- `tests/integration/test_architecture.py` lê os imports (AST) e falha se a regra for quebrada.
- Código parecido nos dois lados (leitura de arquivos, tabelas em texto) é tolerado por ora.
  Se crescer, extrair para um pacote `shared` do qual ambos dependam.
