"""Asset, Smart Locker, and IoT Slot Service for NCKH_SMART_HUB_V3.
Manages smart lockers (HUB stations), hardware locker slots (GPIO/Relay/Sensors),
device assignments (1-1 current_slot_id), borrow/return transactions with door opening events.
"""
import uuid
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from src.data.database import get_db_connection
from src.data.audit_service import SystemLogService


class AssetService:

    # ------------------ LOCKERS MANAGEMENT ------------------

    @staticmethod
    def get_all_lockers() -> List[Dict[str, Any]]:
        """List all smart lockers with slot capacity and live inventory counts."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
        SELECT l.*,
               (SELECT COUNT(*) FROM locker_slots s WHERE s.locker_id = l.id) as total_slots,
               (SELECT COUNT(*) FROM locker_slots s WHERE s.locker_id = l.id AND s.status = 'AVAILABLE') as available_slots,
               (SELECT COUNT(*) FROM locker_slots s WHERE s.locker_id = l.id AND s.status = 'IN_USE') as in_use_slots
        FROM lockers l
        ORDER BY l.locker_code ASC;
        """)
        rows = cur.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_locker_by_id(locker_id: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM lockers WHERE id = ?;", (locker_id,))
        row = cur.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def create_locker(
        locker_code: str,
        location: str,
        mac_address: Optional[str] = None,
        total_slots: int = 4,
        admin_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a new smart locker station and automatically initialize its physical slots."""
        locker_id = locker_code.strip()
        clean_mac = mac_address.strip() if mac_address and mac_address.strip() else f"B8:27:EB:{uuid.uuid4().hex[:6].upper()}"

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
        INSERT INTO lockers (id, locker_code, mac_address, location, status)
        VALUES (?, ?, ?, ?, 'ONLINE');
        """, (locker_id, locker_code.strip(), clean_mac, location.strip()))

        # Auto-create slots 1..N
        for slot_num in range(1, max(1, total_slots) + 1):
            slot_id = f"SLOT-{locker_code}-{slot_num:02d}"
            cur.execute("""
            INSERT INTO locker_slots (id, locker_id, slot_number, has_sensor, is_door_open, status)
            VALUES (?, ?, ?, 1, 0, 'AVAILABLE');
            """, (slot_id, locker_id, slot_num))

        conn.commit()
        conn.close()

        SystemLogService.log(
            log_type="ADMIN_ACTION",
            user_id=admin_id,
            locker_id=locker_id,
            details={"action": "ADD_LOCKER", "locker_code": locker_code, "location": location, "slots": total_slots}
        )
        return {"id": locker_id, "locker_code": locker_code, "location": location, "total_slots": total_slots}

    @staticmethod
    def update_locker_status(locker_id: str, new_status: str, admin_id: Optional[str] = None) -> bool:
        """Update locker operational status: ONLINE, OFFLINE, MAINTENANCE."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM lockers WHERE id = ?;", (locker_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return False

        old_status = row["status"]
        cur.execute("UPDATE lockers SET status = ? WHERE id = ?;", (new_status, locker_id))
        conn.commit()
        conn.close()

        SystemLogService.log(
            log_type="ADMIN_ACTION",
            user_id=admin_id,
            locker_id=locker_id,
            details={"action": "UPDATE_LOCKER_STATUS", "locker_code": row["locker_code"], "old": old_status, "new": new_status}
        )
        return True

    # ------------------ LOCKER SLOTS (HARDWARE / GPIO / RELAY) ------------------

    @staticmethod
    def get_slots_by_locker(locker_id: str) -> List[Dict[str, Any]]:
        """Retrieve all slots belonging to a locker, with current asset inside."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
        SELECT s.*,
               a.id as asset_id, a.asset_code, a.asset_name, a.category, a.condition_note, a.status as asset_status
        FROM locker_slots s
        LEFT JOIN assets a ON a.current_slot_id = s.id
        WHERE s.locker_id = ?
        ORDER BY s.slot_number ASC;
        """, (locker_id,))
        rows = cur.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def toggle_slot_door(slot_id: str, is_open: bool, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Trigger door solenoid relay simulation (Open/Close door)."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
        SELECT s.*, l.locker_code, l.location
        FROM locker_slots s
        JOIN lockers l ON s.locker_id = l.id
        WHERE s.id = ?;
        """, (slot_id,))
        slot_row = cur.fetchone()
        if not slot_row:
            conn.close()
            raise ValueError("Không tìm thấy ngăn tủ này!")

        door_val = 1 if is_open else 0
        cur.execute("UPDATE locker_slots SET is_door_open = ? WHERE id = ?;", (door_val, slot_id))
        conn.commit()
        conn.close()

        if is_open:
            SystemLogService.log(
                log_type="DOOR_OPEN",
                user_id=user_id,
                locker_id=slot_row["locker_id"],
                details={
                    "slot_id": slot_id,
                    "slot_number": slot_row["slot_number"],
                    "locker_code": slot_row["locker_code"],
                    "message": f"Cửa ngăn số {slot_row['slot_number']} tại tủ {slot_row['locker_code']} được kích hoạt mở"
                }
            )

        return {
            "slot_id": slot_id,
            "slot_number": slot_row["slot_number"],
            "locker_code": slot_row["locker_code"],
            "is_door_open": bool(door_val)
        }

    # ------------------ ASSETS MANAGEMENT ------------------

    @staticmethod
    def get_all_assets(status: Optional[str] = None, category: Optional[str] = None, locker_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List assets joined with exact locker slot and station."""
        conn = get_db_connection()
        cur = conn.cursor()
        query = """
        SELECT a.*,
               s.slot_number, s.has_sensor, s.is_door_open, s.status as slot_status,
               l.id as locker_id, l.locker_code, l.location, l.status as locker_status
        FROM assets a
        LEFT JOIN locker_slots s ON a.current_slot_id = s.id
        LEFT JOIN lockers l ON s.locker_id = l.id
        WHERE 1=1
        """
        params = []
        if status:
            query += " AND a.status = ?"
            params.append(status)
        if category:
            query += " AND a.category = ?"
            params.append(category)
        if locker_id:
            query += " AND l.id = ?"
            params.append(locker_id)

        query += " ORDER BY a.asset_code ASC;"
        cur.execute(query, tuple(params))
        rows = cur.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_asset_by_id(asset_id: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
        SELECT a.*,
               s.slot_number, s.status as slot_status,
               l.id as locker_id, l.locker_code, l.location
        FROM assets a
        LEFT JOIN locker_slots s ON a.current_slot_id = s.id
        LEFT JOIN lockers l ON s.locker_id = l.id
        WHERE a.id = ?;
        """, (asset_id,))
        row = cur.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def create_asset(
        asset_code: str,
        asset_name: str,
        category: str,
        current_slot_id: Optional[str] = None,
        condition_note: str = "",
        image_url: str = "",
        admin_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create new equipment and associate it to an exact locker slot."""
        asset_id = f"ASSET-{uuid.uuid4().hex[:8].upper()}"
        conn = get_db_connection()
        cur = conn.cursor()

        # If slot specified, verify slot exists
        if current_slot_id:
            cur.execute("SELECT * FROM locker_slots WHERE id = ?;", (current_slot_id,))
            slot = cur.fetchone()
            if not slot:
                conn.close()
                raise ValueError("Ngăn tủ được chọn không tồn tại!")
            # Mark slot as IN_USE
            cur.execute("UPDATE locker_slots SET status = 'IN_USE' WHERE id = ?;", (current_slot_id,))

        cur.execute("""
        INSERT INTO assets (id, asset_code, asset_name, category, current_slot_id, status, condition_note, image_url)
        VALUES (?, ?, ?, ?, ?, 'AVAILABLE', ?, ?);
        """, (asset_id, asset_code.strip(), asset_name.strip(), category.strip(), current_slot_id, condition_note.strip(), image_url.strip()))

        conn.commit()
        conn.close()

        SystemLogService.log(
            log_type="ADMIN_ACTION",
            user_id=admin_id,
            details={"action": "ADD_ASSET", "asset_code": asset_code, "asset_name": asset_name, "slot_id": current_slot_id}
        )
        return {"id": asset_id, "asset_code": asset_code, "asset_name": asset_name}

    @staticmethod
    def update_asset_status(asset_id: str, new_status: str, admin_id: Optional[str] = None) -> bool:
        """Update asset status: AVAILABLE, BORROWED, MAINTENANCE, LOST."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM assets WHERE id = ?;", (asset_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return False

        old_status = row["status"]
        cur.execute("UPDATE assets SET status = ? WHERE id = ?;", (new_status, asset_id))
        conn.commit()
        conn.close()

        SystemLogService.log(
            log_type="ADMIN_ACTION",
            user_id=admin_id,
            details={"action": "CHANGE_ASSET_STATUS", "asset_code": row["asset_code"], "old": old_status, "new": new_status}
        )
        return True

    @staticmethod
    def delete_asset(asset_id: str, admin_id: Optional[str] = None) -> bool:
        """Remove an asset from inventory."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM assets WHERE id = ?;", (asset_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return False

        # Release slot if occupied
        if row["current_slot_id"]:
            cur.execute("UPDATE locker_slots SET status = 'AVAILABLE' WHERE id = ?;", (row["current_slot_id"],))

        cur.execute("DELETE FROM assets WHERE id = ?;", (asset_id,))
        conn.commit()
        conn.close()

        SystemLogService.log(
            log_type="ADMIN_ACTION",
            user_id=admin_id,
            details={"action": "REMOVE_ASSET", "asset_code": row["asset_code"], "asset_name": row["asset_name"]}
        )
        return True

    # ------------------ BORROW & RETURN WORKFLOW (IOT & RELAY) ------------------

    @staticmethod
    def borrow_device(
        user_id: str,
        asset_id: str,
        duration_hours: int = 24,
    ) -> Dict[str, Any]:
        """
        Execute borrow transaction:
        - Check user is ACTIVE
        - Check asset is AVAILABLE and in a locker slot
        - Pop open locker slot door (Relay trigger)
        - Vacate slot (slot becomes AVAILABLE)
        - Update asset status to BORROWED, current_slot_id to NULL
        - Insert borrow_transactions record
        - Log DOOR_OPEN & ADMIN_ACTION to system_logs
        """
        conn = get_db_connection()
        cur = conn.cursor()

        # Check user
        cur.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
        user_row = cur.fetchone()
        if not user_row:
            conn.close()
            raise ValueError("Người dùng không tồn tại!")
        if user_row["status"] == "LOCKED":
            conn.close()
            raise ValueError(f"Tài khoản nhân viên '{user_row['full_name']}' đang bị KHÓA! Bạn không được phép mượn thiết bị.")

        # Check asset & slot
        cur.execute("""
        SELECT a.*, s.id as slot_id, s.slot_number, l.id as locker_id, l.locker_code, l.location
        FROM assets a
        LEFT JOIN locker_slots s ON a.current_slot_id = s.id
        LEFT JOIN lockers l ON s.locker_id = l.id
        WHERE a.id = ?;
        """, (asset_id,))
        asset_row = cur.fetchone()
        if not asset_row:
            conn.close()
            raise ValueError("Thiết bị không tồn tại!")
        if asset_row["status"] != "AVAILABLE":
            conn.close()
            raise ValueError(f"Thiết bị đang ở trạng thái '{asset_row['status']}', không thể mượn!")

        borrow_slot_id = asset_row["slot_id"]
        if not borrow_slot_id:
            # Fallback: find any available slot in any online locker
            cur.execute("SELECT id FROM locker_slots WHERE status = 'AVAILABLE' LIMIT 1;")
            fallback = cur.fetchone()
            borrow_slot_id = fallback[0] if fallback else "SLOT-A01-01"

        now = datetime.now()
        expected_return = now + timedelta(hours=max(1, duration_hours))
        trx_id = f"TRX-{uuid.uuid4().hex[:8].upper()}"
        trx_code = f"BORROW-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"

        # 1. Update asset: BORROWED and unassigned from slot
        cur.execute("UPDATE assets SET status = 'BORROWED', current_slot_id = NULL WHERE id = ?;", (asset_id,))

        # 2. Release slot: status = AVAILABLE
        if asset_row["slot_id"]:
            cur.execute("UPDATE locker_slots SET status = 'AVAILABLE', is_door_open = 0 WHERE id = ?;", (asset_row["slot_id"],))

        # 3. Insert transaction
        cur.execute("""
        INSERT INTO borrow_transactions (id, transaction_code, user_id, asset_id, borrow_slot_id, return_slot_id, borrow_time, expected_return_time, status)
        VALUES (?, ?, ?, ?, ?, NULL, ?, ?, 'BORROWING');
        """, (trx_id, trx_code, user_id, asset_id, borrow_slot_id, now.strftime('%Y-%m-%d %H:%M:%S'), expected_return.strftime('%Y-%m-%d %H:%M:%S')))

        conn.commit()
        conn.close()

        # 4. Log DOOR_OPEN & Transaction Log
        SystemLogService.log(
            log_type="DOOR_OPEN",
            user_id=user_id,
            locker_id=asset_row["locker_id"],
            details={
                "action": "BORROW_DOOR_OPEN",
                "slot_number": asset_row["slot_number"],
                "locker_code": asset_row["locker_code"],
                "asset_code": asset_row["asset_code"],
                "asset_name": asset_row["asset_name"],
            }
        )

        return {
            "transaction_id": trx_id,
            "transaction_code": trx_code,
            "asset_name": asset_row["asset_name"],
            "locker_code": asset_row["locker_code"] or "HUB-A01",
            "slot_number": asset_row["slot_number"] or 1,
            "borrow_time": now.strftime('%Y-%m-%d %H:%M:%S'),
            "expected_return": expected_return.strftime('%Y-%m-%d %H:%M:%S'),
        }

    @staticmethod
    def return_device(transaction_id: str, return_slot_id: Optional[str] = None, admin_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Execute return transaction:
        - Verify transaction is in BORROWING/OVERDUE state
        - Determine return slot (user selected or auto-pick first AVAILABLE slot)
        - Put asset into return slot
        - Mark slot as IN_USE
        - Set asset status back to AVAILABLE and current_slot_id = return_slot_id
        - Update transaction status to RETURNED and actual_return_time to NOW
        - Log DOOR_OPEN & RETURN to system_logs
        """
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
        SELECT t.*, a.asset_name, a.asset_code, u.full_name as user_name, u.status as user_status
        FROM borrow_transactions t
        JOIN assets a ON t.asset_id = a.id
        JOIN users u ON t.user_id = u.id
        WHERE t.id = ?;
        """, (transaction_id,))
        trx_row = cur.fetchone()

        if not trx_row:
            conn.close()
            raise ValueError("Giao dịch mượn không tồn tại!")
        if trx_row["status"] == "RETURNED":
            conn.close()
            raise ValueError("Thiết bị này đã được trả trước đó!")

        if trx_row["user_status"] == "LOCKED":
            is_admin_override = False
            if admin_id:
                cur.execute("SELECT r.role_code FROM users u JOIN roles r ON u.role_id = r.id WHERE u.id = ?;", (admin_id,))
                adm_row = cur.fetchone()
                if adm_row and adm_row["role_code"] in ["ADMIN", "SUB_ADMIN"]:
                    is_admin_override = True
            if not is_admin_override:
                conn.close()
                raise ValueError(f"Tài khoản nhân viên '{trx_row['user_name']}' đang bị KHÓA! Bạn không được phép xác nhận hoàn trả thiết bị lúc này.")

        # Find or validate return slot
        if not return_slot_id:
            # Try to return to borrow_slot_id if available, else first AVAILABLE slot
            cur.execute("SELECT id, locker_id, slot_number FROM locker_slots WHERE id = ? AND status = 'AVAILABLE';", (trx_row["borrow_slot_id"],))
            slot_cand = cur.fetchone()
            if not slot_cand:
                cur.execute("SELECT id, locker_id, slot_number FROM locker_slots WHERE status = 'AVAILABLE' LIMIT 1;")
                slot_cand = cur.fetchone()

            if not slot_cand:
                conn.close()
                raise ValueError("Toàn bộ các ngăn tủ đồ đều đã đầy! Vui lòng liên hệ ban quản lý.")
            chosen_slot_id = slot_cand["id"]
            chosen_slot_number = slot_cand["slot_number"]
            chosen_locker_id = slot_cand["locker_id"]
        else:
            cur.execute("SELECT id, locker_id, slot_number FROM locker_slots WHERE id = ?;", (return_slot_id,))
            slot_cand = cur.fetchone()
            if not slot_cand:
                conn.close()
                raise ValueError("Ngăn tủ trả đồ không tồn tại!")
            chosen_slot_id = slot_cand["id"]
            chosen_slot_number = slot_cand["slot_number"]
            chosen_locker_id = slot_cand["locker_id"]

        now = datetime.now()
        now_str = now.strftime('%Y-%m-%d %H:%M:%S')

        # 1. Update slot: IN_USE
        cur.execute("UPDATE locker_slots SET status = 'IN_USE', is_door_open = 0 WHERE id = ?;", (chosen_slot_id,))

        # 2. Update asset: AVAILABLE & assigned to chosen_slot_id
        cur.execute("UPDATE assets SET status = 'AVAILABLE', current_slot_id = ? WHERE id = ?;", (chosen_slot_id, trx_row["asset_id"]))

        # 3. Update transaction
        cur.execute("""
        UPDATE borrow_transactions
        SET status = 'RETURNED', actual_return_time = ?, return_slot_id = ?
        WHERE id = ?;
        """, (now_str, chosen_slot_id, transaction_id))

        conn.commit()
        conn.close()

        # 4. Log DOOR_OPEN
        SystemLogService.log(
            log_type="DOOR_OPEN",
            user_id=admin_id or trx_row["user_id"],
            locker_id=chosen_locker_id,
            details={
                "action": "RETURN_DOOR_OPEN",
                "slot_number": chosen_slot_number,
                "asset_code": trx_row["asset_code"],
                "asset_name": trx_row["asset_name"],
                "actual_return_time": now_str,
            }
        )

        return {
            "transaction_id": transaction_id,
            "asset_name": trx_row["asset_name"],
            "return_slot_id": chosen_slot_id,
            "slot_number": chosen_slot_number,
            "actual_return_time": now_str,
            "status": "RETURNED",
        }

    @staticmethod
    def get_user_active_borrows(user_id: str) -> List[Dict[str, Any]]:
        """Retrieve equipment currently held by a specific employee."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
        SELECT t.id as transaction_id, t.transaction_code, t.borrow_time, t.expected_return_time, t.status,
               a.id as asset_id, a.asset_code, a.asset_name, a.category, a.image_url,
               bs.slot_number as borrow_slot_number, bl.locker_code as borrow_locker_code
        FROM borrow_transactions t
        JOIN assets a ON t.asset_id = a.id
        LEFT JOIN locker_slots bs ON t.borrow_slot_id = bs.id
        LEFT JOIN lockers bl ON bs.locker_id = bl.id
        WHERE t.user_id = ? AND t.status IN ('BORROWING', 'OVERDUE')
        ORDER BY t.borrow_time DESC;
        """, (user_id,))
        rows = cur.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_all_transactions(limit: int = 100) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
        SELECT t.*, u.full_name as user_name, u.employee_code,
               a.asset_code, a.asset_name, a.category,
               bs.slot_number as borrow_slot_num, bl.locker_code as borrow_locker_code,
               rs.slot_number as return_slot_num, rl.locker_code as return_locker_code
        FROM borrow_transactions t
        JOIN users u ON t.user_id = u.id
        JOIN assets a ON t.asset_id = a.id
        LEFT JOIN locker_slots bs ON t.borrow_slot_id = bs.id
        LEFT JOIN lockers bl ON bs.locker_id = bl.id
        LEFT JOIN locker_slots rs ON t.return_slot_id = rs.id
        LEFT JOIN lockers rl ON rs.locker_id = rl.id
        ORDER BY t.borrow_time DESC
        LIMIT ?;
        """, (limit,))
        rows = cur.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_kpi_stats() -> Dict[str, Any]:
        """Aggregate operational statistics including lockers and slot usage."""
        conn = get_db_connection()
        cur = conn.cursor()

        # Update overdue
        now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cur.execute("UPDATE borrow_transactions SET status = 'OVERDUE' WHERE status = 'BORROWING' AND expected_return_time < ?;", (now_str,))
        conn.commit()

        cur.execute("SELECT COUNT(*) FROM assets;")
        total_assets = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM assets WHERE status = 'BORROWED';")
        borrowed_assets = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM assets WHERE status = 'AVAILABLE';")
        available_assets = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM borrow_transactions WHERE status = 'OVERDUE';")
        overdue_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM users;")
        total_users = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM lockers;")
        total_lockers = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM locker_slots;")
        total_slots = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM locker_slots WHERE status = 'AVAILABLE';")
        available_slots = cur.fetchone()[0]

        conn.close()

        return {
            "total_assets": total_assets,
            "borrowed_assets": borrowed_assets,
            "available_assets": available_assets,
            "overdue_count": overdue_count,
            "total_users": total_users,
            "total_lockers": total_lockers,
            "total_slots": total_slots,
            "available_slots": available_slots,
        }
