import argparse
import re
from collections import deque


class GeradorSintatico:
    """
    Gerador de analisador sintático SLR(1).

    Formato da gramática:
        ⟨Programa⟩ ::= ⟨Comando⟩
        ⟨Comando⟩ ::= id "=" num ";"
        ⟨Lista⟩ ::= ⟨Lista⟩ "," id
        ⟨Lista⟩ ::= &

    - Não terminais: escritos entre ⟨ e ⟩.
    - Terminais compostos ou especiais: escritos entre aspas.
    - Produções: uma por linha.
    - Epsilon: &.
    """

    FIM_ENTRADA = "$"
    EPSILON = "&"

    def __init__(self, caminho_gramatica, caminho_reservadas=None):
        self.caminho_gramatica = caminho_gramatica
        self.caminho_reservadas = caminho_reservadas

        self.producoes = []
        self.nao_terminais = set()
        self.terminais = set()
        self.simbolo_inicial = None
        self.simbolo_inicial_aumentado = None

        self.first = {}
        self.follow = {}

        self.estados = []
        self.transicoes = {}
        self.action = {}
        self.goto = {}

        self.tabela_simbolos = []
        self.indice_ts = {}

    # ------------------------------------------------------------------
    # 1) TABELA DE SÍMBOLOS
    # ------------------------------------------------------------------

    def inicializar_tabela_simbolos(self, palavras_reservadas):
        """Pré-carrega palavras reservadas na tabela de símbolos."""
        self.tabela_simbolos = []
        self.indice_ts = {}

        for palavra in palavras_reservadas:
            palavra = palavra.strip()
            if palavra and palavra not in self.indice_ts:
                linha = len(self.tabela_simbolos)
                self.tabela_simbolos.append({
                    "linha": linha,
                    "lexema": palavra,
                    "token": "PR",
                })
                self.indice_ts[palavra] = linha

    def consultar_ou_inserir_ts(self, lexema, categoria="id"):
        """
        Retorna a representação do token conforme a tabela de símbolos.

        Palavra reservada: (lexema, "PR")
        Identificador/constante: (categoria, endereço na TS)
        """
        if lexema in self.indice_ts:
            linha = self.indice_ts[lexema]
            entrada = self.tabela_simbolos[linha]
            if entrada["token"] == "PR":
                return lexema, "PR"
            return entrada["token"], linha

        linha = len(self.tabela_simbolos)
        self.tabela_simbolos.append({
            "linha": linha,
            "lexema": lexema,
            "token": categoria,
        })
        self.indice_ts[lexema] = linha
        return categoria, linha

    def carregar_palavras_reservadas(self):
        if not self.caminho_reservadas:
            self.inicializar_tabela_simbolos([])
            return []

        with open(self.caminho_reservadas, "r", encoding="utf-8") as arquivo:
            palavras = arquivo.read().split()

        self.inicializar_tabela_simbolos(palavras)
        return palavras

    # ------------------------------------------------------------------
    # 2) LEITURA E PREPARAÇÃO DA GRAMÁTICA
    # ------------------------------------------------------------------

    @staticmethod
    def _normalizar_nao_terminal(simbolo):
        simbolo = simbolo.strip()
        if simbolo.startswith("⟨") and simbolo.endswith("⟩"):
            return simbolo[1:-1].strip()
        if simbolo.startswith("<") and simbolo.endswith(">"):
            return simbolo[1:-1].strip()
        raise ValueError(
            f"Não terminal inválido '{simbolo}'. "
            "Escreva não terminais entre ⟨ e ⟩."
        )

    @staticmethod
    def _tokenizar_corpo(corpo):
        """
        Separa o corpo da produção preservando terminais entre aspas.
        Aceita aspas retas (") e aspas tipográficas (“ ”).
        """
        padrao = re.compile(r'⟨[^⟩]+⟩|<[^>]+>|“[^”]*”|"[^"]*"|\\S+')
        partes = padrao.findall(corpo.strip())
        simbolos = []

        for parte in partes:
            if parte.startswith("⟨") or (
                parte.startswith("<") and parte.endswith(">")
            ):
                simbolos.append(GeradorSintatico._normalizar_nao_terminal(parte))
            elif parte.startswith("“") and parte.endswith("”"):
                simbolos.append(parte[1:-1])
            elif parte.startswith('"') and parte.endswith('"'):
                simbolos.append(parte[1:-1])
            elif parte == GeradorSintatico.EPSILON:
                continue
            else:
                simbolos.append(parte)

        return simbolos

    def ler_gramatica(self):
        """Lê uma produção por linha no formato NãoTerminal ::= corpo."""
        producoes = []

        with open(self.caminho_gramatica, "r", encoding="utf-8") as arquivo:
            for numero_linha, linha in enumerate(arquivo, start=1):
                linha = linha.strip()

                if not linha or linha.startswith("#"):
                    continue

                if "::=" not in linha:
                    raise ValueError(
                        f"Linha {numero_linha}: produção sem o separador '::='."
                    )

                esquerda, direita = linha.split("::=", 1)
                esquerda = self._normalizar_nao_terminal(esquerda)
                corpo = self._tokenizar_corpo(direita)

                # Uma alternativa vazia ou formada apenas por & representa ε.
                if not corpo:
                    corpo = []

                producoes.append((esquerda, corpo))

        if not producoes:
            raise ValueError("A gramática não possui produções.")

        self.producoes = producoes
        self.simbolo_inicial = producoes[0][0]
        self.nao_terminais = {esquerda for esquerda, _ in producoes}

        for esquerda, corpo in producoes:
            for simbolo in corpo:
                if simbolo not in self.nao_terminais:
                    # A classificação final é refeita depois de coletar todos
                    # os lados esquerdos, pois um não terminal pode aparecer
                    # antes de sua própria produção.
                    pass

        todos_simbolos = {
            simbolo
            for _, corpo in producoes
            for simbolo in corpo
        }
        self.terminais = todos_simbolos - self.nao_terminais
        self.terminais.discard(self.EPSILON)

        if self.FIM_ENTRADA in self.terminais:
            raise ValueError(
                f"'{self.FIM_ENTRADA}' é reservado para indicar o fim da entrada."
            )

        self.simbolo_inicial_aumentado = self.simbolo_inicial + "'"
        while self.simbolo_inicial_aumentado in self.nao_terminais:
            self.simbolo_inicial_aumentado += "'"

        self.nao_terminais.add(self.simbolo_inicial_aumentado)
        self.producoes.insert(
            0,
            (self.simbolo_inicial_aumentado, [self.simbolo_inicial]),
        )
        return self.producoes

    # ------------------------------------------------------------------
    # 3) FIRST E FOLLOW
    # ------------------------------------------------------------------

    def calcular_first(self):
        self.first = {nt: set() for nt in self.nao_terminais}

        for terminal in self.terminais:
            self.first[terminal] = {terminal}

        mudou = True
        while mudou:
            mudou = False

            for esquerda, corpo in self.producoes:
                if not corpo:
                    if self.EPSILON not in self.first[esquerda]:
                        self.first[esquerda].add(self.EPSILON)
                        mudou = True
                    continue

                todos_anulaveis = True

                for simbolo in corpo:
                    conjunto = self.first.get(simbolo, {simbolo})
                    novos = conjunto - {self.EPSILON}
                    antes = len(self.first[esquerda])
                    self.first[esquerda].update(novos)

                    if len(self.first[esquerda]) != antes:
                        mudou = True

                    if self.EPSILON not in conjunto:
                        todos_anulaveis = False
                        break

                if todos_anulaveis and self.EPSILON not in self.first[esquerda]:
                    self.first[esquerda].add(self.EPSILON)
                    mudou = True

        return self.first

    def first_sequencia(self, sequencia):
        """Calcula FIRST de uma sequência de símbolos."""
        if not sequencia:
            return {self.EPSILON}

        resultado = set()
        todos_anulaveis = True

        for simbolo in sequencia:
            conjunto = self.first.get(simbolo, {simbolo})
            resultado.update(conjunto - {self.EPSILON})

            if self.EPSILON not in conjunto:
                todos_anulaveis = False
                break

        if todos_anulaveis:
            resultado.add(self.EPSILON)

        return resultado

    def calcular_follow(self):
        if not self.first:
            self.calcular_first()

        self.follow = {nt: set() for nt in self.nao_terminais}
        self.follow[self.simbolo_inicial].add(self.FIM_ENTRADA)

        mudou = True
        while mudou:
            mudou = False

            for esquerda, corpo in self.producoes:
                for indice, simbolo in enumerate(corpo):
                    if simbolo not in self.nao_terminais:
                        continue

                    restante = corpo[indice + 1:]
                    first_restante = self.first_sequencia(restante)

                    antes = len(self.follow[simbolo])
                    self.follow[simbolo].update(
                        first_restante - {self.EPSILON}
                    )

                    if self.EPSILON in first_restante:
                        self.follow[simbolo].update(self.follow[esquerda])

                    if len(self.follow[simbolo]) != antes:
                        mudou = True

        return self.follow

    # ------------------------------------------------------------------
    # 4) CLOSURE E GOTO DOS ITENS LR(0)
    # ------------------------------------------------------------------

    def closure(self, itens):
        """Calcula CLOSURE de um conjunto de itens LR(0)."""
        resultado = set(itens)
        fila = deque(itens)

        producoes_por_nao_terminal = {}
        for indice, (esquerda, _) in enumerate(self.producoes):
            producoes_por_nao_terminal.setdefault(esquerda, []).append(indice)

        while fila:
            indice_producao, ponto = fila.popleft()
            esquerda, corpo = self.producoes[indice_producao]

            if ponto >= len(corpo):
                continue

            simbolo = corpo[ponto]
            if simbolo not in self.nao_terminais:
                continue

            for indice_nova in producoes_por_nao_terminal.get(simbolo, []):
                novo_item = (indice_nova, 0)
                if novo_item not in resultado:
                    resultado.add(novo_item)
                    fila.append(novo_item)

        return frozenset(resultado)

    def goto_itens(self, itens, simbolo):
        """Calcula GOTO(I, X)."""
        avancados = set()

        for indice_producao, ponto in itens:
            _, corpo = self.producoes[indice_producao]

            if ponto < len(corpo) and corpo[ponto] == simbolo:
                avancados.add((indice_producao, ponto + 1))

        if not avancados:
            return frozenset()

        return self.closure(avancados)

    # ------------------------------------------------------------------
    # 5) COLEÇÃO CANÔNICA DE ITENS LR(0)
    # ------------------------------------------------------------------

    def construir_colecao_canonica(self):
        inicial = self.closure({(0, 0)})
        self.estados = [inicial]
        self.transicoes = {}

        fila = deque([0])
        simbolos = sorted(self.terminais | self.nao_terminais)

        while fila:
            indice_estado = fila.popleft()
            estado = self.estados[indice_estado]

            for simbolo in simbolos:
                destino = self.goto_itens(estado, simbolo)
                if not destino:
                    continue

                if destino not in self.estados:
                    self.estados.append(destino)
                    fila.append(len(self.estados) - 1)

                indice_destino = self.estados.index(destino)
                self.transicoes[(indice_estado, simbolo)] = indice_destino

        return self.estados, self.transicoes

    # ------------------------------------------------------------------
    # 6) CONSTRUÇÃO DAS TABELAS ACTION E GOTO (SLR)
    # ------------------------------------------------------------------

    def _inserir_acao(self, estado, terminal, acao):
        chave = (estado, terminal)
        existente = self.action.get(chave)

        if existente is not None and existente != acao:
            raise ValueError(
                "Conflito SLR na tabela ACTION: "
                f"estado {estado}, símbolo '{terminal}', "
                f"ações {existente} e {acao}. "
                "A gramática pode não ser SLR(1)."
            )

        self.action[chave] = acao

    def construir_tabela_slr(self):
        if not self.estados:
            self.construir_colecao_canonica()
        if not self.follow:
            self.calcular_follow()

        self.action = {}
        self.goto = {}

        for (origem, simbolo), destino in self.transicoes.items():
            if simbolo in self.terminais:
                self._inserir_acao(origem, simbolo, ("s", destino))
            elif simbolo in self.nao_terminais:
                self.goto[(origem, simbolo)] = destino

        for indice_estado, estado in enumerate(self.estados):
            for indice_producao, ponto in estado:
                esquerda, corpo = self.producoes[indice_producao]

                if ponto != len(corpo):
                    continue

                if indice_producao == 0:
                    self._inserir_acao(
                        indice_estado,
                        self.FIM_ENTRADA,
                        ("acc",),
                    )
                else:
                    for terminal in self.follow[esquerda]:
                        self._inserir_acao(
                            indice_estado,
                            terminal,
                            ("r", indice_producao),
                        )

        return self.action, self.goto

    # ------------------------------------------------------------------
    # 7) LEITURA DOS TOKENS PRODUZIDOS PELO ANALISADOR LÉXICO
    # ------------------------------------------------------------------

    def interpretar_token_lexico(self, lexema, identificador_token):
        """
        Interpreta a saída <lexema, token> do analisador léxico.

        Formatos contemplados:
          <id, 10>       -> terminal id (endereço da TS)
          <num, 4>       -> terminal num (endereço da TS)
          <for, PR>      -> terminal for (palavra reservada)
          <+, +>         -> terminal +
          <variavel, id> -> terminal id (formato alternativo)

        O analisador léxico fornecido grava identificadores/constantes como
        <categoria, endereço> e palavras reservadas/literais como
        <lexema, token>. Por isso os dois formatos são aceitos.
        """
        lexema = lexema.strip()
        identificador_token = identificador_token.strip()

        if identificador_token == "erro!":
            raise ValueError(f"Token léxico inválido: {lexema}")

        if identificador_token == "PR":
            return lexema

        if identificador_token.isdigit():
            return lexema

        if identificador_token == lexema:
            return lexema

        if identificador_token in self.terminais:
            return identificador_token

        if lexema in self.terminais:
            return lexema

        # Última alternativa: considera o segundo campo como categoria.
        return identificador_token

    def ler_tokens_lexicos(self, caminho_tokens):
        tokens = []

        with open(caminho_tokens, "r", encoding="utf-8") as arquivo:
            for numero_linha, linha in enumerate(arquivo, start=1):
                linha = linha.strip()

                if not linha:
                    continue

                correspondencia = re.fullmatch(r"<\s*(.*?)\s*,\s*(.*?)\s*>", linha)
                if not correspondencia:
                    raise ValueError(
                        f"Arquivo léxico, linha {numero_linha}: "
                        f"formato inválido '{linha}'. Esperado <lexema, token>."
                    )

                lexema, token = correspondencia.groups()
                terminal = self.interpretar_token_lexico(lexema, token)
                tokens.append(terminal)

        return tokens

    # ------------------------------------------------------------------
    # 8) ALGORITMO DE ANÁLISE LR (PARSER SLR)
    # ------------------------------------------------------------------

    def analisar_tokens(self, tokens):
        """
        Executa o algoritmo LR usando as tabelas ACTION e GOTO.
        Retorna aceitação, histórico da pilha e mensagem.
        """
        if not self.action:
            self.construir_tabela_slr()

        entrada = list(tokens) + [self.FIM_ENTRADA]
        pilha = [0]
        historico = []
        indice = 0

        while True:
            estado = pilha[-1]
            simbolo = entrada[indice]
            acao = self.action.get((estado, simbolo))

            pilha_texto = " ".join(map(str, pilha))
            entrada_texto = " ".join(entrada[indice:])

            if acao is None:
                historico.append({
                    "pilha": pilha_texto,
                    "entrada": entrada_texto,
                    "acao": f"ERRO: sem ação para ({estado}, {simbolo})",
                })
                return False, historico, (
                    f"Erro sintático: token inesperado '{simbolo}' "
                    f"no estado {estado}."
                )

            if acao[0] == "s":
                destino = acao[1]
                historico.append({
                    "pilha": pilha_texto,
                    "entrada": entrada_texto,
                    "acao": f"SHIFT {destino}",
                })
                pilha.extend([simbolo, destino])
                indice += 1

            elif acao[0] == "r":
                indice_producao = acao[1]
                esquerda, corpo = self.producoes[indice_producao]

                historico.append({
                    "pilha": pilha_texto,
                    "entrada": entrada_texto,
                    "acao": (
                        f"REDUCE {esquerda} ::= "
                        f"{' '.join(corpo) if corpo else self.EPSILON}"
                    ),
                })

                quantidade = 2 * len(corpo)
                if quantidade:
                    del pilha[-quantidade:]

                estado_anterior = pilha[-1]
                destino = self.goto.get((estado_anterior, esquerda))

                if destino is None:
                    historico.append({
                        "pilha": " ".join(map(str, pilha)),
                        "entrada": " ".join(entrada[indice:]),
                        "acao": (
                            f"ERRO: GOTO não definido para "
                            f"({estado_anterior}, {esquerda})"
                        ),
                    })
                    return False, historico, (
                        "Erro interno na análise: transição GOTO inexistente."
                    )

                pilha.extend([esquerda, destino])

            elif acao[0] == "acc":
                historico.append({
                    "pilha": pilha_texto,
                    "entrada": entrada_texto,
                    "acao": "ACEITA",
                })
                return True, historico, "Sentença sintaticamente correta."

    # ------------------------------------------------------------------
    # 9) VISUALIZAÇÃO DAS TABELAS E DOS RESULTADOS
    # ------------------------------------------------------------------

    def formatar_first_follow(self):
        linhas = ["FIRST:"]
        for simbolo in sorted(self.nao_terminais):
            if simbolo == self.simbolo_inicial_aumentado:
                continue
            valores = ", ".join(sorted(self.first[simbolo]))
            linhas.append(f"FIRST({simbolo}) = {{ {valores} }}")

        linhas.append("\nFOLLOW:")
        for simbolo in sorted(self.nao_terminais):
            if simbolo == self.simbolo_inicial_aumentado:
                continue
            valores = ", ".join(sorted(self.follow[simbolo]))
            linhas.append(f"FOLLOW({simbolo}) = {{ {valores} }}")

        return "\n".join(linhas)

    def formatar_colecao_canonica(self):
        linhas = []

        for indice, estado in enumerate(self.estados):
            linhas.append(f"I{indice}:")

            for indice_producao, ponto in sorted(estado):
                esquerda, corpo = self.producoes[indice_producao]
                corpo_marcado = list(corpo)
                corpo_marcado.insert(ponto, "·")
                linhas.append(
                    f"  {esquerda} ::= {' '.join(corpo_marcado)}"
                )

        return "\n".join(linhas)

    def formatar_tabela_slr(self):
        terminais = sorted(self.terminais) + [self.FIM_ENTRADA]
        nao_terminais = sorted(
            nt for nt in self.nao_terminais
            if nt != self.simbolo_inicial_aumentado
        )

        cabecalho = ["Estado"] + terminais + ["|"] + nao_terminais
        largura = 12
        linhas = [" | ".join(cabecalho), "-" * (largura * len(cabecalho))]

        for estado in range(len(self.estados)):
            valores = [f"I{estado}"]

            for terminal in terminais:
                acao = self.action.get((estado, terminal))
                if acao is None:
                    valores.append("-")
                elif acao[0] == "s":
                    valores.append(f"s{acao[1]}")
                elif acao[0] == "r":
                    valores.append(f"r{acao[1]}")
                else:
                    valores.append("acc")

            valores.append("|")

            for nt in nao_terminais:
                destino = self.goto.get((estado, nt))
                valores.append(f"I{destino}" if destino is not None else "-")

            linhas.append(" | ".join(valores))

        return "\n".join(linhas)

    @staticmethod
    def formatar_historico(historico):
        linhas = [
            f"{'PILHA':<35} | {'ENTRADA':<35} | AÇÃO",
            "-" * 105,
        ]

        for passo in historico:
            linhas.append(
                f"{passo['pilha']:<35} | "
                f"{passo['entrada']:<35} | "
                f"{passo['acao']}"
            )

        return "\n".join(linhas)

    def formatar_tabela_simbolos(self):
        linhas = ["Linha | Lexema | Token", "----------------------"]

        for entrada in self.tabela_simbolos:
            linhas.append(
                f"{entrada['linha']} | "
                f"{entrada['lexema']} | "
                f"{entrada['token']}"
            )

        return "\n".join(linhas)

    # ------------------------------------------------------------------
    # 10) FLUXO COMPLETO DO GERADOR
    # ------------------------------------------------------------------

    def gerar_analisador(self):
        self.ler_gramatica()
        self.calcular_first()
        self.calcular_follow()
        self.construir_colecao_canonica()
        self.construir_tabela_slr()

        return {
            "first": self.first,
            "follow": self.follow,
            "estados": self.estados,
            "transicoes": self.transicoes,
            "action": self.action,
            "goto": self.goto,
        }

    def processar_arquivo_tokens(self, caminho_tokens, caminho_saida):
        tokens = self.ler_tokens_lexicos(caminho_tokens)
        aceita, historico, mensagem = self.analisar_tokens(tokens)

        with open(caminho_saida, "w", encoding="utf-8") as arquivo:
            arquivo.write("ANÁLISE SINTÁTICA\n")
            arquivo.write("=================\n\n")
            arquivo.write(f"Tokens de entrada: {' '.join(tokens)}\n")
            arquivo.write(f"Resultado: {mensagem}\n\n")
            arquivo.write("PILHA DE EXECUÇÃO\n")
            arquivo.write("=================\n")
            arquivo.write(self.formatar_historico(historico))
            arquivo.write("\n\nTABELA DE SÍMBOLOS\n")
            arquivo.write("=================\n")
            arquivo.write(self.formatar_tabela_simbolos())
            arquivo.write("\n")

        return aceita, historico, mensagem


# ----------------------------------------------------------------------
# 11) EXECUÇÃO
# ----------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Gerador e executor de analisador sintático SLR."
    )
    parser.add_argument(
        "gramatica",
        help="Arquivo da gramática (uma produção por linha).",
    )
    parser.add_argument(
        "tokens",
        help="Arquivo de saída do analisador léxico (<lexema, token>).",
    )
    parser.add_argument(
        "-o",
        "--saida",
        default="saida_sintatica.txt",
        help="Arquivo para salvar o resultado da análise.",
    )
    parser.add_argument(
        "-r",
        "--reservadas",
        default=None,
        help="Arquivo com palavras reservadas, uma por linha ou separadas por espaço.",
    )
    args = parser.parse_args()

    try:
        analisador = GeradorSintatico(args.gramatica, args.reservadas)
        analisador.carregar_palavras_reservadas()
        analisador.gerar_analisador()

        print("\n" + analisador.formatar_first_follow())
        print("\nCOLEÇÃO CANÔNICA DE ITENS LR(0)")
        print("================================")
        print(analisador.formatar_colecao_canonica())

        print("\nTABELA SLR (ACTION / GOTO)")
        print("=========================")
        print(analisador.formatar_tabela_slr())

        aceita, _, mensagem = analisador.processar_arquivo_tokens(
            args.tokens,
            args.saida,
        )

        print("\n" + mensagem)
        print(f"Resultado salvo em: {args.saida}")
        print("\nTABELA DE SÍMBOLOS")
        print("==================")
        print(analisador.formatar_tabela_simbolos())

        if not aceita:
            raise SystemExit(1)

    except (OSError, ValueError) as erro:
        print(f"\nErro: {erro}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()