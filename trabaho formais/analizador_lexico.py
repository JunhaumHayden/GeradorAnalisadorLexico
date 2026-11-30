from collections import deque

OPERADORES = '()|*+?.' # 🔧 caracteres com significado especial na ER (para usá-los como símbolo, escreva \+ \* \( etc.)

class NoArvore: 
    def __init__(self, valor):
        self.valor = valor 
        self.no_esquerda = None 
        self.no_direita = None 
        self.posicao = None
        self.anulavel = False
        self.firstpos = [] 
        self.lastpos = [] 
        self.followpost = [] 
        
class GeradorLexico:
    def __init__(self, caminho_arquivo):
        self.caminho_arquivo = caminho_arquivo
        self.expressoes = {}
        self.mapa_simbolos = {}
        self.followpost = {}   
        self.contador = 0
        self.afds = {}
        self.automato_completo = {}
        self.pos_fim = None # 🔧 posição do '#' (marcador de fim)
        self.escapes = {} # 🔧 símbolo escapado (\+) -> caractere original
        self.tabela_simbolos = [] # 🆕 Tabela de Símbolos: [{"linha": int, "lexema": str, "token": str}]
        self.indice_ts = {} # 🆕 mapa rápido lexema -> linha na TS

    def inicializar_tabela_simbolos(self, palavras_reservadas): # 🆕 pré-carrega palavras reservadas na TS
        self.tabela_simbolos = []
        self.indice_ts = {}
        for palavra in palavras_reservadas:
            palavra_limpa = palavra.strip()
            if palavra_limpa != "" and palavra_limpa not in self.indice_ts:
                linha = len(self.tabela_simbolos)
                self.tabela_simbolos.append({
                    "linha": linha,
                    "lexema": palavra_limpa,
                    "token": "PR"
                })
                self.indice_ts[palavra_limpa] = linha

    def _consultar_ou_inserir_ts(self, lexema, categoria): # 🆕 retorna <lexema, PR> ou <categoria, linha>
        if lexema in self.indice_ts:
            linha = self.indice_ts[lexema]
            entrada = self.tabela_simbolos[linha]
            if entrada["token"] == "PR":
                return (lexema, "PR")
            return (entrada["token"], linha)

        linha = len(self.tabela_simbolos)
        self.tabela_simbolos.append({
            "linha": linha,
            "lexema": lexema,
            "token": categoria
        })
        self.indice_ts[lexema] = linha
        return (categoria, linha)

    def _eh_operando(self, c): # 🔧 qualquer coisa que não seja operador é símbolo (inclui &, # e escapados)
        return c not in OPERADORES # 🔧

    def _tratar_escapes(self, er): # 🔧 troca \x por um símbolo reservado, para não ser confundido com operador
        resultado = "" # 🔧
        i = 0 # 🔧
        while i < len(er): # 🔧
            if er[i] == '\\': # 🔧
                if i + 1 >= len(er): # 🔧
                    raise ValueError("ER termina com '\\' sem caractere para escapar") # 🔧
                c = er[i + 1] # 🔧
                if c == '&': # 🔧
                    raise ValueError("'&' é a notação de ε e não pode ser usado como símbolo") # 🔧
                simbolo = next((k for k, v in self.escapes.items() if v == c), None) # 🔧
                if simbolo is None: # 🔧
                    simbolo = chr(0xE000 + len(self.escapes)) # 🔧
                    self.escapes[simbolo] = c # 🔧
                resultado += simbolo # 🔧
                i += 2 # 🔧
            else: # 🔧
                resultado += er[i] # 🔧
                i += 1 # 🔧
        return resultado # 🔧

    def _validar_er(self, nome, er): # 🔧 evita erros crípticos (KeyError/IndexError) com ER mal formada
        if '#' in er: # 🔧
            raise ValueError(f"ER '{nome}': '#' é reservado, use \\# para o símbolo") # 🔧
        profundidade = 0 # 🔧
        anterior = '' # 🔧
        for c in er: # 🔧
            if c == '(': # 🔧
                profundidade += 1 # 🔧
            elif c == ')': # 🔧
                profundidade -= 1 # 🔧
                if profundidade < 0: # 🔧
                    raise ValueError(f"ER '{nome}': ')' sem '(' correspondente") # 🔧
                if anterior in ('(', '|'): # 🔧
                    raise ValueError(f"ER '{nome}': falta operando antes de ')'") # 🔧
            elif c in '*+?|' and anterior in ('', '(', '|'): # 🔧
                raise ValueError(f"ER '{nome}': operador '{c}' sem operando") # 🔧
            anterior = c # 🔧
        if profundidade != 0: # 🔧
            raise ValueError(f"ER '{nome}': parênteses desbalanceados") # 🔧
        if anterior in ('', '|'): # 🔧
            raise ValueError(f"ER '{nome}': expressão vazia ou terminada em '|'") # 🔧


#############################################################################################################
# Conversão de Expressão Regular para Autômato Finito Determinístico (algoritmo apresentado no livro do Aho);
#############################################################################################################


    #########################################################################
    # 1.1) ARRUMAR EXPRESSÃO (EXPANDIR [], COLOCAR CONCATENAÇÃO, TIRAR ESPAÇOS
    #########################################################################

    def arrumar_arquivo(self):
        with open(self.caminho_arquivo, 'r', encoding='utf-8') as arquivo: # abre arquivo
            for linha in arquivo: # passa linha por linha

                # LIMPAR A EXPRESSÃO
                linha = linha.strip() # retira espaços vazios inicio e fim
                if not linha or ':' not in linha: # se a linha está vazia ou não tem ":"
                    continue # vai para próxima linha do arquivo

                nome_token, padrao_er = linha.split(':', 1) # separa expressão em dois (1 é para fazer uma vez (se veio dois :: então pega e divide só no primeiro))
                padrao_er = self._tratar_escapes(padrao_er.strip()) # 🔧
                padrao_er = padrao_er.replace(" ", "") # tirar espaços

                while ('**' in padrao_er or '++' in padrao_er or '??' in padrao_er or '*+' in padrao_er or '+*' in padrao_er or '?*' in padrao_er or '*?' in padrao_er or '?+' in padrao_er or '+?' in padrao_er):
                    padrao_er = padrao_er.replace('**', '*') 
                    padrao_er = padrao_er.replace('++', '+')
                    padrao_er = padrao_er.replace('??', '?')

                    padrao_er = padrao_er.replace('*+', '*')
                    padrao_er = padrao_er.replace('+*', '*')
                    padrao_er = padrao_er.replace('?*', '*')
                    padrao_er = padrao_er.replace('*?', '*')
                    padrao_er = padrao_er.replace('?+', '*') 
                    padrao_er = padrao_er.replace('+?', '*')
                
                # ABRIR COLCHETES
                while '[' in padrao_er: # enquanto tiver "["
                    inicio_colchete = padrao_er.find('[') # busca onde começa colchete
                    fim_colchete = padrao_er.find(']') # onde termina o colchete
                    if fim_colchete == -1: # se não achou "]" então para
                        raise ValueError(f"ER '{nome_token.strip()}': '[' sem ']' correspondente") 

                    entre_colchete = padrao_er[inicio_colchete + 1: fim_colchete] # mostrar o que tem no meio do colchete 

                    como_deixar_colchete = [] # como fica o [] no final
                    
                    i = 0
                    while i < len(entre_colchete): # passa pelos caraceres que tem no colchete
                        if i + 2 < len(entre_colchete) and entre_colchete[i + 1] == '-': # vê se está ainda dentro do colchete e ter '-' no meio
                            for valor in range(ord(entre_colchete[i]), ord(entre_colchete[i + 2]) + 1): # pega o primeiro caracter e depois final caracter (logo depois de '-') Valor ASCCI
                                como_deixar_colchete.append(chr(valor)) # transforma em caracter o número ASCII
                            i += 3 # passa para próximo conjunto (A-Z)
                        else:
                            como_deixar_colchete.append(entre_colchete[i]) # como o caso de A-Zx
                            i += 1 # próximo conjunto

                    novo_trecho = "(" + "|".join(como_deixar_colchete) + ")" # join coloca '|' sempre no meio e coloca nos extremos '(' e ')'
                    padrao_er = padrao_er[:inicio_colchete] + novo_trecho + padrao_er[fim_colchete + 1:] # coloca dentro da expressão esse novo trecho

                if ']' in padrao_er: # 🔧
                    raise ValueError(f"ER '{nome_token.strip()}': ']' sem '[' correspondente") 
                self._validar_er(nome_token.strip(), padrao_er) # 🔧

                # COMO FICA A CONCATENAÇÃO 
                como_fica_concatenacao = "" 
                for i in range(len(padrao_er)): # passa por toda a expressão 
                    caracter_atual = padrao_er[i] # pega o caracter atual
                    como_fica_concatenacao += caracter_atual # colcocar o carater atual
                    if i + 1 < len(padrao_er): # vê se está no final da expressão 
                        caracter_futuro = padrao_er[i + 1] # pega o próximo caracter
                        lado_esq = self._eh_operando(caracter_atual) or caracter_atual in [')', '*', '+', '?']
                        lado_dir = self._eh_operando(caracter_futuro) or caracter_futuro == '(' 
                        if lado_esq and lado_dir: # colocar explicitamente a concatenação 
                            como_fica_concatenacao += '.' 

                self.expressoes[nome_token.strip()] = "(" + como_fica_concatenacao + ").#" # finalizar a ordenação

        return self.expressoes

    #########################################################
    # 1.2) EXPRESSÃO REGULAR -> "PÓS-FIXA" -> ÁRVORE SINTÁTICA
    #########################################################

    def criar_arvore(self, expressao):
        # ORDENAR PARA LER POS FIXA (Algoritmo de Shunting-Yard)
        prioridade = {'*': 3, '+': 3, '?': 3, '.': 2, '|': 1, '(': 0} # prioridade das operações
        posfixa = "" # ordenação para ler
        pilha_operadores = [] 
        for char in expressao:
            if self._eh_operando(char): # numero, letra ou # já são inseridos 
                posfixa += char
            elif char == '(': # uma lista de espera (para analizar o que tem entre os colchetes)
                pilha_operadores.append(char)
            elif char == ')': # retirar da lista de espera 
                while pilha_operadores and pilha_operadores[-1] != '(':
                    posfixa += pilha_operadores.pop()
                pilha_operadores.pop()
            else:
                while (pilha_operadores and prioridade.get(pilha_operadores[-1], 0) >= prioridade[char]): # vê qual é mais forte de operadorquando vem '*', '+', etc
                    posfixa += pilha_operadores.pop()
                pilha_operadores.append(char)
        while pilha_operadores: # se ainda tem algo na pilha então adiciona
            posfixa += pilha_operadores.pop()

        arvore_no = [] # guarda a árvore ()
        for char in posfixa: # passa por todos os caracteres
            if self._eh_operando(char): # numero, letra ou # 
                arvore_no.append(NoArvore(char)) # adiciona direto o nó
            elif char in ['*', '+', '?']: # operador mas afeta 1 elemento só
                no = NoArvore(char)
                no.no_esquerda = arvore_no.pop()
                arvore_no.append(no)
            elif char in ['.', '|']: # operador mas afeta 2 elementos
                no = NoArvore(char)
                no.no_direita = arvore_no.pop()
                no.no_esquerda = arvore_no.pop()
                arvore_no.append(no)
        return arvore_no.pop() 

    ########################################################
    # 1.3) CONSTRUIR AS "FUNÇÕES" ANULÁVEL, PRIMEIRA-POST, ...
    ########################################################
    
    def construir_funcoes(self, no):
        if no is None:
            return
        self.construir_funcoes(no.no_esquerda)
        self.construir_funcoes(no.no_direita)

        if no.valor == '&': # 🔧 ε: anulável e sem posição
            no.anulavel = True # 🔧
            no.firstpos = [] # 🔧
            no.lastpos = [] # 🔧

        elif self._eh_operando(no.valor): # se é int, num ou # 🔧
            self.contador += 1 # qual é o seu número (colocar posição dele)
            no.posicao = self.contador
            self.mapa_simbolos[no.posicao] = self.escapes.get(no.valor, no.valor) # 🔧
            if no.valor == '#': # 🔧
                self.pos_fim = no.posicao # 🔧
            self.followpost[no.posicao] = []
            no.anulavel = False # não dá para anular
            no.firstpos = [no.posicao] # ele mesmo 
            no.lastpos = [no.posicao] # ele mesmo

        elif no.valor == '|':
            no.anulavel = no.no_esquerda.anulavel or no.no_direita.anulavel # verifica se algum deles é anulável
            no.firstpos = no.no_esquerda.firstpos + no.no_direita.firstpos # união dos firstposts
            no.lastpos = no.no_esquerda.lastpos + no.no_direita.lastpos # união de lastposts

        elif no.valor == '.':
            no.anulavel = no.no_esquerda.anulavel and no.no_direita.anulavel # verifica se os dois são 
            no.firstpos = no.no_esquerda.firstpos + no.no_direita.firstpos if no.no_esquerda.anulavel else list(no.no_esquerda.firstpos)
            no.lastpos = no.no_esquerda.lastpos + no.no_direita.lastpos if no.no_direita.anulavel else list(no.no_direita.lastpos)
            for i in no.no_esquerda.lastpos: # colocar na tabela qual é followpost
                for j in no.no_direita.firstpos:
                    if j not in self.followpost[i]:
                        self.followpost[i].append(j)

        elif no.valor in ['*', '+', '?']:
            no.anulavel = (no.valor != '+') or no.no_esquerda.anulavel
            no.firstpos = list(no.no_esquerda.firstpos)
            no.lastpos = list(no.no_esquerda.lastpos)
            if no.valor in ['*', '+']:
                for i in no.no_esquerda.lastpos:
                    for j in no.no_esquerda.firstpos:
                        if j not in self.followpost[i]:
                            self.followpost[i].append(j)
        return no

    ###########################################################
    # 1.4) CRIAR AUTOMATO FINITO POR MEIO DE EXPRESSÕES REGULARES
    ###########################################################
    
    def construir_estados_d(self, raiz):
        # VER ALFABETO 
        simbolos_de_entrada = []
        for p, s in self.mapa_simbolos.items(): # 🔧
            if p != self.pos_fim and s not in simbolos_de_entrada: # 🔧
                simbolos_de_entrada.append(s)
        
        # ALGORÍTIMO AHO EM SI
        inicial = sorted(raiz.firstpos)
        estados_d = [inicial] # lista com todos os estados descobertos
        nao_marcados = [inicial] 
        dtran = [] # tabela de transições: dtran[i][a] = número do estado destino

        while nao_marcados: 
            T = nao_marcados.pop(0) # marcar T (retira o primeiro elemento da lista)
            transicoes = {} # transições de T
            for a in simbolos_de_entrada: # para cada símbolo de entrada a
                U = [] # U = lista vazia
                for p in T: # para cada posição p que está em T
                    if self.mapa_simbolos[p] == a: # só interessa se o símbolo da posição p for a
                        for destino in self.followpost[p]: # faz o papel do U.update()
                            if destino not in U:
                                U.append(destino)
                if U: # se U não é vazio, existe transição com a
                    U.sort() # ordena U 
                    if U not in estados_d: # se U ainda não está em Destados
                        estados_d.append(U) # adiciona U em Destados
                        nao_marcados.append(U) # U entra na fila como não marcado
                    transicoes[a] = estados_d.index(U) 
            dtran.append(transicoes)

        # DESCOBRIR ESTADOS FINAIS
        # 1. descobrir posição do '#'
        pos_hashtag = -1
        for posicao, simbolo in self.mapa_simbolos.items():
            if posicao == self.pos_fim: # 🔧
                pos_hashtag = posicao
                break 
        # 2. descobrir quais estados são finais
        finais = []
        for i in range(len(estados_d)):
            estado_atual = estados_d[i]
            # Se o número do '#' estiver dentro desse estado, ele é um estado final!
            if pos_hashtag in estado_atual: 
                finais.append(i)        
        return estados_d, dtran, finais, simbolos_de_entrada

    #########################################################################
    # 2.1) MINIMIZAÇÃO DE AUTÔMATOS FINITOS
    #########################################################################

    def _eliminar_estados_inalcancaveis(self, n, dtran, simbolos):
        alcancaveis = {0}
        fila = deque([0])

        # BFS para identificação dos estados alcançáveis
        while fila:
            atual = fila.popleft()
            for s in simbolos:
                dest = dtran[atual].get(s)
                if dest is not None and dest not in alcancaveis:
                    alcancaveis.add(dest)
                    fila.append(dest)

        return [s for s in range(n) if s in alcancaveis]
        
    def _eliminar_estados_mortos(self, estados_validos, finais_set, dtran):
        validos_set = set(estados_validos)
        reverso = {s: [] for s in validos_set}

        # transições reversas para facilitar a busca
        for origem in validos_set:
            for dest in dtran[origem].values():
                if dest in reverso:
                    reverso[dest].append(origem)

        vivos = {f for f in finais_set if f in validos_set}
        fila = deque(vivos)

        # BFS para identificação dos estados vivos
        while fila:
            atual = fila.popleft()
            for ant in reverso[atual]:
                if ant not in vivos:
                    vivos.add(ant)
                    fila.append(ant)

        return [s for s in estados_validos if s in vivos]
        
    def _construir_classes_equivalencia(self, estados_ativos, finais_set, dtran, simbolos):
        ativos_set = set(estados_ativos)
        SEM_DESTINO = -1

        def prox(estado, sym):
            dest = dtran[estado].get(sym)
            return dest if dest in ativos_set else SEM_DESTINO

        grupo_finais = [s for s in estados_ativos if s in finais_set]
        grupo_nao_finais = [s for s in estados_ativos if s not in finais_set]

        particoes = []
        if grupo_finais:
            particoes.append(grupo_finais)
        if grupo_nao_finais:
            particoes.append(grupo_nao_finais)

        mudou = True
        while mudou:
            mudou = False
            id_ce = {SEM_DESTINO: len(particoes)}
            for idx_ce, ce in enumerate(particoes):
                for s in ce:
                    id_ce[s] = idx_ce

            novas_particoes = []
            for ce in particoes:
                if len(ce) <= 1:
                    novas_particoes.append(ce)
                    continue

                assinaturas = {}
                for s in ce:
                    chave = tuple(id_ce[prox(s, sym)] for sym in simbolos)
                    assinaturas.setdefault(chave, []).append(s)

                if len(assinaturas) > 1:
                    mudou = True
                novas_particoes.extend(assinaturas.values())

            particoes = novas_particoes

        return particoes
        
    def _construir_afd_minimo(self, particoes, estados, finais_set, dtran, simbolos):
        idx_q0 = next((i for i, ce in enumerate(particoes) if 0 in ce), 0)
        if idx_q0 != 0:
            particoes[0], particoes[idx_q0] = particoes[idx_q0], particoes[0]

        ce_de_estado = {}
        for idx_ce, ce in enumerate(particoes):
            for s in ce:
                ce_de_estado[s] = idx_ce

        novos_estados = [
            sorted({pos for s in ce for pos in estados[s]})
            for ce in particoes
        ]

        novo_dtran = []
        for ce in particoes:
            representante = ce[0]
            trans = {}
            for sym in simbolos:
                dest = dtran[representante].get(sym)
                if dest is not None and dest in ce_de_estado:
                    trans[sym] = ce_de_estado[dest]
            novo_dtran.append(trans)

        novos_finais = sorted({
            idx_ce for idx_ce, ce in enumerate(particoes)
            if any(s in finais_set for s in ce)
        })

        return novos_estados, novo_dtran, novos_finais, simbolos
        
    def minimizar_afd(self, estados, dtran, finais, simbolos):
        n = len(estados)
        if n == 0:
            return estados, dtran, finais, simbolos

        finais_set = set(finais)

        alcancaveis = self._eliminar_estados_inalcancaveis(n, dtran, simbolos)
        estados_vivos = self._eliminar_estados_mortos(alcancaveis, finais_set, dtran)

        if not estados_vivos:
            return [], [], [], simbolos

        particoes = self._construir_classes_equivalencia(
            estados_vivos, finais_set, dtran, simbolos
        )

        return self._construir_afd_minimo(
            particoes, estados, finais_set, dtran, simbolos
        )

    def minimizar_afds(self):
        for nome, (estados, dtran, finais, simbolos) in self.afds.items():
            self.afds[nome] = self.minimizar_afd(estados, dtran, finais, simbolos)
        return self.afds

    #########################################################################
    # 3.1) UNIÃO DE AUTÔMATOS VIA E-TRANSIÇÃO
    #########################################################################
    def unir_afds_com_epsilon(self):
        qtd_estado = 1 
        novo_dtran = {0: {'&': []}}         
        novos_finais = {} 
        simbolos_totais = ['&']
        for nome_token, (estados, dtran, finais, simbolos_de_entrada) in self.afds.items():
            qtd_estados = len(estados)            
            estado_inicial_afd = 0 + qtd_estado
            novo_dtran[0]['&'].append(estado_inicial_afd)

            # ADICIONA NA TABELA DE ALFABETO NOVO SIMBOLO
            for simbolo in simbolos_de_entrada:
                if simbolo not in simbolos_totais:
                    simbolos_totais.append(simbolo)
            
            # COPIA TODAS AS TRANSIÇÕES MAS PARA NÃO FICAR VARIAS ESTADO 1, 1 E 1 RENUMERA 
            for estado_antigo in range(qtd_estados):
                novo_estado = estado_antigo + qtd_estado
                novo_dtran[novo_estado] = {}
                
                transicoes = dtran[estado_antigo]
                for simbolo, destino_antigo in transicoes.items():
                    novo_dtran[novo_estado][simbolo] = [destino_antigo + qtd_estado]
                    
            # RENUMERAR ESTADO FINAIS
            for f in finais:
                novos_finais[f + qtd_estado] = nome_token

            qtd_estado += qtd_estados
            
        return novo_dtran, novos_finais, simbolos_totais

    #########################################################################
    # 4.1) DETERMINIZAÇÃO DE AUTÔMATOS
    #########################################################################
    
    def _epsilon_fecho(self, estados_iniciais, dtran_afnd, simbolo_eps='&'):
        fecho = set(estados_iniciais)
        fila = deque(estados_iniciais)

        while fila:
            atual = fila.popleft()
            for dest in dtran_afnd.get(atual, {}).get(simbolo_eps, []):
                if dest not in fecho:
                    fecho.add(dest)
                    fila.append(dest)

        return sorted(fecho)

    def determinizar_afnd(self, dtran_afnd, finais_afnd, simbolos_afnd, estado_inicial=0):
        simbolos_afd = [s for s in simbolos_afnd if s != '&']

        inicial = self._epsilon_fecho([estado_inicial], dtran_afnd)
        estados_d = [inicial]
        nao_marcados = deque([inicial])
        dtran_d = []

        while nao_marcados:
            T = nao_marcados.popleft()
            trans = {}

            for sym in simbolos_afd:
                alcancados_sym = []
                for q in T:
                    for dest in dtran_afnd.get(q, {}).get(sym, []):
                        if dest not in alcancados_sym:
                            alcancados_sym.append(dest)

                if alcancados_sym:
                    U = self._epsilon_fecho(alcancados_sym, dtran_afnd)
                    if U not in estados_d:
                        estados_d.append(U)
                        nao_marcados.append(U)
                    trans[sym] = estados_d.index(U)

            dtran_d.append(trans)

        finais_d = []
        tokens_por_estado = {}

        for idx, subconjunto in enumerate(estados_d):
            tokens_encontrados = [
                finais_afnd[q] for q in subconjunto if q in finais_afnd
            ]
            if tokens_encontrados:
                finais_d.append(idx)
                tokens_por_estado[idx] = tokens_encontrados[0]

        # tokens_por_estado guarda o token correspondente a cada um dos estados finais do automato resultante
        return estados_d, dtran_d, finais_d, simbolos_afd, tokens_por_estado
    
    #########################################################################
    # 5.1) EXECUÇÃO DO AFD PARA UMA SENTENÇA
    #########################################################################
    
    def simular_sentenca_afd(self, sentenca, dtran_d, finais_d, tokens_por_estado, estado_inicial=0):
        estado = estado_inicial
        finais_set = set(finais_d)

        for simbolo in sentenca:
            if simbolo not in dtran_d[estado]:
                return (sentenca, "erro!")
            estado = dtran_d[estado][simbolo]

        if estado in finais_set:
            er_correspondente = tokens_por_estado[estado]
            if er_correspondente in ("id", "num", "const"): # 🆕 consulta/insere na TS (<for, PR> ou <id, linha>)
                return self._consultar_ou_inserir_ts(sentenca, er_correspondente)
            return (sentenca, sentenca) # 🆕 símbolos literais/operadores saem como <+, +>, <(, (>

        return (sentenca, "erro!")
        
    def processar_arquivo_sentencas(
        self,
        caminho_entrada,
        caminho_saida,
        dtran_d,
        finais_d,
        tokens_por_estado,
        palavras_reservadas=None, # 🆕 opcionalmente recebe a lista de palavras reservadas
        estado_inicial=0,
        ignorar_linhas_vazias=True,
    ):
        if palavras_reservadas is not None: # 🆕
            self.inicializar_tabela_simbolos(palavras_reservadas) # 🆕

        tokens_gerados = []

        with open(caminho_entrada, "r", encoding="utf-8") as arq_in:
            for sentenca in arq_in.read().split(): # 🔧 cada palavra (separada por espaço/quebra de linha) é um lexema

                if ignorar_linhas_vazias and sentenca == "":
                    continue

                sentenca_res, er_ou_erro = self.simular_sentenca_afd(
                    sentenca, dtran_d, finais_d, tokens_por_estado, estado_inicial
                )
                tokens_gerados.append((sentenca_res, er_ou_erro))

        with open(caminho_saida, "w", encoding="utf-8") as arq_out:
            for sentenca_res, er_ou_erro in tokens_gerados:
                arq_out.write(f"<{sentenca_res}, {er_ou_erro}>\n")

        return tokens_gerados
    
    ##########################
    # 0) UMA AFD POR EXPRESSÃO
    ##########################
    def gerar_afd(self):
        for nome, er in self.expressoes.items():
            self.mapa_simbolos = {}       
            self.followpost = {}
            self.contador = 0
            self.pos_fim = None # 🔧

            raiz = self.criar_arvore(er)
            self.construir_funcoes(raiz)
            estados, dtran, finais, simbolos_de_entrada = self.construir_estados_d(raiz)

            self.afds[nome] = (estados, dtran, finais, simbolos_de_entrada)
        return self.afds

    def formatar_tabela_afd(self, nome_token):
        estados, dtran, finais, simbolos = self.afds[nome_token]
        finais_set = set(finais)
        cabecalho = ["Estado"] + simbolos + ["Final"]
        linhas = [" | ".join(cabecalho), "-" * (12 + 8 * len(simbolos))]

        for idx, trans in enumerate(dtran):
            marcador = "SIM" if idx in finais_set else "NAO"
            linha_vals = [f"q{idx}"]
            for s in simbolos:
                dest = trans.get(s)
                linha_vals.append(f"q{dest}" if dest is not None else "-")
            linha_vals.append(marcador)
            linhas.append(" | ".join(linha_vals))

        return "\n".join(linhas)

    def formatar_tabela_lexica(self, estados_d, dtran_d, finais_d, simbolos_afd, tokens_por_estado):
        finais_set = set(finais_d)
        cabecalho = ["Estado"] + simbolos_afd + ["Token"]
        linhas = [" | ".join(cabecalho), "-" * (12 + 8 * len(simbolos_afd))]

        for idx, trans in enumerate(dtran_d):
            token = tokens_por_estado.get(idx, "-" if idx not in finais_set else "FINAL")
            linha_vals = [f"E{idx}"]
            for s in simbolos_afd:
                dest = trans.get(s)
                linha_vals.append(f"E{dest}" if dest is not None else "-")
            linha_vals.append(str(token))
            linhas.append(" | ".join(linha_vals))

        return "\n".join(linhas)

if __name__ == "__main__":
    analisador = GeradorLexico("arquivo.txt")
    analisador.arrumar_arquivo()
    analisador.gerar_afd()
    analisador.minimizar_afds()

    dtran_afnd, finais_afnd, simbolos = analisador.unir_afds_com_epsilon()

    print("Transições (AFND):", dtran_afnd)
    print("Finais:", finais_afnd)
    print("Alfabeto:", simbolos)
    estados_d, dtran_d, finais_d, simbolos_afd, tokens_por_estado = analisador.determinizar_afnd( 
        dtran_afnd, finais_afnd, simbolos 
    )
    analisador.automato_completo = { 
        "estados": estados_d,
        "dtran": dtran_d, 
        "finais": finais_d,
        "simbolos": simbolos_afd,
        "tokens_por_estado": tokens_por_estado,
    } 
    print("Estados AFD:", estados_d)
    print("Transições AFD:", dtran_d) 
    print("Finais AFD:", finais_d) 
    print("Tokens por estado:", tokens_por_estado)