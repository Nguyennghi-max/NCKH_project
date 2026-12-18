"""System Logs Service for NCKH_SMART_HUB_V3 (IoT & Robotics Edition).
Tracks LOGIN (FaceID & Credentials), DOOR_OPEN (Relay / GPIO triggers),
ADMIN_ACTION (CRUD operations), and ERROR events.
"""
import json
from typing import Optional, Dict, Any, List
from src.data.database import get_db_connection


class SystemLogService:
    @staticmethod
    def log(
        log_type: str,
        user_id: Optional[str] = None,
        locker_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> Optional[int]:
        """Append a record into system_logs table."""
        conn = get_db_connection()
        cur = conn.cursor()
        log_id = None
        try:
            details_json = json.dumps(details, ensure_ascii=False) if details is not None else None
            cur.execute("""
            INSERT INTO system_logs (log_type, user_id, locker_id, details)
            VALUES (?, ?, ?, ?);
            """, (log_type, user_id, locker_id, details_json))
            conn.commit()
            log_id = cur.lastrowid
        except Exception as e:
            print(f"[SystemLogService Error] Failed to write log: {e}")
        finally:
            conn.close()
        return log_id

    @staticmethod
    def get_logs(
        limit: int = 100,
        log_type: Optional[str] = None,
        user_id: Optional[str] = None,
        locker_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieve recent system logs joined with users and lockers."""
        conn = get_db_connection()
        cur = conn.cursor()
        query = """
        SELECT s.id, s.log_type, s.user_id, s.locker_id, s.details, s.created_at,
               u.full_name as user_name, u.employee_code, r.role_name, r.role_code,
               l.locker_code, l.location as locker_location
        FROM system_logs s
        LEFT JOIN users u ON s.user_id = u.id
        LEFT JOIN roles r ON u.role_id = r.id
        LEFT JOIN lockers l ON s.locker_id = l.id
        WHERE 1=1
        """
        params = []
        if log_type:
            query += " AND s.log_type = ?"
            params.append(log_type)
        if user_id:
            query += " AND s.user_id = ?"
            params.append(user_id)
        if locker_id:
            query += " AND s.locker_id = ?"
            params.append(locker_id)

        query += " ORDER BY s.id DESC LIMIT ?;"
        params.append(limit)

        cur.execute(query, tuple(params))
        rows = cur.fetchall()
        conn.close()

        results = []
        for r in rows:
            parsed_details = None
            if r["details"]:
                try:
                    parsed_details = json.loads(r["details"])
                except Exception:
                    parsed_details = {"raw": r["details"]}

            results.append({
                "id": r["id"],
                "log_type": r["log_type"],
                "user_id": r["user_id"],
                "user_name": r["user_name"] or "Khách Chưa Xác Thực",
                "employee_code": r["employee_code"] or "N/A",
                "role_name": r["role_name"] or "SYSTEM",
                "locker_id": r["locker_id"],
                "locker_code": r["locker_code"] or "N/A",
                "locker_location": r["locker_location"] or "N/A",
                "details": parsed_details,
                "created_at": r["created_at"],
            })
        return results


# Backward compatibility alias
class AuditService:
    @staticmethod
    def log(action: str, target_table: str = "", target_id: Optional[str] = None, admin_id: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        merged = {"action": action, "target_table": target_table, "target_id": target_id}
        if details:
            merged.update(details)
        SystemLogService.log(log_type="ADMIN_ACTION", user_id=admin_id, details=merged)

    @staticmethod
    def get_logs(limit: int = 100, action: Optional[str] = None, target_table: Optional[str] = None):
        return SystemLogService.get_logs(limit=limit, log_type="ADMIN_ACTION")
