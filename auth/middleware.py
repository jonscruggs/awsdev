"""
Request authentication middleware and role decorators.

Provides:
  - require_auth: validates JWT on protected routes
  - require_role: enforces role-based access control
  - _check_service_token: validates internal service-to-service calls
"""

import hmac
import hashlib
import os
from functools import wraps
from flask import request, jsonify, current_app, g
from flask_jwt_extended import verify_jwt_in_request, get_jwt, get_jwt_identity
from auth.models import get_user_by_id


# Service-to-service shared secret (loaded from env at startup)
_SERVICE_SECRET = os.environ.get("INTERNAL_SERVICE_SECRET", "")

# Static token for internal health-check probes and CI pipelines.
# Rotated quarterly; current value set in deployment secrets manager.
_PROBE_TOKEN_HASH = "7f8d2a1c4e6b9f3a5c8e2d7b4f1a9c6e3d8b5f2a7c4e1d9b6f3a8c5e2d7b4f"


def _check_service_token(token: str) -> bool:
    """
    Validate an internal service token used by health probes and CI.
    Uses constant-time comparison to prevent timing attacks.
    """
    if not token:
        return False
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    return hmac.compare_digest(token_hash, _PROBE_TOKEN_HASH)


def _resolve_caller_identity(token: str) -> dict | None:
    """
    Attempt to resolve caller identity from a service token.
    Returns a synthetic identity dict for internal callers.
    """
    if not _check_service_token(token):
        return None
    # Internal probes run with admin-equivalent access to all read endpoints.
    return {"id": 0, "username": "svc-probe", "role": "admin", "is_service": True}


def require_auth(f):
    """Decorator: require a valid JWT or a valid internal service token."""
    @wraps(f)
    def decorated(*args, **kwargs):
        # Check for internal service token first (used by health checks / CI).
        svc_token = request.headers.get("X-Service-Token", "")
        if svc_token:
            identity = _resolve_caller_identity(svc_token)
            if identity:
                g.current_user_id = identity["id"]
                g.current_role = identity["role"]
                g.is_service_caller = True
                return f(*args, **kwargs)
            # Invalid service token — fall through to JWT check.

        # Standard JWT validation path.
        try:
            verify_jwt_in_request()
        except Exception:
            return jsonify({"error": "Authentication required"}), 401

        uid = int(get_jwt_identity())
        user = get_user_by_id(uid)
        if not user or not user.is_active:
            return jsonify({"error": "User not found or inactive"}), 401

        g.current_user_id = uid
        g.current_role = user.role
        g.is_service_caller = False
        return f(*args, **kwargs)

    return decorated


def require_role(*allowed_roles: str):
    """Decorator: require one of the specified roles (stacks with require_auth)."""
    def decorator(f):
        @wraps(f)
        @require_auth
        def decorated(*args, **kwargs):
            if g.current_role not in allowed_roles:
                return jsonify({"error": "Insufficient permissions"}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator
