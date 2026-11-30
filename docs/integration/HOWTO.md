# HowTo — Integração GAL + GAS (`analyzer`)

O comando `analyzer` junta o analisador léxico (GAL), a **tabela de símbolos** e o analisador
sintático SLR (GAS). Só ele conhece os dois pacotes; `gal` e `gas` seguem independentes.

Dentro do Dev Container use `analyzer ...` (após `pip install -e ".[dev]"`) ou
`PYTHONPATH=src python -m integration ...`.

Todo comando começa com o letreiro `INE5421` (`--sem-letreiro`, antes do subcomando, o suprime).
**Só `gerar` imprime o registro dos passos** (`[LOGGER] - ...`); `analisar` e `mostrar` imprimem
apenas o resultado, para facilitar a leitura.

## 1. Fase de gerar

São três entradas:

| Opção          | Conteúdo                                                                    |
|----------------|-----------------------------------------------------------------------------|
| `--lexico`     | definições regulares do GAL (`nome: ER`)                                    |
| `--gramatica`  | gramática do GAS (`<nt> ::= ...`)                                           |
| `--reservadas` | (opcional) palavras reservadas, uma ou mais por linha; `#` começa comentário |

```bash
analyzer gerar \
  --lexico     examples/integration/ex01/lexico.txt \
  --gramatica  examples/gas/grammars/ex01.txt \
  --reservadas examples/integration/ex01/reservadas.txt \
  -o build/projeto
```

Saída (resumida):

```
[LOGGER] - Lendo os arquivos de entrada
[LOGGER] - Iniciando gerador léxico
[LOGGER] - Lendo as definições regulares
[LOGGER] - Gerando um AFD para cada ER (algoritmo de Aho)
[LOGGER] - Minimizando os AFDs
[LOGGER] - Gerando o AFND (união por ε-transições)
[LOGGER] - Determinizando o AFND (tabela léxica)
[LOGGER] - Tokens gerados: id, num_real, num_int, literal, ...
[LOGGER] - Carregando 30 palavra(s) reservada(s) na tabela de símbolos
[LOGGER] - Iniciando gerador sintático
[LOGGER] - Calculando FIRST ... FOLLOW ... Construindo a tabela SLR
[LOGGER] - Verificando a compatibilidade entre o léxico e a gramática
[LOGGER] - Gravando o projeto em build/projeto
[LOGGER] - Projeto gerado com sucesso
```

O **projeto** é um diretório com `lexica.json`, `sintatica.json` e `projeto.json` (palavras
reservadas e terminais). `--estrito` transforma qualquer conflito da gramática em erro.

### Avisos (`[LOGGER] - AVISO: ...`)

Não impedem a geração:

- conflito shift/reduce resolvido a favor do shift (o `senao` pendente de `ex01.txt`);
- **terminal da gramática que o léxico nunca produz.** Verifica, por exemplo, uma palavra
  reservada esquecida em `--reservadas` (ela seria lida como `id`) ou um símbolo sem padrão.

## 2. Como os tokens chegam ao parser

O GAL entrega `<lexema, padrão>`; o GAS quer o nome do **terminal**. O `integration` converte,
consultando a tabela de símbolos, na ordem:

| # | Situação                                  | Terminal enviado ao GAS | Token exibido    |
|---|-------------------------------------------|-------------------------|------------------|
| 1 | erro léxico                               | `erro!` (rejeitado)     | `<@, erro!>`     |
| 2 | lexema é palavra reservada (na TS)        | o próprio lexema        | `<inicio, PR>`   |
| 3 | nome do padrão é terminal da gramática    | nome do padrão          | `<id, 31>`       |
| 4 | lexema é terminal da gramática            | o próprio lexema        | `<:=, atrib>`    |
| 5 | nenhuma das anteriores                    | nome do padrão          | `<x, outro>`     |

Consequências para escrever o léxico:

- padrões chamados como terminais (`id`, `num_int`, `num_real`, `literal`) entram na
  **tabela de símbolos**: `<id, end_TS>`. Lexemas repetidos reaproveitam o mesmo endereço;
- símbolos como `(`, `:=` ou `..` não precisam ter nome especial: o padrão pode se chamar como
  quiser, pois a ligação com a gramática é feita pelo lexema;
- palavras reservadas casam com o padrão `id` e são separadas pela consulta à TS.

A tabela de símbolos nasce com as palavras reservadas (categoria `PR`, endereços a partir de 0)
e recebe os demais lexemas na ordem em que aparecem.

## 3. Fase de analisar

```bash
analyzer analisar build/projeto examples/integration/ex01/fonte_ok.txt
```

A saída é a **tabela de símbolos** e a indicação de aceitação:

```
Tabela de símbolos
end | lexema     | categoria
----+------------+----------
0   | const      | PR
...
30  | max        | id
...
Entrada ACEITA: léxica e sintaticamente correta.
```

Se a entrada for rejeitada:

```
Entrada REJEITADA: linha 5, coluna 16: token inesperado 'escreva' (esperado: ...)
Entrada REJEITADA: 1 erro(s) léxico(s):
  linha 4, coluna 10: lexema inválido '@'
```

Com erro léxico a análise sintática **não roda** (evita um segundo erro em cascata).

Opções: `--tokens` mostra a lista de tokens com posição; `--pilha` mostra a pilha de execução do
parser SLR. Código de saída: 0 aceita, 2 rejeitada, 1 erro de uso ou de arquivo.

## 4. Visualizar (sem registro de passos)

```bash
analyzer mostrar simbolos  build/projeto            # TS inicial (palavras reservadas)
analyzer mostrar lexica    build/projeto            # tabela de análise léxica
analyzer mostrar sintatica build/projeto            # tabela SLR (ACTION/GOTO)
analyzer mostrar tokens    build/projeto FONTE      # tokens e TS de um texto fonte
```

## 5. Primeiro exemplo: 

### Exemplo: "Ana anda na rua"

O exemplo mais curto, para entender o fluxo antes de usar uma linguagem de programação
(`examples/integration/frase/`):

| Arquivo                    | Conteúdo                                              |
|----------------------------|-------------------------------------------------------|
| `lexico.txt`               | quatro padrões: `nome: Ana`, `verbo: anda`, `prep: na`, `subst: rua` |
| `gramatica.txt`            | `<frase> ::= <sujeito> <predicado>`, `<sujeito> ::= nome`, `<predicado> ::= verbo <lugar>`, `<lugar> ::= prep subst` |
| `fonte_ok.txt`             | `Ana anda na rua` (aceita)                            |
| `fonte_erro_ordem.txt`     | `rua anda na Ana` (palavras certas, ordem errada)     |
| `fonte_erro_lexico.txt`    | `Aan anda nr aua` (palavras escritas errado)          |
| `fonte_erro_incompleta.txt`| `Ana anda na` (falta a última palavra)                |

Não há palavras reservadas: o léxico só conhece as quatro palavras, e os nomes dos padrões são
os terminais da gramática.

```bash
analyzer gerar --lexico examples/integration/frase/lexico.txt \
  --gramatica examples/integration/frase/gramatica.txt -o build/frase
analyzer analisar build/frase examples/integration/frase/fonte_ok.txt --tokens --pilha
```
```bash
analyzer mostrar lexica    build/frase # Tabela de análise léxica

analyzer mostrar sintatica build/frase # Tabela SLR (ACTION/GOTO)

```

Resultado esperado para cada fonte:

| Fonte                | Resultado                                                                 |
|----------------------|---------------------------------------------------------------------------|
| `Ana anda na rua`    | `Entrada ACEITA`; tokens `<nome, 0> <verbo, 1> <prep, 2> <subst, 3>`       |
| `rua anda na Ana`    | `REJEITADA: linha 1, coluna 1: token inesperado 'rua' (esperado: nome)`   |
| `Aan anda nr aua`    | `REJEITADA: 3 erro(s) léxico(s)` (`Aan`, `nr`, `aua`); o parser nem roda  |
| `Ana anda na`        | `REJEITADA: fim inesperado da entrada (esperado: subst)`                  |

A pilha da frase correta (9 passos) mostra o parser empilhando (`empilhar N`) e reduzindo
(`reduzir ...`) até aceitar:

```
passo | pilha                              | entrada | ação
------+------------------------------------+---------+------------------------------------------
1     | 0                                  | nome    | empilhar 3
2     | 0 nome 3                           | verbo   | reduzir <sujeito> ::= nome
3     | 0 sujeito 2                        | verbo   | empilhar 5
4     | 0 sujeito 2 verbo 5                | prep    | empilhar 7
5     | 0 sujeito 2 verbo 5 prep 7         | subst   | empilhar 8
6     | 0 sujeito 2 verbo 5 prep 7 subst 8 | $       | reduzir <lugar> ::= prep subst
7     | 0 sujeito 2 verbo 5 lugar 6        | $       | reduzir <predicado> ::= verbo <lugar>
8     | 0 sujeito 2 predicado 4            | $       | reduzir <frase> ::= <sujeito> <predicado>
9     | 0 frase 1                          | $       | aceitar
```

Para mostrar as tabelas geradas: `analyzer mostrar lexica build/frase` e
`analyzer mostrar sintatica build/frase` (a tabela SLR tem só 9 estados).

### Exemplo: teste final (`examples/integration/ex01/`)

Linguagem da gramática `examples/gas/grammars/ex01.txt`:

| Arquivo                    | Conteúdo                                                        |
|----------------------------|-----------------------------------------------------------------|
| `lexico.txt`               | definição léxica (id, num_int, num_real, literal e símbolos)    |
| `reservadas.txt`           | as 30 palavras reservadas                                       |
| `fonte_ok.txt`             | programa correto (aceito)                                       |
| `fonte_erro_sintatico.txt` | falta o `entao` (rejeitado na linha 5)                          |
| `fonte_erro_lexico.txt`    | contém `@` (rejeitado por erro léxico)                          |

Limitações: o léxico não ignora comentários (o GAL só pula espaços e quebras de linha), e
`literal` aceita ASCII imprimível e letras acentuadas Latin-1, sem aspas internas.

```bash
analyzer gerar --lexico examples/integration/ex01/lexico.txt  \
               --gramatica examples/gas/grammars/ex01.txt  \
               --reservadas examples/integration/ex01/reservadas.txt \
               -o build/ex01
analyzer analisar build/ex01 examples/integration/ex01/fonte_ok.txt --tokens --pilha
```

## 7. Mapa do código (`src/integration/`)

| Módulo            | Papel                                                          |
|-------------------|----------------------------------------------------------------|
| `symbol_table.py` | tabela de símbolos (`PR`, endereços, consulta/inclusão)        |
| `adapters.py`     | resolução de tokens GAL -> terminais GAS; checagem de terminais |
| `use_cases.py`    | `generate_project` e `analyze_source`                          |
| `project.py`      | diretório de projeto (salvar/carregar)                         |
| `logger.py`, `banner.py`, `views.py` | registro de passos, letreiro, tabelas e veredito |
| `cli.py`          | comando `analyzer` 