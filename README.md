# Gerador e Analisador Léxico-Sintático

Framework para geração e integração de analisadores léxicos e sintáticos.

## Sobre o projeto

Este projeto acadêmico tem como objetivo disponibilizar um framework para a geração e análise de linguagens por meio de analisadores léxicos e sintáticos.

Na etapa léxica, expressões regulares são convertidas em autômatos finitos, manipuladas e otimizadas para gerar tabelas de reconhecimento de lexemas e identificação de erros. Na etapa sintática, gramáticas livres de contexto são utilizadas para calcular conjuntos FIRST e FOLLOW, construir tabelas SLR(1) e analisar entradas.

Os componentes `GAL`, `GAS` e `integration` podem ser utilizados de forma independente ou combinados em um pipeline completo de análise léxica e sintática.

## Como executar o projeto

Recomenda-se abrir o repositório em um Dev Container compatível com Docker. Dentro do diretório `/workspace`, instale o projeto em modo editável:

```bash
pip install -e ".[dev]"
```

Os principais comandos disponíveis são:

- `gal`: gera e executa analisadores léxicos.
- `gas`: gera e executa analisadores sintáticos SLR.
- `analyzer`: integra o analisador léxico, a tabela de símbolos e o analisador sintático.

Exemplo resumido de execução integrada:

```bash
analyzer gerar \
  --lexico examples/integration/ex01/lexico.txt \
  --gramatica examples/gas/grammars/ex01.txt \
  --reservadas examples/integration/ex01/reservadas.txt \
  -o build/projeto

analyzer analisar build/projeto examples/integration/ex01/fonte_ok.txt
```

O projeto pode ser executado individualmente também:

```bash
gal gerar examples/gal/definitions/ex1_id_num.txt -o build/tabela.json
gal analisar build/tabela.json examples/gal/source_files/ex1_fonte.txt

gas gerar examples/gas/grammars/expressoes.txt -o build/sintatica.json
gas analisar build/sintatica.json examples/gas/inputs/expr_ok.txt
```

Se os comandos não forem encontrados após a instalação, adicione o diretório local de executáveis ao `PATH`:

```bash
export PATH="/home/developer/.local/bin:$PATH"
```

Use `gal --help`, `gas --help` ou `analyzer --help` para consultar todas as opções disponíveis.

## Como adicionar arquivos de testes

O diretório `examples/` guarda as entradas para o `GAL`, `GAS` e `integration`. Os arquivos de exemplo devem ser inseridos em `examples/` de acordo com a etapa que testam:

### `examples/gal/`
- `examples/gal/definitions/`: expressões regulares do analisador léxico, uma definição por linha. Cada linha é `nome: ER`. Mais detalhes na [Documentação do GAL](docs/gal/HOWTO.md)
- `examples/gal/source_files/`: código-fonte que será analisado pelas expressões regulares definidas em `examples/gal/definitions/`.

### `examples/gas/`
- `examples/gas/grammars/`: gramáticas utilizadas pelo analisador sintático SLR. Mais detalhes na [Documentação do GAS](docs/gas/HOWTO.md)
- `examples/gas/inputs/`: entradas com os terminais separados por espaço, usadas para testar as gramáticas em `examples/gas/grammars/`.

### `examples/integration/`
- `examples/integration/`: arquivos necessários para testar o fluxo integrado. Incluem o léxico, as palavras reservadas, a gramática e os códigos-fonte a serem analisados. Mais detalhes na [Documentação da integração](docs/integration/HOWTO.md)

## Documentação

- [Como executar](docs/HOWTO.md)
- [Documentação do GAL](docs/gal/HOWTO.md)
- [Documentação do GAS](docs/gas/HOWTO.md)
- [Documentação da integração](docs/integration/HOWTO.md)
- [Requisitos funcionais](docs/requirements/functional.md)
- [Requisitos não funcionais](docs/requirements/non_functional.md)
- [Arquitetura](docs/architecture/decisions/arquitecture.md)
- [Decisões arquiteturais](docs/architecture/decisions/0001-gal-gas-pacotes-independentes.md)
- [Diagrama de classes](docs/diagrams/classDiagram.md)
- [Diagrama de fluxo](docs/diagrams/flowDiagram.md)

## Tecnologias

- Python 3.12
- Docker
- PyCharm
- pytest
- Ruff

---

## Ambiente de desenvolvimento

O projeto utiliza Docker Dev Containers para padronizar o ambiente de desenvolvimento.

O código-fonte é mantido no sistema hospedeiro (Ubuntu) e montado no container, no diretório /workspace.


### Configuração do ambiente

Abra o projeto na IDE e utilize a configuração disponível em:

`.devcontainer/devcontainer.json`

Crie ou inicie o Dev Container para acessar o ambiente de desenvolvimento.

As dependências de desenvolvimento são instaladas automaticamente durante a criação do ambiente.

---

## Requisitos

- Docker
- Docker Compose
- PyCharm/VS Code com suporte a Dev Containers

---

## Estrutura do projeto

O código está organizado em camadas:

- `domain`: representação dos conceitos fundamentais do domínio: estados, transições, autômatos, expressões regulares e tokens..
- `algorithms`: implementação dos algoritmos de autômatos: conversão, minimização, união e determinização..
- `application`: coordenação dos casos de uso.
- `infrastructure`: operações de entrada e saída.
- `presentation`: interface de interação com o usuário.

```plain text
 formais/
├── .devcontainer/
├── .github/
│   └── ISSUE_TEMPLATE/
├── docs/
│   ├── gal/
│   ├── gas/
│   ├── integration/
│   ├── requirements/
│   ├── architecture/
│   │   └── decisions/
│   └── diagrams/
├── examples/
│   ├── gal/{definitions,source_files}/
│   ├── gas/{grammars,inputs}/
│   └── integration/            # definições + gramática + fonte do mesmo "idioma"
├── src/
│   ├── gal/
│   │   ├── domain/
│   │   ├── algorithms/
│   │   ├── application/
│   │   ├── infrastructure/
│   │   └── presentation/
│   ├── gas/                    # novo, mesmas camadas do gal
│   │   ├── domain/             # Grammar, Production, Terminal/NonTerminal, ParseTable, ParseTree, erros
│   │   ├── algorithms/         # FIRST/FOLLOW, fatoração, recursão à esquerda, construção da tabela, driver do parser
│   │   ├── application/        # leitura da gramática, generate_parser, run_parser
│   │   ├── infrastructure/     # arquivos de gramática, persistência da tabela sintática
│   │   └── presentation/       # CLI (`gas`), visualização de tabela e de árvore
│   └── integration/            # composição: gal + gas
│       ├── adapters.py         # tokens do gal -> entrada do gas
│       ├── use_cases.py        # valida terminais da gramática e roda o pipeline completo
│       └── cli.py              # comando de ponta a ponta
└── tests/
    ├── gal/{unit,integration,acceptance}/
    ├── gas/{unit,integration,acceptance}/
    └── integration/            # pipeline gal -> gas e teste de arquitetur
```

### Alguns exemplos de responsabilidades:

`domain/` — Modelo do domínio

##### Representa os conceitos fundamentais do projeto:
- Estado de um autômato.
- Transição.
- Autômato finito.
- Expressão regular.
- Token.

`algorithms/` — Algoritmos

##### Conterá os algoritmos exigidos no trabalho:
- Conversão de ER para AFD.
- Minimização de AFD.
- União de autômatos por ε-transição.
- Determinização de AFND.

`application/` — Casos de uso

##### Coordena as operações do sistema. 
Por exemplo, gerar um analisador léxico a partir de várias definições de tokens.

`infrastructure/` — Entrada e saída

##### Responsável por ler arquivos de definição, ler arquivos-fonte e gerar arquivos de resultado.

`presentation/` — Interface

##### Responsável pela interação com o usuário.

---

## Execução dos testes

Para executar os testes automatizados:

```bash
pytest -v
```

## Verificação de qualidade

Para verificar possíveis problemas no código:

```bash
ruff check .
```

ou para verificar apenas os arquivos em `src` e `testes`

```bash
ruff check src tests
```

Para verificar a formatação:

```bash
ruff format --check .
```

Para formatar os arquivos automaticamente:

```bash
ruff format .
```

## Organização dos testes

Os testes estão divididos em três categorias:

- `tests/unit`: testes unitários dos componentes.
- `tests/integration`: testes de integração entre componentes.
- `tests/acceptance`: testes de aceitação das funcionalidades do sistema.

## Objetivo

Desenvolver um framework capaz de gerar analisadores léxicos a partir de definições de expressões regulares, utilizando algoritmos de construção e manipulação de autômatos finitos.

## Desenvolvimento

O projeto será desenvolvido de forma colaborativa, utilizando Git para controle de versão e GitHub para hospedagem do repositório e gerenciamento das atividades.

## Autores
<table>
    <tr>
    <td align="center">
        <a href="https://github.com/phpkannenberg"> <img src="https://avatars.githubusercontent.com/u/196403120?v=4" width="145" height="90" style="border-radius: 50%;" alt="Foto de Pedro Henrique"/><br> <sub><b>Pedro Henrique</b></sub> </a>
    </td>
        <td align="center"> <a href="https://github.com/JunhaumHayden"> <img src="https://avatars.githubusercontent.com/u/79289647?v=4" width="165" height="90" style="border-radius: 50%;" alt="Foto de Carlos Hayden"/><br> <sub><b>Carlos Hayden</b></sub> </a>
    </td>
        <td align="center"> <a href="https://github.com/RobertaPiskor"> <img src="https://avatars.githubusercontent.com/u/249499402?v=4" width="165" height="90" style="border-radius: 50%;" alt="Foto de Roberta Piskor"/><br> <sub><b>Roberta Piskor</b></sub> </a> </td>
    </td>
        <td align="center"> <a href="https://github.com/MarinaEmerim"> <img src="https://cameronmcefee.com/img/work/the-octocat/original.jpg" width="145" height="90" style="border-radius: 50%;" alt="Foto de Marina Emerim"/><br> <sub><b>Marina Emerim</b></sub> </a> </td>
    </tr>
    
</table>
<p align="center"> <em>🧠💻 Built with data, code & caffeine.<br> May the <strong>rent</strong> be ever in your favor.</em> ☕✨ </p>

