"""
database.py - Módulo de gerenciamento do banco de dados SQLite
AnyDesk Manager Pro - Sistema de Gerenciamento de Conexões Remotas
"""

import sqlite3
import os
from typing import List, Optional, Tuple, Dict


# Caminho do banco de dados
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "anydesk_manager.db")


def get_connection() -> sqlite3.Connection:
    """Retorna uma conexão com o banco de dados SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Permite acesso por nome de coluna
    return conn


def initialize_database():
    """Inicializa o banco de dados e cria as tabelas necessárias."""
    conn = get_connection()
    cursor = conn.cursor()

    # Tabela principal de máquinas
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS maquinas (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            loja        TEXT    NOT NULL,
            equipamento TEXT    NOT NULL,
            ip          TEXT    NOT NULL,
            tipo        TEXT    NOT NULL DEFAULT 'PDV',
            observacoes TEXT    DEFAULT '',
            favorito    INTEGER NOT NULL DEFAULT 0,
            senha       TEXT    DEFAULT '',
            criado_em   TEXT    DEFAULT (datetime('now', 'localtime')),
            atualizado_em TEXT  DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # Tabela de histórico de conexões
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS historico_conexoes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            maquina_id  INTEGER NOT NULL,
            conectado_em TEXT   DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (maquina_id) REFERENCES maquinas(id) ON DELETE CASCADE
        )
    """)

    # Tabela de configurações do sistema
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS configuracoes (
            chave   TEXT PRIMARY KEY,
            valor   TEXT
        )
    """)

    # Inserir configurações padrão
    cursor.execute("""
        INSERT OR IGNORE INTO configuracoes (chave, valor) VALUES
            ('anydesk_path', 'anydesk'),
            ('ping_timeout', '1'),
            ('tema', 'dark'),
            ('versao', '1.0.0'),
            ('senha_padrao', 'Max@2025')
    """)

    # Migração: adicionar coluna 'senha' se não existir (compatibilidade com DB antigo)
    try:
        cursor.execute("ALTER TABLE maquinas ADD COLUMN senha TEXT DEFAULT ''")
    except sqlite3.OperationalError:
        pass  # Coluna já existe

    # Inserir dados de exemplo se tabela estiver vazia
    cursor.execute("SELECT COUNT(*) FROM maquinas")
    count = cursor.fetchone()[0]
    if count == 0:
        _inserir_dados_exemplo(cursor)

    conn.commit()
    conn.close()


def _inserir_dados_exemplo(cursor):
    """Insere dados de exemplo para demonstração."""
    exemplos = [
        ("Loja 01", "PDV 01", "192.168.1.101", "PDV", "Caixa principal", 1),
        ("Loja 01", "PDV 02", "192.168.1.102", "PDV", "Caixa secundária", 0),
        ("Loja 01", "Servidor", "192.168.1.100", "Servidor", "Servidor principal da loja 01", 1),
        ("Loja 02", "PDV 01", "192.168.2.101", "PDV", "", 0),
        ("Loja 02", "Retaguarda", "192.168.2.110", "Retaguarda", "Retaguarda administrativa", 0),
        ("Loja 03", "PDV 01", "192.168.3.101", "PDV", "ID AnyDesk: 123456789", 0),
        ("Loja 03", "PDV 02", "192.168.3.102", "PDV", "", 0),
        ("Matriz",  "Servidor DC", "10.0.0.1",  "Servidor", "Servidor de domínio", 1),
        ("Matriz",  "Firewall",    "10.0.0.254", "Infraestrutura", "Firewall principal", 0),
    ]
    cursor.executemany("""
        INSERT INTO maquinas (loja, equipamento, ip, tipo, observacoes, favorito)
        VALUES (?, ?, ?, ?, ?, ?)
    """, exemplos)


# ─────────────────────────────────────────────
#  CRUD de Máquinas
# ─────────────────────────────────────────────

def adicionar_maquina(loja: str, equipamento: str, ip: str,
                       tipo: str, observacoes: str = "", senha: str = "") -> int:
    """Adiciona uma nova máquina ao banco. Retorna o ID inserido."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO maquinas (loja, equipamento, ip, tipo, observacoes, senha)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (loja.strip(), equipamento.strip(), ip.strip(), tipo, observacoes.strip(), senha.strip()))
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id


def atualizar_maquina(id: int, loja: str, equipamento: str, ip: str,
                       tipo: str, observacoes: str = "", senha: str = ""):
    """Atualiza os dados de uma máquina existente."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE maquinas
        SET loja=?, equipamento=?, ip=?, tipo=?, observacoes=?, senha=?,
            atualizado_em=datetime('now','localtime')
        WHERE id=?
    """, (loja.strip(), equipamento.strip(), ip.strip(), tipo, observacoes.strip(), senha.strip(), id))
    conn.commit()
    conn.close()


def deletar_maquina(id: int):
    """Remove uma máquina e seu histórico."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM maquinas WHERE id=?", (id,))
    conn.commit()
    conn.close()


def toggle_favorito(id: int):
    """Alterna o status de favorito de uma máquina."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE maquinas SET favorito = CASE WHEN favorito=1 THEN 0 ELSE 1 END
        WHERE id=?
    """, (id,))
    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
#  Consultas
# ─────────────────────────────────────────────

def listar_todas() -> List[sqlite3.Row]:
    """Retorna todas as máquinas ordenadas por loja e equipamento."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM maquinas
        ORDER BY loja COLLATE NOCASE, equipamento COLLATE NOCASE
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def listar_favoritos() -> List[sqlite3.Row]:
    """Retorna apenas as máquinas marcadas como favoritas."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM maquinas WHERE favorito=1
        ORDER BY loja COLLATE NOCASE, equipamento COLLATE NOCASE
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def buscar_maquinas(termo: str) -> List[sqlite3.Row]:
    """Busca máquinas pelo termo em loja, equipamento, IP ou tipo."""
    conn = get_connection()
    cursor = conn.cursor()
    like = f"%{termo}%"
    cursor.execute("""
        SELECT * FROM maquinas
        WHERE loja LIKE ? OR equipamento LIKE ? OR ip LIKE ? OR tipo LIKE ?
        ORDER BY loja COLLATE NOCASE, equipamento COLLATE NOCASE
    """, (like, like, like, like))
    rows = cursor.fetchall()
    conn.close()
    return rows


def listar_por_loja(loja: str) -> List[sqlite3.Row]:
    """Retorna todas as máquinas de uma loja específica."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM maquinas WHERE loja=?
        ORDER BY equipamento COLLATE NOCASE
    """, (loja,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_lojas() -> List[str]:
    """Retorna lista de lojas distintas."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT loja FROM maquinas ORDER BY loja COLLATE NOCASE")
    lojas = [row[0] for row in cursor.fetchall()]
    conn.close()
    return lojas


def get_maquina_por_id(id: int) -> Optional[sqlite3.Row]:
    """Retorna os dados de uma máquina pelo ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM maquinas WHERE id=?", (id,))
    row = cursor.fetchone()
    conn.close()
    return row


def get_estatisticas() -> Dict:
    """Retorna estatísticas gerais do sistema."""
    conn = get_connection()
    cursor = conn.cursor()
    stats = {}
    cursor.execute("SELECT COUNT(*) FROM maquinas")
    stats['total'] = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM maquinas WHERE favorito=1")
    stats['favoritos'] = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(DISTINCT loja) FROM maquinas")
    stats['lojas'] = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(DISTINCT tipo) FROM maquinas")
    stats['tipos'] = cursor.fetchone()[0]
    conn.close()
    return stats


# ─────────────────────────────────────────────
#  Histórico
# ─────────────────────────────────────────────

def registrar_conexao(maquina_id: int):
    """Registra uma conexão no histórico."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO historico_conexoes (maquina_id) VALUES (?)", (maquina_id,))
    conn.commit()
    conn.close()


def listar_historico(limite: int = 20) -> List[sqlite3.Row]:
    """Retorna o histórico recente de conexões."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT h.conectado_em, m.loja, m.equipamento, m.ip, m.tipo
        FROM historico_conexoes h
        JOIN maquinas m ON m.id = h.maquina_id
        ORDER BY h.conectado_em DESC
        LIMIT ?
    """, (limite,))
    rows = cursor.fetchall()
    conn.close()
    return rows


# ─────────────────────────────────────────────
#  Configurações
# ─────────────────────────────────────────────

def get_config(chave: str, padrao: str = "") -> str:
    """Retorna o valor de uma configuração."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT valor FROM configuracoes WHERE chave=?", (chave,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else padrao


def set_config(chave: str, valor: str):
    """Define o valor de uma configuração."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO configuracoes (chave, valor) VALUES (?,?)",
        (chave, valor)
    )
    conn.commit()
    conn.close()
