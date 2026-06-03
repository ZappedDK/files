"""
interface.py - Interface gráfica principal do AnyDesk Manager Pro
Construída com customtkinter para visual moderno e profissional
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, ttk
import threading
import subprocess
import platform
import os
import sys
from typing import Optional, List, Dict

import database as db


# ─────────────────────────────────────────────
#  Constantes de tema e cores
# ─────────────────────────────────────────────
CORES = {
    "bg_primary":    "#0D1117",
    "bg_secondary":  "#161B22",
    "bg_card":       "#1C2128",
    "bg_hover":      "#21262D",
    "bg_input":      "#0D1117",
    "accent_blue":   "#1F6FEB",
    "accent_green":  "#238636",
    "accent_red":    "#DA3633",
    "accent_orange": "#D29922",
    "accent_purple": "#8B5CF6",
    "text_primary":  "#E6EDF3",
    "text_secondary":"#8B949E",
    "text_muted":    "#484F58",
    "border":        "#30363D",
    "online":        "#3FB950",
    "offline":       "#F85149",
    "warning":       "#D29922",
    "star":          "#F1C40F",
}

TIPOS_MAQUINA = ["PDV", "Servidor", "Retaguarda", "Infraestrutura", "Desktop", "Notebook", "Outro"]

TIPO_CORES = {
    "PDV":            "#1F6FEB",
    "Servidor":       "#8B5CF6",
    "Retaguarda":     "#D29922",
    "Infraestrutura": "#238636",
    "Desktop":        "#0CA4A5",
    "Notebook":       "#E36209",
    "Outro":          "#6E7681",
}


# ─────────────────────────────────────────────
#  Helpers de ping / conexão
# ─────────────────────────────────────────────

def ping_ip(ip: str, timeout: int = 1) -> bool:
    """Realiza ping no IP e retorna True se online."""
    ip = ip.strip()
    # ID do AnyDesk (somente dígitos) não é um IP — não faz ping
    if ip.isdigit():
        return None  # indeterminado
    try:
        if platform.system().lower() == "windows":
            cmd = ["ping", "-n", "1", "-w", str(timeout * 1000), ip]
        else:
            cmd = ["ping", "-c", "1", "-W", str(timeout), ip]
        result = subprocess.run(cmd, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=timeout + 1)
        return result.returncode == 0
    except Exception:
        return False


def _copiar_clipboard(texto: str):
    """Copia texto para a área de transferência (thread-safe)."""
    try:
        # Tenta pyperclip primeiro (mais confiável)
        import pyperclip
        pyperclip.copy(texto)
        return
    except Exception:
        pass
    try:
        # Fallback: usa subprocess no Windows para chamar clip.exe
        if platform.system().lower() == "windows":
            proc = subprocess.Popen(
                ["clip"], stdin=subprocess.PIPE, close_fds=False
            )
            proc.communicate(input=texto.encode("utf-16-le"))
    except Exception:
        pass


def conectar_anydesk(ip: str, anydesk_path: str, maquina_id: int, senha: str = ""):
    """Abre conexão AnyDesk, copia senha e registra no histórico."""
    try:
        db.registrar_conexao(maquina_id)

        # Determinar senha: específica da máquina ou padrão global
        senha_usar = senha.strip() if senha.strip() else db.get_config("senha_padrao", "")

        # Copiar senha para clipboard em thread separada (não bloqueia UI)
        if senha_usar:
            threading.Thread(target=_copiar_clipboard, args=(senha_usar,), daemon=True).start()

        if platform.system().lower() == "windows":
            import ctypes
            ctypes.windll.shell32.ShellExecuteW(
                None, "open", anydesk_path, ip, None, 1
            )
        else:
            subprocess.Popen([anydesk_path, ip])

    except FileNotFoundError:
        messagebox.showerror(
            "AnyDesk não encontrado",
            f"Não foi possível localizar o AnyDesk em:\n{anydesk_path}\n\n"
            "Verifique o caminho nas configurações.",
        )
    except Exception as e:
        messagebox.showerror("Erro ao conectar", str(e))


# ─────────────────────────────────────────────
#  Diálogo de Cadastro / Edição
# ─────────────────────────────────────────────

class DialogoMaquina(ctk.CTkToplevel):
    """Janela modal para cadastro e edição de máquinas."""

    def __init__(self, parent, maquina_id: Optional[int] = None):
        super().__init__(parent)
        self.parent = parent
        self.maquina_id = maquina_id
        self.resultado = False

        self.title("Cadastrar Máquina" if maquina_id is None else "Editar Máquina")
        self.geometry("520x700")
        self.resizable(True, True)
        self.configure(fg_color=CORES["bg_secondary"])
        self.grab_set()
        self.focus()

        # Centralizar
        self.update_idletasks()
        px = parent.winfo_x() + (parent.winfo_width() - 520) // 2
        py = parent.winfo_y() + (parent.winfo_height() - 560) // 2
        self.geometry(f"+{px}+{py}")

        self._build_ui()

        # Preencher campos se for edição
        if maquina_id is not None:
            self._carregar_dados(maquina_id)

    def _label(self, parent, text):
        return ctk.CTkLabel(parent, text=text, font=ctk.CTkFont("Consolas", 12),
                            text_color=CORES["text_secondary"])

    def _entry(self, parent, placeholder=""):
        return ctk.CTkEntry(
            parent, placeholder_text=placeholder,
            fg_color=CORES["bg_input"], border_color=CORES["border"],
            text_color=CORES["text_primary"], height=40,
            font=ctk.CTkFont("Consolas", 13),
        )

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color=CORES["bg_card"], corner_radius=0, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        icon = "✏️" if self.maquina_id else "➕"
        title = "Editar Máquina" if self.maquina_id else "Nova Máquina"
        ctk.CTkLabel(header, text=f"  {icon}  {title}",
                     font=ctk.CTkFont("Consolas", 16, "bold"),
                     text_color=CORES["text_primary"]).pack(side="left", padx=20)

        # Body (scrollável para nunca cortar conteúdo)
        body_scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent",
            scrollbar_button_color=CORES["border"],
            scrollbar_button_hover_color=CORES["bg_hover"],
        )
        body_scroll.pack(fill="both", expand=True, padx=24, pady=16)
        body = body_scroll

        # Loja
        self._label(body, "LOJA *").pack(anchor="w")
        self.entry_loja = self._entry(body, "Ex: Loja 01, Matriz...")
        self.entry_loja.pack(fill="x", pady=(2, 12))

        # Equipamento
        self._label(body, "EQUIPAMENTO *").pack(anchor="w")
        self.entry_equip = self._entry(body, "Ex: PDV 01, Servidor...")
        self.entry_equip.pack(fill="x", pady=(2, 12))

        # IP / ID AnyDesk
        self._label(body, "IP OU ID ANYDESK *").pack(anchor="w")
        self.entry_ip = self._entry(body, "Ex: 192.168.1.100 ou 123456789")
        self.entry_ip.pack(fill="x", pady=(2, 12))

        # Tipo
        self._label(body, "TIPO *").pack(anchor="w")
        self.combo_tipo = ctk.CTkOptionMenu(
            body, values=TIPOS_MAQUINA,
            fg_color=CORES["bg_input"], button_color=CORES["accent_blue"],
            button_hover_color=CORES["bg_hover"],
            text_color=CORES["text_primary"],
            font=ctk.CTkFont("Consolas", 13), height=40,
        )
        self.combo_tipo.pack(fill="x", pady=(2, 12))

        # Senha individual (deixe em branco para usar a senha padrão)
        self._label(body, "SENHA (deixe em branco para usar a senha padrão)").pack(anchor="w")
        self.entry_senha = ctk.CTkEntry(
            body, placeholder_text="Senha específica desta máquina (opcional)",
            fg_color=CORES["bg_input"], border_color=CORES["border"],
            text_color=CORES["text_primary"], height=40,
            font=ctk.CTkFont("Consolas", 13), show="*",
        )
        self.entry_senha.pack(fill="x", pady=(2, 12))

        # Observações
        self._label(body, "OBSERVAÇÕES").pack(anchor="w")
        self.txt_obs = ctk.CTkTextbox(
            body, height=60, fg_color=CORES["bg_input"],
            border_color=CORES["border"], text_color=CORES["text_primary"],
            font=ctk.CTkFont("Consolas", 12),
        )
        self.txt_obs.pack(fill="x", pady=(2, 16))

        # Rodapé fixo com botões (fora do scroll, sempre visível)
        footer = ctk.CTkFrame(self, fg_color=CORES["bg_card"],
                               corner_radius=0, height=64)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        ctk.CTkButton(
            footer, text="💾  Salvar", height=44,
            fg_color=CORES["accent_blue"], hover_color="#388BFD",
            text_color="white", font=ctk.CTkFont("Consolas", 14, "bold"),
            command=self._salvar,
        ).pack(side="left", expand=True, fill="x", padx=(16, 6), pady=10)
        ctk.CTkButton(
            footer, text="Cancelar", height=44,
            fg_color=CORES["bg_hover"], hover_color=CORES["border"],
            text_color=CORES["text_secondary"],
            font=ctk.CTkFont("Consolas", 14),
            command=self.destroy,
        ).pack(side="left", expand=True, fill="x", padx=(0, 16), pady=10)

    def _carregar_dados(self, maquina_id: int):
        m = db.get_maquina_por_id(maquina_id)
        if m:
            self.entry_loja.insert(0, m["loja"])
            self.entry_equip.insert(0, m["equipamento"])
            self.entry_ip.insert(0, m["ip"])
            self.combo_tipo.set(m["tipo"])
            self.entry_senha.insert(0, m["senha"] or "")
            self.txt_obs.insert("1.0", m["observacoes"] or "")

    def _salvar(self):
        loja  = self.entry_loja.get().strip()
        equip = self.entry_equip.get().strip()
        ip    = self.entry_ip.get().strip()
        tipo  = self.combo_tipo.get()
        senha = self.entry_senha.get().strip()
        obs   = self.txt_obs.get("1.0", "end").strip()

        if not loja or not equip or not ip:
            messagebox.showwarning("Campos obrigatórios",
                                   "Preencha Loja, Equipamento e IP/ID AnyDesk.",
                                   parent=self)
            return

        if self.maquina_id is None:
            db.adicionar_maquina(loja, equip, ip, tipo, obs, senha)
        else:
            db.atualizar_maquina(self.maquina_id, loja, equip, ip, tipo, obs, senha)

        self.resultado = True
        self.destroy()


# ─────────────────────────────────────────────
#  Diálogo de Configurações
# ─────────────────────────────────────────────

class DialogoConfiguracoes(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Configurações")
        self.geometry("480x420")
        self.resizable(False, False)
        self.configure(fg_color=CORES["bg_secondary"])
        self.grab_set()
        self.focus()

        px = parent.winfo_x() + (parent.winfo_width() - 480) // 2
        py = parent.winfo_y() + (parent.winfo_height() - 300) // 2
        self.geometry(f"+{px}+{py}")
        self._build()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color=CORES["bg_card"], corner_radius=0, height=56)
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(header, text="  ⚙️  Configurações",
                     font=ctk.CTkFont("Consolas", 15, "bold"),
                     text_color=CORES["text_primary"]).pack(side="left", padx=20)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=20)

        ctk.CTkLabel(body, text="CAMINHO DO ANYDESK",
                     font=ctk.CTkFont("Consolas", 11),
                     text_color=CORES["text_secondary"]).pack(anchor="w")
        self.entry_path = ctk.CTkEntry(
            body, fg_color=CORES["bg_input"], border_color=CORES["border"],
            text_color=CORES["text_primary"], height=40,
            font=ctk.CTkFont("Consolas", 13),
            placeholder_text="anydesk  ou  C:\\Program Files\\AnyDesk\\AnyDesk.exe",
        )
        self.entry_path.pack(fill="x", pady=(4, 16))
        self.entry_path.insert(0, db.get_config("anydesk_path", "anydesk"))

        ctk.CTkLabel(body, text="TIMEOUT DE PING (segundos)",
                     font=ctk.CTkFont("Consolas", 11),
                     text_color=CORES["text_secondary"]).pack(anchor="w")
        self.entry_ping = ctk.CTkEntry(
            body, fg_color=CORES["bg_input"], border_color=CORES["border"],
            text_color=CORES["text_primary"], height=40,
            font=ctk.CTkFont("Consolas", 13),
        )
        self.entry_ping.pack(fill="x", pady=(4, 12))
        self.entry_ping.insert(0, db.get_config("ping_timeout", "1"))

        # Senha padrão
        ctk.CTkLabel(body, text="SENHA PADRÃO (copiada ao conectar)",
                     font=ctk.CTkFont("Consolas", 11),
                     text_color=CORES["text_secondary"]).pack(anchor="w")
        senha_row = ctk.CTkFrame(body, fg_color="transparent")
        senha_row.pack(fill="x", pady=(4, 20))
        self.entry_senha_padrao = ctk.CTkEntry(
            senha_row, fg_color=CORES["bg_input"], border_color=CORES["border"],
            text_color=CORES["text_primary"], height=40,
            font=ctk.CTkFont("Consolas", 13), show="*",
        )
        self.entry_senha_padrao.pack(side="left", fill="x", expand=True)
        self.entry_senha_padrao.insert(0, db.get_config("senha_padrao", ""))
        # Botão mostrar/ocultar senha
        self._senha_visivel = False
        self.btn_eye = ctk.CTkButton(
            senha_row, text="👁", width=40, height=40,
            fg_color=CORES["bg_hover"], hover_color=CORES["border"],
            text_color=CORES["text_secondary"],
            command=self._toggle_senha,
        )
        self.btn_eye.pack(side="left", padx=(6, 0))

        btn_f = ctk.CTkFrame(body, fg_color="transparent")
        btn_f.pack(fill="x")
        ctk.CTkButton(btn_f, text="Fechar", width=110, height=38,
                      fg_color=CORES["bg_hover"], hover_color=CORES["border"],
                      text_color=CORES["text_secondary"],
                      font=ctk.CTkFont("Consolas", 12),
                      command=self.destroy).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btn_f, text="✅  Salvar", width=120, height=38,
                      fg_color=CORES["accent_green"], hover_color="#2EA043",
                      text_color="white", font=ctk.CTkFont("Consolas", 12, "bold"),
                      command=self._salvar).pack(side="right")

    def _toggle_senha(self):
        self._senha_visivel = not self._senha_visivel
        self.entry_senha_padrao.configure(show="" if self._senha_visivel else "*")
        self.btn_eye.configure(text="🙈" if self._senha_visivel else "👁")

    def _salvar(self):
        db.set_config("anydesk_path", self.entry_path.get().strip() or "anydesk")
        db.set_config("ping_timeout", self.entry_ping.get().strip() or "1")
        db.set_config("senha_padrao", self.entry_senha_padrao.get().strip())
        messagebox.showinfo("Salvo", "Configurações salvas com sucesso!", parent=self)
        self.destroy()


# ─────────────────────────────────────────────
#  Card de Máquina
# ─────────────────────────────────────────────

class CardMaquina(ctk.CTkFrame):
    """Card visual representando uma máquina."""

    def __init__(self, parent, maquina: dict, on_refresh, on_connect, **kwargs):
        super().__init__(parent, fg_color=CORES["bg_card"],
                         corner_radius=8, border_width=1,
                         border_color=CORES["border"], **kwargs)
        self.maquina = maquina
        self.on_refresh = on_refresh
        self.on_connect = on_connect
        self._status = None  # None=não verificado, True=online, False=offline
        self._build()
        self.bind("<Enter>", lambda e: self.configure(border_color=CORES["accent_blue"]))
        self.bind("<Leave>", lambda e: self.configure(border_color=CORES["border"]))

    def _build(self):
        m = self.maquina
        tipo_cor = TIPO_CORES.get(m["tipo"], CORES["text_muted"])

        # ── Linha superior: status + nome + badge tipo ──
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(10, 4))

        # Indicador de status (LED)
        self.lbl_status = ctk.CTkLabel(top, text="●", width=18,
                                        font=ctk.CTkFont("Consolas", 16),
                                        text_color=CORES["text_muted"])
        self.lbl_status.pack(side="left")

        # Nome do equipamento
        ctk.CTkLabel(top, text=m["equipamento"],
                     font=ctk.CTkFont("Consolas", 14, "bold"),
                     text_color=CORES["text_primary"]).pack(side="left", padx=(6, 8))

        # Badge tipo — usa cor sólida escura compatível com customtkinter
        ctk.CTkLabel(top, text=f" {m['tipo']} ",
                     font=ctk.CTkFont("Consolas", 10),
                     text_color=tipo_cor,
                     fg_color=CORES["bg_hover"],
                     corner_radius=4).pack(side="left")

        # Estrela favorito
        star = "★" if m["favorito"] else "☆"
        self.btn_fav = ctk.CTkButton(
            top, text=star, width=28, height=28, corner_radius=6,
            fg_color="transparent", hover_color=CORES["bg_hover"],
            text_color=CORES["star"] if m["favorito"] else CORES["text_muted"],
            font=ctk.CTkFont("Consolas", 16),
            command=self._toggle_fav,
        )
        self.btn_fav.pack(side="right")

        # ── Linha do IP ──
        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.pack(fill="x", padx=12, pady=2)
        ctk.CTkLabel(mid, text="🔗", font=ctk.CTkFont("Consolas", 11)).pack(side="left")
        ctk.CTkLabel(mid, text=f" {m['ip']}",
                     font=ctk.CTkFont("Consolas", 12),
                     text_color=CORES["accent_blue"]).pack(side="left")

        # Observações
        if m.get("observacoes"):
            ctk.CTkLabel(self, text=m["observacoes"],
                         font=ctk.CTkFont("Consolas", 11),
                         text_color=CORES["text_muted"],
                         wraplength=320, justify="left",
                         ).pack(anchor="w", padx=14, pady=(0, 4))

        # ── Botões de ação ──
        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.pack(fill="x", padx=12, pady=(4, 10))

        ctk.CTkButton(
            btns, text="⚡  Conectar", height=34, width=120,
            fg_color=CORES["accent_blue"], hover_color="#388BFD",
            font=ctk.CTkFont("Consolas", 12, "bold"), text_color="white",
            command=self._conectar,
        ).pack(side="left")

        ctk.CTkButton(
            btns, text="📶 Ping", height=34, width=80,
            fg_color=CORES["bg_hover"], hover_color=CORES["border"],
            font=ctk.CTkFont("Consolas", 12), text_color=CORES["text_secondary"],
            command=self._fazer_ping,
        ).pack(side="left", padx=(6, 0))

        ctk.CTkButton(
            btns, text="✏️", height=34, width=40,
            fg_color=CORES["bg_hover"], hover_color=CORES["border"],
            font=ctk.CTkFont("Consolas", 12), text_color=CORES["text_secondary"],
            command=self._editar,
        ).pack(side="left", padx=(6, 0))

        ctk.CTkButton(
            btns, text="🗑️", height=34, width=40,
            fg_color=CORES["bg_hover"], hover_color=CORES["accent_red"],
            font=ctk.CTkFont("Consolas", 12), text_color=CORES["text_secondary"],
            command=self._deletar,
        ).pack(side="left", padx=(6, 0))

    def _conectar(self):
        path = db.get_config("anydesk_path", "anydesk")
        senha = self.maquina.get("senha", "") or ""
        self.on_connect(self.maquina["ip"], path, self.maquina["id"], senha)
        # Toast visual de confirmação
        self._mostrar_toast()

    def _mostrar_toast(self):
        """Mostra indicador visual de que a senha foi copiada."""
        win = self.winfo_toplevel()
        toast = ctk.CTkLabel(
            win, text="🔑 Senha copiada para o clipboard!",
            fg_color=CORES["accent_green"], text_color="white",
            font=ctk.CTkFont("Consolas", 12, "bold"),
            corner_radius=8, padx=16, pady=8,
        )
        toast.place(relx=0.5, rely=0.95, anchor="s")
        win.after(2500, toast.destroy)

    def _fazer_ping(self):
        self.lbl_status.configure(text_color=CORES["warning"])
        def _run():
            status = ping_ip(self.maquina["ip"],
                             int(db.get_config("ping_timeout", "1")))
            if status is None:
                cor = CORES["warning"]
            elif status:
                cor = CORES["online"]
            else:
                cor = CORES["offline"]
            self.lbl_status.configure(text_color=cor)
        threading.Thread(target=_run, daemon=True).start()

    def _toggle_fav(self):
        db.toggle_favorito(self.maquina["id"])
        self.on_refresh()

    def _editar(self):
        dlg = DialogoMaquina(self.winfo_toplevel(), self.maquina["id"])
        self.winfo_toplevel().wait_window(dlg)
        if dlg.resultado:
            self.on_refresh()

    def _deletar(self):
        if messagebox.askyesno(
                "Confirmar exclusão",
                f"Excluir '{self.maquina['equipamento']}' da {self.maquina['loja']}?",
                parent=self.winfo_toplevel()):
            db.deletar_maquina(self.maquina["id"])
            self.on_refresh()


# ─────────────────────────────────────────────
#  Painel de Conteúdo (área principal scrollável)
# ─────────────────────────────────────────────

class PainelMaquinas(ctk.CTkScrollableFrame):
    """Painel scrollável que exibe os cards agrupados por loja."""

    def __init__(self, parent, on_connect, **kwargs):
        super().__init__(parent, fg_color=CORES["bg_primary"],
                         scrollbar_button_color=CORES["border"],
                         scrollbar_button_hover_color=CORES["bg_hover"],
                         **kwargs)
        self.on_connect = on_connect
        self._maquinas: List[dict] = []

    def render(self, maquinas: List):
        """Renderiza os cards na tela, agrupados por loja."""
        # Limpar widgets anteriores
        for w in self.winfo_children():
            w.destroy()

        if not maquinas:
            ctk.CTkLabel(self, text="Nenhuma máquina encontrada",
                         font=ctk.CTkFont("Consolas", 14),
                         text_color=CORES["text_muted"]).pack(pady=60)
            return

        # Agrupar por loja
        grupos: Dict[str, list] = {}
        for m in maquinas:
            loja = m["loja"]
            grupos.setdefault(loja, []).append(dict(m))

        for loja, lista in sorted(grupos.items()):
            self._render_grupo(loja, lista)

    def _render_grupo(self, loja: str, maquinas: list):
        """Renderiza o cabeçalho do grupo e os cards de uma loja."""
        # Header da loja
        header = ctk.CTkFrame(self, fg_color=CORES["bg_secondary"],
                               corner_radius=8, height=44)
        header.pack(fill="x", padx=4, pady=(12, 4))
        header.pack_propagate(False)

        # Botão "Conectar todos"
        btn_todos = ctk.CTkButton(
            header,
            text="⚡ Todos",
            width=90, height=30,
            fg_color=CORES["accent_purple"],
            hover_color="#7C3AED",
            font=ctk.CTkFont("Consolas", 11, "bold"),
            text_color="white",
            command=lambda lst=maquinas: self._conectar_todos(lst),
        )
        btn_todos.pack(side="right", padx=10, pady=6)

        ctk.CTkLabel(header,
                     text=f"  🏪  {loja}  ({len(maquinas)} máquinas)",
                     font=ctk.CTkFont("Consolas", 13, "bold"),
                     text_color=CORES["text_primary"]).pack(side="left", padx=10, pady=10)

        # Grid de cards (2 por linha)
        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="x", padx=4, pady=(0, 4))
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        for i, m in enumerate(maquinas):
            row, col = divmod(i, 2)
            card = CardMaquina(grid, m,
                               on_refresh=lambda: self.winfo_toplevel().refresh(),
                               on_connect=self.on_connect)
            card.grid(row=row, column=col, padx=4, pady=4, sticky="nsew")

    def _conectar_todos(self, maquinas: list):
        path = db.get_config("anydesk_path", "anydesk")
        loja = maquinas[0]["loja"] if maquinas else "?"
        if messagebox.askyesno(
                "Conectar todos",
                f"Abrir conexão AnyDesk para todas as {len(maquinas)} máquinas da {loja}?",
                parent=self.winfo_toplevel()):
            for m in maquinas:
                conectar_anydesk(m["ip"], path, m["id"], m.get("senha", "") or "")


# ─────────────────────────────────────────────
#  Janela Principal
# ─────────────────────────────────────────────

class AnyDeskManagerApp(ctk.CTk):
    """Janela principal do AnyDesk Manager Pro."""

    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("AnyDesk Manager Pro")
        self.geometry("1280x780")
        self.minsize(960, 620)
        self.configure(fg_color=CORES["bg_primary"])
        self.after(0, lambda: self.state("zoomed"))  # maximiza ao iniciar

        # Ícone (se existir)
        try:
            self.iconbitmap("icon.ico")
        except Exception:
            pass

        self._aba_ativa = "todas"
        self._termo_busca = ""
        self._build_ui()
        self.refresh()

        # Status bar update
        self._atualizar_stats()

    # ── Layout principal ──────────────────────

    def _build_ui(self):
        # ── Sidebar ──
        self.sidebar = ctk.CTkFrame(self, width=220, fg_color=CORES["bg_secondary"],
                                     corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self._build_sidebar()

        # ── Área principal ──
        main = ctk.CTkFrame(self, fg_color=CORES["bg_primary"], corner_radius=0)
        main.pack(side="left", fill="both", expand=True)

        # Topbar
        self._build_topbar(main)

        # Painel de máquinas
        self.painel = PainelMaquinas(main, on_connect=conectar_anydesk)
        self.painel.pack(fill="both", expand=True, padx=8, pady=(4, 8))

        # Status bar
        self.statusbar = ctk.CTkFrame(self, fg_color=CORES["bg_secondary"],
                                       corner_radius=0, height=26)
        self.statusbar.pack(side="bottom", fill="x")
        self.statusbar.pack_propagate(False)
        self.lbl_status = ctk.CTkLabel(
            self.statusbar, text="",
            font=ctk.CTkFont("Consolas", 10),
            text_color=CORES["text_muted"],
        )
        self.lbl_status.pack(side="left", padx=12)

    def _build_sidebar(self):
        # Logo
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color=CORES["bg_card"],
                                   corner_radius=0, height=70)
        logo_frame.pack(fill="x")
        logo_frame.pack_propagate(False)
        ctk.CTkLabel(logo_frame, text="⚡ AnyDesk",
                     font=ctk.CTkFont("Consolas", 17, "bold"),
                     text_color=CORES["accent_blue"]).pack(pady=8)
        ctk.CTkLabel(logo_frame, text="Manager Pro",
                     font=ctk.CTkFont("Consolas", 10),
                     text_color=CORES["text_muted"]).pack()

        ctk.CTkFrame(self.sidebar, fg_color=CORES["border"], height=1).pack(fill="x", pady=8)

        # Menu de navegação
        nav_items = [
            ("todas",      "🖥️  Todas as Máquinas"),
            ("favoritos",  "⭐  Favoritos"),
            ("historico",  "📋  Histórico"),
        ]
        self.nav_buttons: Dict[str, ctk.CTkButton] = {}
        for aba, label in nav_items:
            btn = ctk.CTkButton(
                self.sidebar, text=label, height=42, anchor="w",
                font=ctk.CTkFont("Consolas", 13),
                fg_color=CORES["accent_blue"] if aba == self._aba_ativa else "transparent",
                hover_color=CORES["bg_hover"],
                text_color=CORES["text_primary"],
                corner_radius=6,
                command=lambda a=aba: self._mudar_aba(a),
            )
            btn.pack(fill="x", padx=8, pady=2)
            self.nav_buttons[aba] = btn

        ctk.CTkFrame(self.sidebar, fg_color=CORES["border"], height=1).pack(fill="x", pady=8)

        # Stats
        self.frame_stats = ctk.CTkFrame(self.sidebar, fg_color=CORES["bg_card"],
                                         corner_radius=8)
        self.frame_stats.pack(fill="x", padx=8, pady=4)
        ctk.CTkLabel(self.frame_stats, text="ESTATÍSTICAS",
                     font=ctk.CTkFont("Consolas", 10),
                     text_color=CORES["text_muted"]).pack(anchor="w", padx=10, pady=(8, 2))
        self.lbl_stats = ctk.CTkLabel(
            self.frame_stats, text="",
            font=ctk.CTkFont("Consolas", 11),
            text_color=CORES["text_secondary"],
            justify="left",
        )
        self.lbl_stats.pack(anchor="w", padx=10, pady=(0, 8))

        # Espaço flexível
        ctk.CTkFrame(self.sidebar, fg_color="transparent").pack(fill="both", expand=True)

        ctk.CTkFrame(self.sidebar, fg_color=CORES["border"], height=1).pack(fill="x")

        # Botão configurações
        ctk.CTkButton(
            self.sidebar, text="⚙️  Configurações", height=40, anchor="w",
            font=ctk.CTkFont("Consolas", 12),
            fg_color="transparent", hover_color=CORES["bg_hover"],
            text_color=CORES["text_secondary"],
            command=self._abrir_config,
        ).pack(fill="x", padx=8, pady=4)

    def _build_topbar(self, parent):
        bar = ctk.CTkFrame(parent, fg_color=CORES["bg_secondary"],
                            corner_radius=0, height=60)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        # Busca
        search_frame = ctk.CTkFrame(bar, fg_color=CORES["bg_input"],
                                     corner_radius=8, border_width=1,
                                     border_color=CORES["border"])
        search_frame.pack(side="left", padx=16, pady=10, fill="y")

        ctk.CTkLabel(search_frame, text="🔍",
                     font=ctk.CTkFont("Consolas", 14)).pack(side="left", padx=(10, 4))
        self.entry_busca = ctk.CTkEntry(
            search_frame, width=280, border_width=0,
            fg_color="transparent", text_color=CORES["text_primary"],
            placeholder_text="Buscar por loja, equipamento, IP...",
            font=ctk.CTkFont("Consolas", 13),
        )
        self.entry_busca.pack(side="left", fill="y", padx=(0, 10))
        self.entry_busca.bind("<KeyRelease>", self._on_busca)

        # Botões
        ctk.CTkButton(
            bar, text="➕  Nova Máquina", height=40, width=150,
            fg_color=CORES["accent_green"], hover_color="#2EA043",
            font=ctk.CTkFont("Consolas", 13, "bold"), text_color="white",
            command=self._nova_maquina,
        ).pack(side="right", padx=(8, 16), pady=10)

        ctk.CTkButton(
            bar, text="🔄 Atualizar", height=40, width=120,
            fg_color=CORES["bg_hover"], hover_color=CORES["border"],
            font=ctk.CTkFont("Consolas", 12), text_color=CORES["text_secondary"],
            command=self.refresh,
        ).pack(side="right", pady=10)

        ctk.CTkButton(
            bar, text="📶 Ping Geral", height=40, width=120,
            fg_color=CORES["bg_hover"], hover_color=CORES["border"],
            font=ctk.CTkFont("Consolas", 12), text_color=CORES["text_secondary"],
            command=self._ping_geral,
        ).pack(side="right", padx=(0, 6), pady=10)

    # ── Lógica de navegação e dados ──────────

    def _mudar_aba(self, aba: str):
        self._aba_ativa = aba
        for key, btn in self.nav_buttons.items():
            btn.configure(fg_color=CORES["accent_blue"] if key == aba else "transparent")
        self.refresh()

    def _on_busca(self, event=None):
        self._termo_busca = self.entry_busca.get().strip()
        self.refresh()

    def refresh(self):
        """Recarrega os dados do banco e re-renderiza."""
        termo = self._termo_busca

        if self._aba_ativa == "favoritos":
            if termo:
                maquinas = [m for m in db.buscar_maquinas(termo) if m["favorito"]]
            else:
                maquinas = db.listar_favoritos()
            self.painel.render(maquinas)

        elif self._aba_ativa == "historico":
            self._render_historico()

        else:  # "todas"
            if termo:
                maquinas = db.buscar_maquinas(termo)
            else:
                maquinas = db.listar_todas()
            self.painel.render(maquinas)

        self._atualizar_stats()

    def _render_historico(self):
        """Exibe o histórico de conexões no painel."""
        for w in self.painel.winfo_children():
            w.destroy()

        historico = db.listar_historico(30)
        if not historico:
            ctk.CTkLabel(self.painel, text="Nenhuma conexão registrada ainda.",
                         font=ctk.CTkFont("Consolas", 14),
                         text_color=CORES["text_muted"]).pack(pady=60)
            return

        ctk.CTkLabel(self.painel, text="Últimas conexões",
                     font=ctk.CTkFont("Consolas", 15, "bold"),
                     text_color=CORES["text_primary"]).pack(anchor="w", padx=8, pady=(10, 6))

        for h in historico:
            row = ctk.CTkFrame(self.painel, fg_color=CORES["bg_card"],
                                corner_radius=8, height=44)
            row.pack(fill="x", padx=4, pady=2)
            row.pack_propagate(False)

            ctk.CTkLabel(row, text=h["conectado_em"],
                         font=ctk.CTkFont("Consolas", 11),
                         text_color=CORES["text_muted"], width=160).pack(side="left", padx=12)
            ctk.CTkLabel(row, text=h["loja"],
                         font=ctk.CTkFont("Consolas", 12, "bold"),
                         text_color=CORES["accent_blue"], width=120).pack(side="left")
            ctk.CTkLabel(row, text=h["equipamento"],
                         font=ctk.CTkFont("Consolas", 12),
                         text_color=CORES["text_primary"]).pack(side="left", padx=8)
            ctk.CTkLabel(row, text=h["ip"],
                         font=ctk.CTkFont("Consolas", 11),
                         text_color=CORES["text_secondary"]).pack(side="left", padx=8)

    def _atualizar_stats(self):
        stats = db.get_estatisticas()
        texto = (
            f"  Máquinas:  {stats['total']}\n"
            f"  Favoritos: {stats['favoritos']}\n"
            f"  Lojas:     {stats['lojas']}\n"
            f"  Tipos:     {stats['tipos']}"
        )
        self.lbl_stats.configure(text=texto)
        self.lbl_status.configure(
            text=f"  {stats['total']} máquinas  |  {stats['lojas']} lojas  |  {stats['favoritos']} favoritos"
        )

    def _nova_maquina(self):
        dlg = DialogoMaquina(self)
        self.wait_window(dlg)
        if dlg.resultado:
            self.refresh()

    def _abrir_config(self):
        DialogoConfiguracoes(self)

    def _ping_geral(self):
        """Faz ping em todas as máquinas visíveis em background."""
        maquinas = db.listar_todas()
        self.lbl_status.configure(text=f"  Verificando {len(maquinas)} máquinas via ping...")

        def _run():
            online = 0
            for m in maquinas:
                r = ping_ip(m["ip"])
                if r:
                    online += 1
            msg = f"  Ping concluído: {online}/{len(maquinas)} online"
            self.lbl_status.configure(text=msg)

        threading.Thread(target=_run, daemon=True).start()
