import importlib
import os
import pkgutil

from . import sources


def enabled_scraper_names():
    value = os.getenv("SCRAPERS")
    if not value:
        return None
    return {item.strip().lower() for item in value.split(",") if item.strip()}


def discover_scrapers():
    enabled = enabled_scraper_names()
    discovered = {}

    for module_info in pkgutil.iter_modules(sources.__path__):
        if module_info.name.startswith("_"):
            continue

        module = importlib.import_module(f"{sources.__name__}.{module_info.name}")
        name = getattr(module, "SCRAPER_NAME", module_info.name).lower()
        scrape = getattr(module, "scrape", None)

        if not callable(scrape):
            continue
        if enabled and name not in enabled:
            continue

        discovered[name] = scrape

    return discovered
