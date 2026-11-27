"""Leitura do arquivo de gramática (formato do enunciado).

Uma produção por linha:

    <Não terminal> ::= corpo

* não terminais entre `<` e `>`;
* terminais como palavras soltas (`id`, `const`) ou entre aspas (`"("`, `":="`);
* `&` é a cadeia vazia (ε) e deve ser o corpo inteiro da alternativa;
* `|` separa alternativas na mesma linha (cada uma vira uma produção);
* linhas em branco e linhas iniciadas por `#` são ignoradas;
* o símbolo inicial é o não terminal da primeira produção.
"""

from __future__ import annotations

from gas.domain import (
    END,
    EPSILON,
    Grammar,
    GrammarSyntaxError,
    NonTerminal,
    Production,
    Symbol,
    Terminal,
)

_SEPARATOR = "::="

_Piece = tuple[str, str]  # (tipo, valor): "nt", "t", "eps" ou "alt"


def parse_grammar(text: str) -> Grammar:
    """Converte o conteúdo do arquivo de gramática em uma `Grammar`."""
    productions: list[Production] = []
    seen: set[tuple[NonTerminal, tuple[Symbol, ...]]] = set()

    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue

        head_text, separator, body_text = line.partition(_SEPARATOR)
        if not separator:
            raise GrammarSyntaxError(f"esperado '<não terminal> {_SEPARATOR} corpo'", number)
        head = _parse_head(head_text.strip(), number)

        for body in _parse_alternatives(body_text, number):
            if (head, body) in seen:
                raise GrammarSyntaxError(f"produção repetida: {Production(head, body)}", number)
            seen.add((head, body))
            productions.append(Production(head, body, number))

    if not productions:
        raise GrammarSyntaxError("a gramática não tem produções")

    _check_defined(productions)
    return Grammar(tuple(productions), productions[0].head)


def _parse_head(text: str, line: int) -> NonTerminal:
    if len(text) < 3 or not (text.startswith("<") and text.endswith(">")):
        raise GrammarSyntaxError(
            f"cabeça da produção deve ser '<não terminal>', não '{text}'", line
        )
    name = text[1:-1]
    if any(ch in name for ch in '<>" \t'):
        raise GrammarSyntaxError(f"nome de não terminal inválido: '{text}'", line)
    return NonTerminal(name)


def _parse_alternatives(text: str, line: int) -> list[tuple[Symbol, ...]]:
    alternatives: list[list[_Piece]] = [[]]
    for piece in _scan(text, line):
        if piece[0] == "alt":
            alternatives.append([])
        else:
            alternatives[-1].append(piece)

    bodies: list[tuple[Symbol, ...]] = []
    for pieces in alternatives:
        if not pieces:
            raise GrammarSyntaxError(f"alternativa vazia (use {EPSILON} para a cadeia vazia)", line)
        if any(kind == "eps" for kind, _ in pieces):
            if len(pieces) != 1:
                raise GrammarSyntaxError(f"'{EPSILON}' deve ser a única coisa da alternativa", line)
            bodies.append(())
            continue
        bodies.append(tuple(_to_symbol(kind, value, line) for kind, value in pieces))
    return bodies


def _to_symbol(kind: str, value: str, line: int) -> Symbol:
    if kind == "nt":
        return NonTerminal(value)
    if value == END.name:
        raise GrammarSyntaxError(f"'{END.name}' é reservado para o fim da entrada", line)
    return Terminal(value)


def _scan(text: str, line: int) -> list[_Piece]:
    """Quebra o corpo em não terminais, terminais, `&` e `|`."""
    pieces: list[_Piece] = []
    index = 0
    while index < len(text):
        char = text[index]
        if char.isspace():
            index += 1
        elif char == "<":
            end = text.find(">", index)
            name = text[index + 1 : end] if end != -1 else ""
            if not name or any(ch in name for ch in '<" \t'):
                raise GrammarSyntaxError(
                    f"não terminal malformado perto de '{text[index:][:20]}'", line
                )
            pieces.append(("nt", name))
            index = end + 1
        elif char == '"':
            end = text.find('"', index + 1)
            if end == -1:
                raise GrammarSyntaxError("terminal entre aspas sem aspas de fechamento", line)
            if end == index + 1:
                raise GrammarSyntaxError('terminal vazio ("")', line)
            pieces.append(("t", text[index + 1 : end]))
            index = end + 1
        elif char == "|":
            pieces.append(("alt", "|"))
            index += 1
        else:
            end = index
            while end < len(text) and not text[end].isspace() and text[end] not in '<"|':
                end += 1
            word = text[index:end]
            pieces.append(("eps", word) if word == EPSILON else ("t", word))
            index = end
    return pieces


def _check_defined(productions: list[Production]) -> None:
    defined = {p.head for p in productions}
    for production in productions:
        for symbol in production.body:
            if isinstance(symbol, NonTerminal) and symbol not in defined:
                raise GrammarSyntaxError(
                    f"não terminal {symbol} é usado mas nunca definido", production.line
                )
