# AnyDesk Manager Pro

Sistema profissional de gerenciamento e conexão remota via AnyDesk.

## Requisitos

- Python 3.8+
- customtkinter

## Instalação

```bash
pip install customtkinter
```

## Execução

```bash
python main.py
```

## Estrutura do Projeto

```
anydesk_manager/
├── main.py          # Ponto de entrada
├── database.py      # Módulo de banco de dados (SQLite)
├── interface.py     # Interface gráfica (customtkinter)
├── requirements.txt # Dependências
└── README.md        # Este arquivo
```

## Funcionalidades

- ✅ Cadastro de máquinas (PDV, Servidor, Retaguarda, etc.)
- ✅ Listagem agrupada por loja com cards modernos
- ✅ Conexão direta via AnyDesk com 1 clique
- ✅ Busca em tempo real
- ✅ Sistema de favoritos com acesso rápido
- ✅ Ping para verificar status online/offline
- ✅ "Conectar todos" por loja
- ✅ Histórico de conexões
- ✅ Banco SQLite local
- ✅ Tema escuro moderno

## Configuração do AnyDesk

Acesse ⚙️ Configurações e defina o caminho correto:
- **Windows**: `C:\Program Files\AnyDesk\AnyDesk.exe`  
- **Linux/Mac**: `anydesk` (se estiver no PATH)
