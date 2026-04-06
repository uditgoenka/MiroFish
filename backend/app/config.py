"""
Configuration management.
Loads configuration from the .env file at the project root.
"""

import os
import stat
from dotenv import load_dotenv

# Load .env from the project root directory
# Path: MiroFish/.env (relative to backend/app/config.py)
project_root_env = os.path.join(os.path.dirname(__file__), '../../.env')

if os.path.exists(project_root_env):
    load_dotenv(project_root_env, override=True)
else:
    # If no .env at project root, fall back to environment variables (for production)
    load_dotenv(override=True)


class Config:
    """Flask configuration class."""

    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY', 'mirofish-secret-key')
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'

    # JSON settings — disable ASCII escaping so non-ASCII characters render directly
    JSON_AS_ASCII = False

    # LLM settings (unified OpenAI format)
    LLM_API_KEY = os.environ.get('LLM_API_KEY')
    LLM_BASE_URL = os.environ.get('LLM_BASE_URL', 'https://api.openai.com/v1')
    LLM_MODEL_NAME = os.environ.get('LLM_MODEL_NAME', 'gpt-4o-mini')

    # OpenViking context database settings
    OPENVIKING_MODE = os.environ.get('OPENVIKING_MODE', 'local')
    OPENVIKING_DATA_PATH = os.environ.get(
        'OPENVIKING_DATA_PATH',
        os.path.abspath(os.path.join(os.path.dirname(__file__), '../openviking_data'))
    )
    OPENVIKING_SERVER_URL = os.environ.get('OPENVIKING_SERVER_URL', 'http://localhost:1933')

    # File upload settings
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), '../uploads')
    ALLOWED_EXTENSIONS = {'pdf', 'md', 'txt', 'markdown'}

    # Text processing settings
    DEFAULT_CHUNK_SIZE = 500   # default chunk size
    DEFAULT_CHUNK_OVERLAP = 50  # default overlap size

    # OASIS simulation settings
    OASIS_DEFAULT_MAX_ROUNDS = int(os.environ.get('OASIS_DEFAULT_MAX_ROUNDS', '10'))
    OASIS_SIMULATION_DATA_DIR = os.path.join(os.path.dirname(__file__), '../uploads/simulations')

    # OASIS platform available actions
    OASIS_TWITTER_ACTIONS = [
        'CREATE_POST', 'LIKE_POST', 'REPOST', 'FOLLOW', 'DO_NOTHING', 'QUOTE_POST'
    ]
    OASIS_REDDIT_ACTIONS = [
        'LIKE_POST', 'DISLIKE_POST', 'CREATE_POST', 'CREATE_COMMENT',
        'LIKE_COMMENT', 'DISLIKE_COMMENT', 'SEARCH_POSTS', 'SEARCH_USER',
        'TREND', 'REFRESH', 'DO_NOTHING', 'FOLLOW', 'MUTE'
    ]

    # Report Agent settings
    REPORT_AGENT_MAX_TOOL_CALLS = int(os.environ.get('REPORT_AGENT_MAX_TOOL_CALLS', '5'))
    REPORT_AGENT_MAX_REFLECTION_ROUNDS = int(os.environ.get('REPORT_AGENT_MAX_REFLECTION_ROUNDS', '2'))
    REPORT_AGENT_TEMPERATURE = float(os.environ.get('REPORT_AGENT_TEMPERATURE', '0.5'))

    @classmethod
    def validate(cls):
        """Validate required configuration values."""
        errors = []
        if not cls.LLM_API_KEY:
            errors.append("LLM_API_KEY is not configured")
        if cls.OPENVIKING_MODE == 'server' and not cls.OPENVIKING_SERVER_URL:
            errors.append("OPENVIKING_SERVER_URL is not configured (required for server mode)")
        return errors

    @classmethod
    def ensure_openviking_config(cls):
        """Auto-generate the OpenViking config file (JSON), reusing the project LLM API key.

        OpenViking expects JSON format. The config is regenerated whenever the
        LLM credentials change (detected via api_key + base_url + model hash).
        """
        import json
        import hashlib

        config_dir = os.path.expanduser('~/.openviking')
        config_path = os.path.join(config_dir, 'ov.conf')

        data_path = os.path.abspath(cls.OPENVIKING_DATA_PATH)
        api_key = cls.LLM_API_KEY or ''
        api_base = cls.LLM_BASE_URL or 'https://api.openai.com/v1'
        model_name = cls.LLM_MODEL_NAME or 'gpt-4o-mini'

        # Build the config dict (JSON format required by OpenViking)
        config_data = {
            "storage": {
                "workspace": data_path,
                "agfs": {
                    "backend": "local",
                    "mode": "binding-client",
                    "use_ssl": False
                }
            },
            "embedding": {
                "dense": {
                    "model": "text-embedding-3-small",
                    "api_base": api_base,
                    "api_key": api_key,
                    "dimension": 1536,
                    "input": "text"
                }
            },
            "vlm": {
                "model": model_name,
                "api_base": api_base,
                "api_key": api_key,
                "provider": "openai"
            },
            "log": {
                "level": "info",
                "output": "stdout"
            }
        }

        # Regenerate if file missing, not valid JSON, or credentials changed
        should_write = True
        credential_hash = hashlib.md5(f"{api_key}{api_base}{model_name}".encode()).hexdigest()

        if os.path.exists(config_path):
            try:
                with open(config_path, 'r') as f:
                    existing = json.load(f)
                existing_hash = hashlib.md5(
                    "{}{}{}".format(
                        existing.get("vlm", {}).get("api_key", ""),
                        existing.get("vlm", {}).get("api_base", ""),
                        existing.get("vlm", {}).get("model", ""),
                    ).encode()
                ).hexdigest()
                if existing_hash == credential_hash:
                    should_write = False
            except (json.JSONDecodeError, OSError):
                # Corrupt or unreadable config — overwrite
                pass

        if should_write:
            os.makedirs(config_dir, exist_ok=True)
            conf_json = json.dumps(config_data, indent=2, ensure_ascii=False)
            fd = os.open(config_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
                         stat.S_IRUSR | stat.S_IWUSR)
            with os.fdopen(fd, 'w') as f:
                f.write(conf_json)

        return config_path
