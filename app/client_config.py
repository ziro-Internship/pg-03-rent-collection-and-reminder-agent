"""Load and validate client-specific configuration."""

from pathlib import Path
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "client.yaml"


def load_client_config(config_path=None):
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH

    if not path.exists():
        raise FileNotFoundError(f"Client configuration not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError("Client configuration must be a YAML mapping.")

    required_fields = [
        "client_name",
        "business_type",
        "city",
        "language",
        "timezone",
        "currency",
        "data_file",
    ]

    for field in required_fields:
        if not config.get(field):
            raise ValueError(f"Missing required client configuration: {field}")

    data_file = Path(config["data_file"])

    if data_file.is_absolute() or ".." in data_file.parts:
        raise ValueError("data_file must be a safe relative path inside data/.")

    resolved_data_path = (PROJECT_ROOT / "data" / data_file).resolve()
    data_directory = (PROJECT_ROOT / "data").resolve()

    if not resolved_data_path.is_relative_to(data_directory):
        raise ValueError("Client dataset must be inside the data directory.")

    if not resolved_data_path.is_file():
        raise FileNotFoundError(
            f"Client dataset not found: {resolved_data_path}"
        )

    config["resolved_data_path"] = resolved_data_path
    return config


def get_client_data_path():
    return load_client_config()["resolved_data_path"]