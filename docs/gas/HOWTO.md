# HowTo — GAS, Gerador de Analisadores Sintáticos

O GAS recebe uma gramática livre de contexto e gera um analisador **SLR(1)** (tabela
ACTION/GOTO). Como o GAL, tem duas etapas independentes: **gerar** a tabela e **analisar** uma
entrada com ela. O GAS não depende do GAL; para ligar os dois use o `analyzer`
([HowTo da integração](../integration/HOWTO.md)).

Dentro do Dev Container use `gas ...` (após `pip install -e ".[dev]"`) ou
`PYTHONPATH=src python -m gas ...`.

## 1. Escrever a gramática

Uma produção por linha:

```
<expressao> ::= <expressao> "+" <termo> | <termo>
<termo>     ::= id | num_int
```

| Elemento                    | Regra                                                                 |
|-----------------------------|-----------------------------------------------------------------------|
| `<nome>`                    | não terminal                                                          |
| `id`, `const`               | terminal escrito solto                                                |
| `"("`, `":="`, `".."`       | terminal entre aspas (use para símbolos e para `\|`)                  |
| `&`                         | cadeia vazia (ε); deve ser a alternativa inteira (`<A> ::= &`)        |
| `\|`                        | separa alternativas na mesma linha                                    |
| `# ...`                     | comentário de linha inteira; linhas em branco são ignoradas           |

- O símbolo inicial é o não terminal da **primeira** produção.
- Todo não terminal usado precisa ser definido; produções repetidas são erro.
- `$` é reservado para o fim da entrada.
- Um terminal solto e o mesmo entre aspas são o mesmo terminal (`a` = `"a"`).

## 2. Gerar o analisador

```bash
gas gerar examples/gas/grammars/expressoes.txt -o build/sintatica.json
```

Opções:

- `--exportar DIR` grava a gramática, FIRST/FOLLOW, a coleção canônica LR(0) e a tabela SLR.
- `--mostrar` imprime a tabela ao final.
- `--estrito` trata **qualquer** conflito como erro.

Pipeline: FIRST → FOLLOW → coleção canônica de itens LR(0) → tabela SLR.

### Conflitos

- **reduce/reduce:** sempre erro (a gramática é ambígua para SLR(1)).
- **shift/reduce:** por padrão é avisado em stderr e resolvido a favor do **shift**. É a resolução
  clássica do `senão` pendente (o `senao` casa com o `se` mais interno), que a gramática
  `ex01.txt` possui. Com `--estrito` o aviso vira erro.

## 3. Analisar uma entrada

```bash
gas analisar build/sintatica.json examples/gas/inputs/expr_ok.txt
```

A entrada é um texto com os **terminais** separados por espaço (`id + id * id`). A saída é a
pilha de execução (estados e símbolos, entrada restante e ação) seguida do veredito:

```
Entrada ACEITA: sintaticamente correta.
Entrada REJEITADA: linha 1, coluna 8: token inesperado ')' (esperado: ...)
```

`--sem-pilha` imprime só o veredito. Erros no fim da entrada saem como
`fim inesperado da entrada`. A lista "esperado" vem da linha da tabela ACTION: por ser SLR
(reduções por FOLLOW), pode incluir terminais que um LR(1) já teria descartado.

## 4. Visualizar

```bash
gas mostrar gramatica   examples/gas/grammars/expressoes.txt   # produções numeradas
gas mostrar first-follow examples/gas/grammars/expressoes.txt  # FIRST e FOLLOW
gas mostrar colecao     examples/gas/grammars/expressoes.txt [--nucleo]
gas mostrar tabela      build/sintatica.json [--lista]         # ACTION/GOTO
```

Na tabela: `sN` = empilhar e ir ao estado N; `rN` = reduzir pela produção N; `acc` = aceitar;
`-` = erro.

## 5. Códigos de saída

| Código | Significado                                      |
|--------|--------------------------------------------------|
| 0      | sucesso (ou entrada aceita)                      |
| 1      | erro de uso, de arquivo ou na gramática          |
| 2      | entrada rejeitada                                |

## 6. Exemplos

| Arquivo (`examples/gas/`)  | O que mostra                                                        |
|----------------------------|---------------------------------------------------------------------|
| `grammars/expressoes.txt`  | gramática de expressões do Aho: 12 estados, sem conflitos           |
| `inputs/expr_ok.txt`       | entrada aceita                                                      |
| `inputs/expr_erro.txt`     | entrada rejeitada (parêntese inesperado)                            |
| `grammars/ex01.txt`        | gramática do enunciado: 179 estados, 1 conflito (`senao` pendente)  |

## 7. Mapa do código

| Camada           | Conteúdo                                                                    |
|------------------|-----------------------------------------------------------------------------|
| `domain`         | `Grammar`, `Production`, itens e tabela LR, `ParseResult`, exceções, `TokenLike` |
| `algorithms`     | `first_follow`, `lr0` (itens, closure, goto), `slr_table`, `lr_parser`      |
| `application`    | leitura da gramática; casos de uso `generate_parser` / `run_parser`         |
| `infrastructure` | arquivos e persistência da tabela em JSON                                   |
| `presentation`   | CLI (`gas`) e visualização de tabelas, FIRST/FOLLOW e pilha                 |
