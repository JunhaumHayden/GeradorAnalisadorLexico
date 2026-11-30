import copy
import os
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from analizador_lexico import GeradorLexico


class InterfaceGeradorLexico:
    def __init__(self, root):
        self.root = root
        self.root.title("Gerador de Analisador Léxico")
        self.root.geometry("1120x740")

        self.gerador = None
        self.afds_originais = {}
        self.afds_minimizados = {}
        self.dtran_afnd = None
        self.finais_afnd = None
        self.simbolos_afnd = None
        self.automato_completo = None
        self.tokens_gerados = []

        self._construir_interface()

    def _construir_interface(self):
        # Barra superior de botões
        barra = ttk.Frame(self.root, padding=(10, 8))
        barra.pack(fill=tk.X)

        ttk.Button(barra, text="Abrir ERs (.txt)", command=self._abrir_ers).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(barra, text="Abrir Entrada (.txt)", command=self._abrir_entrada).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Button(barra, text="1. Gerar AFDs", command=self._acao_gerar_afds).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(barra, text="2. Minimizar AFDs", command=self._acao_minimizar_afds).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(barra, text="3. Unir (&) e Determinizar", command=self._acao_unir_determinizar).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(barra, text="4. Analisar Sentenças", command=self._acao_analisar).pack(side=tk.LEFT, padx=(0, 6))

        ttk.Button(barra, text="Salvar Tokens (.txt)", command=self._salvar_tokens).pack(side=tk.RIGHT)
        ttk.Button(barra, text="Salvar Tabelas (.txt)", command=self._salvar_tabelas).pack(side=tk.RIGHT, padx=(0, 6))

        # Painel dividido: esquerda (entradas) | direita (saídas e tabelas)
        painel = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        painel.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        esquerda = ttk.Frame(painel)
        painel.add(esquerda, weight=1)

        box_er = ttk.LabelFrame(esquerda, text="Definições Regulares (nome: ER)", padding=6)
        box_er.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        self.editor_er = scrolledtext.ScrolledText(box_er, font=("Consolas", 10), height=14, wrap=tk.NONE)
        self.editor_er.pack(fill=tk.BOTH, expand=True)

        box_src = ttk.LabelFrame(esquerda, text="Sentenças / Texto de Entrada (uma por linha)", padding=6)
        box_src.pack(fill=tk.BOTH, expand=True)
        self.editor_src = scrolledtext.ScrolledText(box_src, font=("Consolas", 10), height=14, wrap=tk.NONE)
        self.editor_src.pack(fill=tk.BOTH, expand=True)

        self.abas = ttk.Notebook(painel)
        painel.add(self.abas, weight=2)

        self.out_tokens = self._criar_aba(self.abas, "Tokens Reconhecidos")
        self.out_tabela_lexica = self._criar_aba(self.abas, "Tabela Léxica (AFD Final)")
        self.out_afds = self._criar_aba(self.abas, "AFDs por ER (Original / Minimizado)")
        self.out_afnd = self._criar_aba(self.abas, "AFND (União com &)")
        self.out_logs = self._criar_aba(self.abas, "Resumo / Logs")

        self._carregar_exemplo_inicial()

    def _criar_aba(self, notebook, titulo):
        frame = ttk.Frame(notebook, padding=6)
        notebook.add(frame, text=titulo)

        container = ttk.Frame(frame)
        container.pack(fill=tk.BOTH, expand=True)

        scroll_y = ttk.Scrollbar(container, orient=tk.VERTICAL)
        scroll_x = ttk.Scrollbar(container, orient=tk.HORIZONTAL)

        texto = tk.Text(
            container,
            font=("Consolas", 10),
            wrap=tk.NONE,
            yscrollcommand=scroll_y.set,
            xscrollcommand=scroll_x.set,
        )
        scroll_y.config(command=texto.yview)
        scroll_x.config(command=texto.xview)

        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        texto.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        return texto

    def _definir_texto(self, widget, conteudo):
        widget.delete("1.0", tk.END)
        widget.insert("1.0", conteudo)

    def _carregar_exemplo_inicial(self):
        if os.path.isfile("arquivo.txt"):
            with open("arquivo.txt", "r", encoding="utf-8") as arq:
                self._definir_texto(self.editor_er, arq.read())
        else:
            self._definir_texto(
                self.editor_er,
                "id: [a-zA-Z]([a-zA-Z] | [0-9])*\nnum: [1-9]([0-9])* | 0\n",
            )

        if os.path.isfile("entrada.txt"):
            with open("entrada.txt", "r", encoding="utf-8") as arq:
                self._definir_texto(self.editor_src, arq.read())
        else:
            self._definir_texto(
                self.editor_src,
                "a1\n0\nteste2\n21\nalpha123\n3444\na43teste\n",
            )

    def _abrir_ers(self):
        caminho = filedialog.askopenfilename(
            title="Selecionar Definições Regulares",
            filetypes=[("Arquivos de texto", "*.txt"), ("Todos", "*.*")],
        )
        if caminho:
            with open(caminho, "r", encoding="utf-8") as arq:
                self._definir_texto(self.editor_er, arq.read())

    def _abrir_entrada(self):
        caminho = filedialog.askopenfilename(
            title="Selecionar Arquivo de Entrada",
            filetypes=[("Arquivos de texto", "*.txt"), ("Todos", "*.*")],
        )
        if caminho:
            with open(caminho, "r", encoding="utf-8") as arq:
                self._definir_texto(self.editor_src, arq.read())

    def _formatar_tabela_afd_dados(self, titulo, estados, dtran, finais, simbolos):
        finais_set = set(finais)
        largura_col = 5
        cabecalho = ["Estado".ljust(8)] + [s.center(largura_col) for s in simbolos] + ["Final".center(7)]
        linha_cab = " | ".join(cabecalho)
        separador = "-" * len(linha_cab)

        linhas = [titulo, separador, linha_cab, separador]
        for idx, trans in enumerate(dtran):
            marcador = "SIM" if idx in finais_set else "NAO"
            celulas = [f"q{idx}".ljust(8)]
            for s in simbolos:
                dest = trans.get(s)
                val = f"q{dest}" if dest is not None else "-"
                celulas.append(val.center(largura_col))
            celulas.append(marcador.center(7))
            linhas.append(" | ".join(celulas))

        linhas.append("")
        return "\n".join(linhas)

    def _formatar_tabela_afnd_dados(self, dtran_afnd, finais_afnd, simbolos_afnd):
        largura_col = 10
        cabecalho = ["Estado".ljust(8)] + [s.center(largura_col) for s in simbolos_afnd] + ["Token".center(12)]
        linha_cab = " | ".join(cabecalho)
        separador = "-" * len(linha_cab)

        linhas = ["AFND (União com &-transição)", separador, linha_cab, separador]
        for estado in sorted(dtran_afnd.keys()):
            trans = dtran_afnd[estado]
            celulas = [f"q{estado}".ljust(8)]
            for s in simbolos_afnd:
                destinos = trans.get(s, [])
                texto_dest = ",".join(f"q{d}" for d in destinos) if destinos else "-"
                celulas.append(texto_dest.center(largura_col))
            token = finais_afnd.get(estado, "-")
            celulas.append(str(token).center(12))
            linhas.append(" | ".join(celulas))

        linhas.append("")
        return "\n".join(linhas)

    def _formatar_tabela_lexica_dados(self, dtran_d, finais_d, simbolos_afd, tokens_por_estado):
        finais_set = set(finais_d)
        largura_col = 5
        cabecalho = ["Estado".ljust(8)] + [s.center(largura_col) for s in simbolos_afd] + ["Token".center(12)]
        linha_cab = " | ".join(cabecalho)
        separador = "-" * len(linha_cab)

        linhas = ["Tabela de Análise Léxica (AFD Determinizado)", separador, linha_cab, separador]
        for idx, trans in enumerate(dtran_d):
            celulas = [f"E{idx}".ljust(8)]
            for s in simbolos_afd:
                dest = trans.get(s)
                val = f"E{dest}" if dest is not None else "-"
                celulas.append(val.center(largura_col))
            token = tokens_por_estado.get(idx, "-" if idx not in finais_set else "FINAL")
            celulas.append(str(token).center(12))
            linhas.append(" | ".join(celulas))

        linhas.append("")
        return "\n".join(linhas)

    def _atualizar_aba_afds(self):
        secoes = []
        for nome in self.afds_originais:
            est, dt, fin, sym = self.afds_originais[nome]
            secoes.append(self._formatar_tabela_afd_dados(f"AFD Original — {nome}", est, dt, fin, sym))
            if nome in self.afds_minimizados:
                est_m, dt_m, fin_m, sym_m = self.afds_minimizados[nome]
                secoes.append(self._formatar_tabela_afd_dados(f"AFD Minimizado — {nome}", est_m, dt_m, fin_m, sym_m))
        self._definir_texto(self.out_afds, "\n".join(secoes))

    def _acao_gerar_afds(self):
        conteudo_er = self.editor_er.get("1.0", tk.END).strip()
        if not conteudo_er:
            messagebox.showwarning("Aviso", "Digite ou abra as definições regulares primeiro.")
            return

        caminho_temp = None
        try:
            with tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt", encoding="utf-8") as tmp:
                tmp.write(conteudo_er + "\n")
                caminho_temp = tmp.name

            self.gerador = GeradorLexico(caminho_temp)
            self.gerador.arrumar_arquivo()
            self.gerador.gerar_afd()

            self.afds_originais = copy.deepcopy(self.gerador.afds)
            self.afds_minimizados = {}
            self.automato_completo = None

            self._atualizar_aba_afds()
            self.abas.select(self.out_afds.master.master)

            logs = [f"[OK] Expressões processadas: {list(self.gerador.expressoes.keys())}"]
            for nome, (est, _, _, _) in self.afds_originais.items():
                logs.append(f"  - {nome}: {len(est)} estado(s) no AFD original")
            self._definir_texto(self.out_logs, "\n".join(logs))
        except Exception as exc:
            messagebox.showerror("Erro ao gerar AFDs", str(exc))
        finally:
            if caminho_temp and os.path.exists(caminho_temp):
                os.remove(caminho_temp)

    def _acao_minimizar_afds(self):
        if self.gerador is None or not self.afds_originais:
            self._acao_gerar_afds()
            if self.gerador is None:
                return

        try:
            self.gerador.afds = copy.deepcopy(self.afds_originais)
            self.gerador.minimizar_afds()
            self.afds_minimizados = copy.deepcopy(self.gerador.afds)

            self._atualizar_aba_afds()
            self.abas.select(self.out_afds.master.master)

            logs = [self.out_logs.get("1.0", tk.END).strip(), "", "[OK] Minimização concluída:"]
            for nome in self.afds_minimizados:
                antes = len(self.afds_originais[nome][0])
                depois = len(self.afds_minimizados[nome][0])
                logs.append(f"  - {nome}: {antes} estado(s) -> {depois} estado(s)")
            self._definir_texto(self.out_logs, "\n".join(logs))
        except Exception as exc:
            messagebox.showerror("Erro ao minimizar AFDs", str(exc))

    def _acao_unir_determinizar(self):
        if self.gerador is None or not self.afds_originais:
            self._acao_gerar_afds()
            if self.gerador is None:
                return

        try:
            if not self.afds_minimizados:
                self._acao_minimizar_afds()

            self.dtran_afnd, self.finais_afnd, self.simbolos_afnd = self.gerador.unir_afds_com_epsilon()
            estados_d, dtran_d, finais_d, simbolos_afd, tokens_por_estado = self.gerador.determinizar_afnd(
                self.dtran_afnd, self.finais_afnd, self.simbolos_afnd
            )
            self.automato_completo = {
                "estados": estados_d,
                "dtran": dtran_d,
                "finais": finais_d,
                "simbolos": simbolos_afd,
                "tokens_por_estado": tokens_por_estado,
            }
            self.gerador.automato_completo = self.automato_completo

            self._definir_texto(
                self.out_afnd,
                self._formatar_tabela_afnd_dados(self.dtran_afnd, self.finais_afnd, self.simbolos_afnd),
            )
            self._definir_texto(
                self.out_tabela_lexica,
                self._formatar_tabela_lexica_dados(dtran_d, finais_d, simbolos_afd, tokens_por_estado),
            )
            self.abas.select(self.out_tabela_lexica.master.master)

            logs = [
                self.out_logs.get("1.0", tk.END).strip(),
                "",
                f"[OK] AFND unido com '&': {len(self.dtran_afnd)} estado(s)",
                f"[OK] Tabela léxica determinizada: {len(estados_d)} estado(s) | Finais: {finais_d}",
            ]
            self._definir_texto(self.out_logs, "\n".join(logs))
        except Exception as exc:
            messagebox.showerror("Erro na união/determinização", str(exc))

    def _acao_analisar(self):
        if self.automato_completo is None:
            self._acao_unir_determinizar()
            if self.automato_completo is None:
                return

        try:
            linhas_entrada = self.editor_src.get("1.0", tk.END).split() # 🔧 cada palavra (separada por espaço/quebra de linha) é um lexema
            self.tokens_gerados = []

            for linha in linhas_entrada:
                sentenca = linha.rstrip("\r\n")
                if sentenca == "":
                    continue
                resultado = self.gerador.simular_sentenca_afd(
                    sentenca,
                    self.automato_completo["dtran"],
                    self.automato_completo["finais"],
                    self.automato_completo["tokens_por_estado"],
                )
                self.tokens_gerados.append(resultado)

            erros = sum(1 for _, padrao in self.tokens_gerados if padrao == "erro!")
            cabecalho = f"Total de tokens: {len(self.tokens_gerados)} | Erros: {erros}\n" + "-" * 45
            corpo = "\n".join(f"<{lexema}, {padrao}>" for lexema, padrao in self.tokens_gerados)
            self._definir_texto(self.out_tokens, cabecalho + "\n" + corpo)
            self.abas.select(self.out_tokens.master.master)
        except Exception as exc:
            messagebox.showerror("Erro ao analisar sentenças", str(exc))

    def _salvar_tokens(self):
        if not self.tokens_gerados:
            messagebox.showwarning("Aviso", "Analise as sentenças primeiro.")
            return
        caminho = filedialog.asksaveasfilename(
            title="Salvar Lista de Tokens",
            defaultextension=".txt",
            initialfile="saida_tokens.txt",
            filetypes=[("Arquivos de texto", "*.txt")],
        )
        if caminho:
            with open(caminho, "w", encoding="utf-8") as arq:
                for lexema, padrao in self.tokens_gerados:
                    arq.write(f"<{lexema}, {padrao}>\n")
            messagebox.showinfo("Sucesso", f"Tokens salvos em:\n{caminho}")

    def _salvar_tabelas(self):
        if self.automato_completo is None:
            messagebox.showwarning("Aviso", "Gere e determinize o analisador primeiro.")
            return
        caminho = filedialog.asksaveasfilename(
            title="Salvar Tabelas do Analisador",
            defaultextension=".txt",
            initialfile="tabelas_lexicas.txt",
            filetypes=[("Arquivos de texto", "*.txt")],
        )
        if caminho:
            with open(caminho, "w", encoding="utf-8") as arq:
                arq.write(self.out_afds.get("1.0", tk.END) + "\n")
                arq.write("=" * 60 + "\n\n")
                arq.write(self.out_afnd.get("1.0", tk.END) + "\n")
                arq.write("=" * 60 + "\n\n")
                arq.write(self.out_tabela_lexica.get("1.0", tk.END))
            messagebox.showinfo("Sucesso", f"Tabelas salvas em:\n{caminho}")


if __name__ == "__main__":
    raiz = tk.Tk()
    app = InterfaceGeradorLexico(raiz)
    raiz.mainloop()