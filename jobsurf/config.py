"""Configuration loader for sites.yaml."""

from pathlib import Path
from typing import Any

import yaml

from jobsurf.models import SiteConfig

DEFAULT_CONFIG_PATH = Path("config/sites.yaml")


def load_sites_config(path: Path | str = DEFAULT_CONFIG_PATH) -> list[SiteConfig]:
    """Load and validate site definitions from a YAML file."""
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    raw: Any = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or "sites" not in raw:
        raise ValueError(f"Invalid config format in {config_path}: expected top-level 'sites' key")

    sites: list[SiteConfig] = []
    seen_ids: set[str] = set()
    for entry in raw["sites"]:
        site_id = str(entry["id"]).strip()
        if site_id in seen_ids:
            raise ValueError(f"Duplicate site id in {config_path}: {site_id}")
        seen_ids.add(site_id)

        sites.append(
            SiteConfig(
                id=site_id,
                company=str(entry["company"]).strip(),
                scraper=str(entry["scraper"]).strip(),
                url=str(entry["url"]).strip(),
                enabled=bool(entry.get("enabled", True)),
                verify_ssl=bool(entry.get("verify_ssl", True)),
                params=dict(entry.get("params") or {}),
            )
        )
    return sites
