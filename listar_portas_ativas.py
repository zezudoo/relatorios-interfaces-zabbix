import csv
import os
from datetime import datetime
from typing import Any

import requests
import urllib3


def env_bool(name: str, default: bool = True) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "sim", "on"}


ZABBIX_URL = os.getenv("ZABBIX_URL", "http://zabbix.example.local/zabbix/api_jsonrpc.php")
ZABBIX_API_TOKEN = os.getenv("ZABBIX_API_TOKEN")
GROUP_NAME = os.getenv("ZABBIX_GROUP_NAME", "Switches")
VERIFY_SSL = env_bool("ZABBIX_VERIFY_SSL", True)
REQUEST_TIMEOUT = int(os.getenv("ZABBIX_TIMEOUT", "30"))

IGNORED_INTERFACE_KEYWORDS = (
    "vlan",
    "loopback",
    "management",
    "virtual",
)

if not VERIFY_SSL:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def validate_config() -> None:
    if not ZABBIX_API_TOKEN:
        raise SystemExit(
            "Defina a variavel de ambiente ZABBIX_API_TOKEN antes de executar."
        )


def zabbix_api(method: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    validate_config()
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params,
        "auth": ZABBIX_API_TOKEN,
        "id": 1,
    }
    headers = {"Content-Type": "application/json-rpc"}

    try:
        response = requests.post(
            ZABBIX_URL,
            json=payload,
            headers=headers,
            timeout=REQUEST_TIMEOUT,
            verify=VERIFY_SSL,
        )
        response.raise_for_status()
        response_json = response.json()
    except requests.RequestException as exc:
        raise SystemExit(f"Erro HTTP ao chamar a API do Zabbix: {exc}") from exc
    except ValueError as exc:
        raise SystemExit("A API do Zabbix retornou uma resposta que nao e JSON.") from exc

    if "error" in response_json:
        raise SystemExit(f"Erro na chamada da API: {response_json['error']}")

    return response_json.get("result", [])


def get_group_id() -> str:
    result = zabbix_api("hostgroup.get", {"filter": {"name": [GROUP_NAME]}})
    if not result:
        raise SystemExit(f"Grupo '{GROUP_NAME}' nao encontrado no Zabbix.")
    return str(result[0]["groupid"])


def get_hosts(group_id: str) -> list[dict[str, Any]]:
    return zabbix_api(
        "host.get",
        {
            "output": ["hostid", "name"],
            "groupids": group_id,
        },
    )


def get_interfaces(host_id: str) -> list[dict[str, Any]]:
    return zabbix_api(
        "item.get",
        {
            "output": ["itemid", "name", "lastvalue"],
            "hostids": host_id,
            "search": {"key_": "ifOperStatus"},
            "filter": {"status": 0},
        },
    )


def is_relevant_interface(name: str) -> bool:
    normalized_name = name.lower()
    return not any(keyword in normalized_name for keyword in IGNORED_INTERFACE_KEYWORDS)


def interface_status(last_value: str) -> str:
    if last_value == "1":
        return "UP"
    if last_value == "2":
        return "DOWN"
    return "UNKNOWN"


def main() -> None:
    print("Iniciando consulta de portas ativas no Zabbix...")

    group_id = get_group_id()
    hosts = get_hosts(group_id)

    print(f"{len(hosts)} hosts encontrados no grupo '{GROUP_NAME}'.")

    results: list[dict[str, str]] = []

    for host in hosts:
        interfaces = get_interfaces(str(host["hostid"]))
        print(f"{len(interfaces)} interfaces encontradas no host '{host['name']}'.")

        for interface in interfaces:
            name = str(interface.get("name", ""))
            status = interface_status(str(interface.get("lastvalue", "")))

            if status == "UP" and is_relevant_interface(name):
                results.append(
                    {
                        "Host": str(host["name"]),
                        "Interface": name,
                        "Status": status,
                        "Last_UP_Registered": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    }
                )

    filename = f"portas_ativas_{datetime.now().strftime('%Y-%m-%d_%H-%M')}.csv"

    if not results:
        print("Nenhuma porta ativa encontrada.")
        return

    with open(filename, mode="w", newline="", encoding="utf-8") as csvfile:
        fieldnames = ["Host", "Interface", "Status", "Last_UP_Registered"]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"Arquivo '{filename}' gerado com sucesso.")


if __name__ == "__main__":
    main()
