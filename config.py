"""
Configurações da aplicação.
Centraliza todas as constantes e settings.
"""

import os

# API Configuration
GEMINI_MODEL = "gemini-2.5-flash"
FRED_API_KEY = os.getenv("FRED_API_KEY", None)  # Registrar em https://fred.stlouisfed.org/docs/api/

# Output
OUTPUT_HTML = "mapa_educacional.html"

# Data Sources
COUNTRIES = ["BRA", "USA", "JPN", "TUR", "MEX"]

# BC SGS Series IDs
BC_SELIC_SERIES = 432  # Taxa Selic
BC_IPCA_MENSAL_SERIES = 27863  # IPCA mensal (%)

# Cache
CACHE_ENABLED = False  # TODO: Implementar Redis cache
CACHE_TTL_MINUTES = 60

# Logging
LOG_LEVEL = "INFO"
LOG_FILE = None  # None = stdout only
