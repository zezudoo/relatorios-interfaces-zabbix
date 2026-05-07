# Relatórios de Interfaces Zabbix

[English version](README.en.md)

Scripts em Python para consultar a API do Zabbix e gerar relatórios CSV sobre switches e interfaces de rede.

## Scripts

- `listar_portas_ativas.py`: lista interfaces ativas do grupo configurado.
- `contar_portas_fisicas.py`: conta portas físicas por host, filtrando interfaces virtuais.

## Recursos

- Autenticação por token via variável de ambiente.
- Grupo de hosts configurável.
- Saída em CSV com data e hora da coleta.
- Suporte a ambientes com certificado interno usando `ZABBIX_VERIFY_SSL=false`.

## Requisitos

- Python 3.10 ou superior.
- Acesso à API JSON-RPC do Zabbix.
- Token de API com permissão de leitura para hosts, grupos e itens.

## Instalação

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configuração

Defina as variáveis de ambiente:

```powershell
$env:ZABBIX_URL = "https://zabbix.exemplo.local/zabbix/api_jsonrpc.php"
$env:ZABBIX_API_TOKEN = "seu_token"
$env:ZABBIX_GROUP_NAME = "Switches"
$env:ZABBIX_VERIFY_SSL = "true"
```

Não publique tokens reais no GitHub.

## Uso

Para listar portas ativas:

```powershell
python listar_portas_ativas.py
```

Para contar portas físicas:

```powershell
python contar_portas_fisicas.py
```

Os arquivos CSV gerados são ignorados pelo Git.
