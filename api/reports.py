from flask import Blueprint, jsonify
from auth.middleware import require_role
from auth.models import _USER_STORE

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/payroll", methods=["GET"])
@require_role("finance", "admin")
def payroll_summary():
    # Stub: real implementation queries payroll DB.
    summary = {
        "total_headcount": len(_USER_STORE),
        "active_employees": sum(1 for u in _USER_STORE.values() if u.is_active),
        "departments": ["Engineering", "HR", "Finance", "Operations"],
        "note": "Full payroll data available via the payroll service API.",
    }
    return jsonify(summary), 200


@reports_bp.route("/audit", methods=["GET"])
@require_role("admin")
def audit_log():
    # Stub: real implementation queries audit log DB / SIEM.
    return jsonify({
        "message": "Audit log endpoint — connect to SIEM for full log data.",
        "entries": [],
    }), 200
