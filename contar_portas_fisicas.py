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

VIRTUAL_INTERFACE_KEYWORDS = (
    "vlan",
    "loopback",
    "mgmt",
    "management",
    "null",
    "virtual",
    "port-channel",
    "portchannel",
    "po",
    "tunnel",
    "container",
    "stack",
    "bond",
    "bridge",
    "nve",
    "vxlan",
    "lag",
    "bridge-aggregation",
    "trunk",
    "docker",
)

PHYSICAL_INTERFACE_PREFIXES = (
    "interface ",
    "port ",
    "ethernet ",
    "gigabitethernet",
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
            "output": ["itemid", "name"],
            "hostids": host_id,
            "search": {"key_": "ifOperStatus"},
        },
    )


def is_physical_interface(name: str) -> bool:
    if not name or not name.strip():
        return False

    normalized_name = name.lower().strip()

    if any(keyword in normalized_name for keyword in VIRTUAL_INTERFACE_KEYWORDS):
        return False

    if normalized_name.startswith(PHYSICAL_INTERFACE_PREFIXES):
        return True

    return "operational status" in normalized_name


def main() -> None:
    print("Iniciando contagem de portas fisicas no Zabbix...")

    group_id = get_group_id()
    hosts = get_hosts(group_id)
    collected_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    csv_filename = f"total_portas_fisicas_{datetime.now().strftime('%Y-%m-%d_%H-%M')}.csv"
    results: list[dict[str, str | int]] = []

    for host in hosts:
        interfaces = get_interfaces(str(host["hostid"]))
        total_physical_ports = sum(
            1 for interface in interfaces if is_physical_interface(str(interface.get("name", "")))
        )

        results.append(
            {
                "Host": str(host["name"]),
                "Total_Portas_Fisicas": total_physical_ports,
                "Data_Coleta": collected_at,
            }
        )

        print(f"{host['name']}: {total_physical_ports} portas fisicas identificadas")

    with open(csv_filename, mode="w", newline="", encoding="utf-8") as csvfile:
        fieldnames = ["Host", "Total_Portas_Fisicas", "Data_Coleta"]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"Arquivo '{csv_filename}' gerado com sucesso.")


if __name__ == "__main__":
    main()
