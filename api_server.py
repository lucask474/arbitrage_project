import os
import logging
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, jsonify, send_from_directory, request

from section_service import SectionService

# Ensure logs directory exists first
os.makedirs("logs", exist_ok=True)

# Setup logging to file and console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/api.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder=".")
service = SectionService()

# HTML cache with TTL for production resilience
html_cache = {"content": None, "timestamp": None}
HTML_CACHE_TTL_MINUTES = 60

# Security: Whitelist valid countries and sections
VALID_COUNTRIES = {"BRA", "USA", "JPN", "TUR", "MEX"}
VALID_SECTIONS = {"cenariomacroeconomico", "papelnaeconomiamundial", "riscopais", "cambio", "noticias"}

# Simple rate limiting (requests per IP per minute)
request_counts = {}
MAX_REQUESTS_PER_MINUTE = 60


def add_security_headers(f):
    """Middleware to add security headers to responses."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        response = f(*args, **kwargs)
        if isinstance(response, tuple):
            content, status = response[0], response[1]
            headers = response[2] if len(response) > 2 else {}
        else:
            content, status, headers = response, 200, {}
        
        # Security headers
        headers.update({
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Permissions-Policy": "geolocation=(), microphone=(), camera=()"
        })
        
        return content, status, headers
    
    return decorated_function


def rate_limit(f):
    """Simple rate limiting by IP address."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        now = datetime.utcnow()
        client_ip = request.remote_addr or "unknown"
        
        # Clean up old entries (older than 1 minute)
        for ip in list(request_counts.keys()):
            if now - request_counts[ip]["reset_time"] > timedelta(minutes=1):
                del request_counts[ip]
        
        # Check rate limit
        if client_ip not in request_counts:
            request_counts[client_ip] = {"count": 0, "reset_time": now}
        
        request_counts[client_ip]["count"] += 1
        
        if request_counts[client_ip]["count"] > MAX_REQUESTS_PER_MINUTE:
            logger.warning(f"Rate limit exceeded for {client_ip}")
            return jsonify({"error": "Muitas requisições. Aguarde um minuto."}), 429
        
        return f(*args, **kwargs)
    
    return decorated_function


@app.route("/health")
@add_security_headers
@rate_limit
def health():
    """Health check endpoint for production monitoring and load balancers."""
    try:
        logger.info("Health check request")
        return jsonify({
            "status": "ok",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "app": "Mapa Educacional de Arbitragem"
        }), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({"status": "error"}), 500


@app.route("/")
@add_security_headers
@rate_limit
def index():
    """Serve cached or fresh HTML map. Cache TTL: 60 minutes."""
    global html_cache
    now = datetime.utcnow()
    
    # Check cache validity
    if html_cache["content"] and html_cache["timestamp"]:
        age_minutes = (now - html_cache["timestamp"]).total_seconds() / 60
        if age_minutes < HTML_CACHE_TTL_MINUTES:
            logger.info(f"Serving HTML from cache (age: {age_minutes:.1f}min)")
            return html_cache["content"], 200, {
                "Content-Type": "text/html; charset=utf-8",
                "Cache-Control": "public, max-age=3600"
            }
    
    # Load fresh HTML from file
    try:
        logger.info("Loading fresh HTML from mapa_educacional.html")
        with open("mapa_educacional.html", "r", encoding="utf-8") as f:
            content = f.read()
            html_cache["content"] = content
            html_cache["timestamp"] = now
            logger.info(f"HTML cache updated (size: {len(content)} bytes)")
            return content, 200, {
                "Content-Type": "text/html; charset=utf-8",
                "Cache-Control": "public, max-age=3600"
            }
    except Exception as e:
        logger.error(f"Failed to load HTML: {e}")
        return jsonify({"error": "Mapa não disponível"}), 500


@app.route("/<section>/<country_slug>")
@add_security_headers
@rate_limit
def section_endpoint(section: str, country_slug: str):
    """
    API endpoint for dynamic country sections (loads async in popup).
    
    Security: Validates country and section against whitelist.
    Errors are logged in detail but returned as generic messages to clients.
    """
    try:
        # Input validation against whitelist (country can be any alias, section must match)
        valid_countries = {"brasil", "eua", "japao", "turquia", "mexico"}
        if country_slug.lower() not in valid_countries:
            logger.warning(f"Invalid country requested: {country_slug}")
            return jsonify({"error": "País não encontrado"}), 400
        
        if section.lower() not in VALID_SECTIONS:
            logger.warning(f"Invalid section requested: {section}")
            return jsonify({"error": "Seção não encontrada"}), 400
        
        logger.info(f"Section request: {section}/{country_slug}")
        payload = service.get_section(section, country_slug)
        logger.info(f"Section served: {section}/{country_slug}")
        return jsonify(payload), 200
    
    except ValueError as exc:
        # Log detailed error internally
        logger.warning(f"Validation error for {section}/{country_slug}: {exc}")
        # Return generic message to client
        return jsonify({"error": "Dados inválidos. Verifique país e seção."}), 400
    
    except KeyError as exc:
        logger.warning(f"Missing data for {section}/{country_slug}: {exc}")
        return jsonify({"error": "Dados não disponível para esta seção"}), 404
    
    except Exception as exc:
        # Log full exception internally for debugging
        logger.exception(f"Internal error for {section}/{country_slug}")
        # Return generic message to client (no stack trace!)
        return jsonify({"error": "Falha interna ao montar a seção"}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    logger.info(f"Starting API server on port {port}")
    app.run(host="0.0.0.0", port=port, debug=False)
