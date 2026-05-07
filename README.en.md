# Zabbix Interface Reports

[Versão em português](README.md)

Python scripts that query the Zabbix API and generate CSV reports for switches and network interfaces.

## Scripts

- `listar_portas_ativas.py`: lists active interfaces from the configured host group.
- `contar_portas_fisicas.py`: counts physical ports per host while filtering virtual interfaces.

## Features

- API token authentication through environment variables.
- Configurable host group.
- Timestamped CSV output.
- Support for internal certificates with `ZABBIX_VERIFY_SSL=false`.

## Requirements

- Python 3.10 or later.
- Access to the Zabbix JSON-RPC API.
- API token with read access to hosts, host groups, and items.

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configuration

Set the environment variables:

```powershell
$env:ZABBIX_URL = "https://zabbix.example.local/zabbix/api_jsonrpc.php"
$env:ZABBIX_API_TOKEN = "your_token"
$env:ZABBIX_GROUP_NAME = "Switches"
$env:ZABBIX_VERIFY_SSL = "true"
```

Do not publish real tokens on GitHub.

## Usage

List active ports:

```powershell
python listar_portas_ativas.py
```

Count physical ports:

```powershell
python contar_portas_fisicas.py
```

Generated CSV files are ignored by Git.
