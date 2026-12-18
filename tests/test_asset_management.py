"""Unit tests for NCKH_SMART_HUB_V3 (IoT & AI FaceID Edition).
Verifies the 8 relational tables, Smart Lockers, physical Locker Slots (GPIO/Relay),
Dual-Auth credentials, Borrow/Return door opening events, and System Logs.
"""
import uuid
import pytest
from src.data.database import init_db, seed_initial_data, get_db_connection
from src.services.asset_service import AssetService
from src.services.user_service import UserService
from src.data.audit_service import SystemLogService


@pytest.fixture(autouse=True)
def setup_db():
    init_db()
    seed_initial_data()
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE assets SET status = 'AVAILABLE', current_slot_id = 'SLOT-A01-01' WHERE id = 'ASSET-01' AND current_slot_id IS NULL;")
    cur.execute("UPDATE assets SET status = 'AVAILABLE', current_slot_id = 'SLOT-A01-02' WHERE id = 'ASSET-02' AND current_slot_id IS NULL;")
    cur.execute("UPDATE assets SET status = 'AVAILABLE', current_slot_id = 'SLOT-B02-01' WHERE id = 'ASSET-03' AND current_slot_id IS NULL;")
    cur.execute("UPDATE assets SET status = 'AVAILABLE', current_slot_id = 'SLOT-B02-02' WHERE id = 'ASSET-04' AND current_slot_id IS NULL;")
    cur.execute("UPDATE assets SET status = 'AVAILABLE', current_slot_id = 'SLOT-A01-03' WHERE id = 'ASSET-05' AND current_slot_id IS NULL;")
    cur.execute("SELECT id FROM users WHERE role_id = 'ROLE-USER';")
    if not cur.fetchone():
        cur.execute("""
        INSERT INTO users (id, employee_code, username, password_hash, full_name, department, role_id, status)
        VALUES ('USR-NV-202601', 'NV-202601', NULL, NULL, 'Nguyễn Văn Nghi', 'Phòng Lab AI & Robotics', 'ROLE-USER', 'ACTIVE');
        """)
    conn.commit()
    conn.close()


def test_database_tables_exist():
    """Verify all 8 tables defined in NCKH_SMART_HUB_V3 exist in database."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row["name"] for row in cur.fetchall()]
    conn.close()

    expected = [
        "roles", "users", "face_samples", "lockers", "locker_slots",
        "assets", "borrow_transactions", "system_logs"
    ]
    for tbl in expected:
        assert tbl in tables, f"Bảng {tbl} chưa được tạo trong cơ sở dữ liệu V3!"


def test_seed_data_loaded():
    """Verify initial seed data is populated matching IoT & Hardware requirements."""
    lockers = AssetService.get_all_lockers()
    assert len(lockers) >= 3, "Dữ liệu trạm tủ đồ mẫu (lockers) chưa được nạp!"

    assets = AssetService.get_all_assets()
    assert len(assets) >= 5, "Thiết bị mẫu (assets) chưa được nạp!"
    assert all(a.get("slot_number") is not None for a in assets), "Thiết bị chưa được gán vào ngăn tủ (slot)!"

    users = UserService.get_all_users()
    assert len(users) >= 4, "Tài khoản mẫu (Admins & Users) chưa được nạp!"
    assert all(u.get("department") is not None for u in users), "Thông tin phòng ban nhân viên bị thiếu!"


def test_admin_credentials_authentication():
    """Verify dual-auth credentials check for Admin and Sub-Admin."""
    # 1. Trưởng phòng
    admin_auth = UserService.verify_credentials("admin", "admin123")
    assert admin_auth["role_code"] == "ADMIN"
    assert admin_auth["full_name"] == "Trưởng Phòng Quản Trị"

    # 2. Phó phòng
    subadmin_auth = UserService.verify_credentials("subadmin", "subadmin123")
    assert subadmin_auth["role_code"] == "SUB_ADMIN"

    # 3. Wrong password
    with pytest.raises(ValueError, match="Mật khẩu không chính xác"):
        UserService.verify_credentials("admin", "wrong_password")

    # 4. Unknown user
    with pytest.raises(ValueError, match="không tồn tại"):
        UserService.verify_credentials("non_existent_user", "123456")

    # 5. Check login history recorded in system_logs
    history = UserService.get_login_history(limit=10)
    assert len(history) >= 2, "Chưa ghi nhận lịch sử đăng nhập vào system_logs!"


def test_smart_locker_and_slots_hardware():
    """Verify Smart Lockers and hardware slots (GPIO / Relay Door)."""
    code = f"HUB-T{uuid.uuid4().hex[:4].upper()}"
    new_locker = AssetService.create_locker(locker_code=code, location="Phòng Thí Nghiệm AI Tầng 4", total_slots=4)
    assert new_locker["id"] is not None

    # Verify slots were auto-created
    slots = AssetService.get_slots_by_locker(new_locker["id"])
    assert len(slots) == 4, "Các ngăn tủ vật lý (slots) chưa được tự động tạo!"

    # Test Relay door trigger
    first_slot = slots[0]
    door_res = AssetService.toggle_slot_door(first_slot["id"], is_open=True)
    assert door_res["is_door_open"] is True

    # Check DOOR_OPEN log in system_logs
    logs = SystemLogService.get_logs(limit=10, log_type="DOOR_OPEN")
    assert any(l["details"].get("slot_id") == first_slot["id"] for l in logs), "Thiếu log DOOR_OPEN trong system_logs!"


def test_borrow_and_return_with_slots():
    """Test full cycle: Borrow asset -> door opens -> Return asset into slot -> door opens & slot in use."""
    users = UserService.get_all_users()
    test_user = next(u for u in users if u["status"] == "ACTIVE" and u["role_code"] == "USER")
    user_id = test_user["id"]

    # Pick an available asset
    avail_assets = AssetService.get_all_assets(status="AVAILABLE")
    assert len(avail_assets) > 0, "Không có thiết bị rảnh để test!"
    test_asset = avail_assets[0]
    asset_id = test_asset["id"]
    orig_slot_num = test_asset["slot_number"]

    # 1. Borrow Asset
    borrow_res = AssetService.borrow_device(user_id=user_id, asset_id=asset_id, duration_hours=12)
    assert borrow_res["transaction_id"] is not None
    trx_id = borrow_res["transaction_id"]
    assert borrow_res["slot_number"] == orig_slot_num

    # Verify Asset is now BORROWED and unlinked from slot
    asset_after_borrow = AssetService.get_asset_by_id(asset_id)
    assert asset_after_borrow["status"] == "BORROWED"
    assert asset_after_borrow["current_slot_id"] is None

    # Verify user's active borrows
    active_borrows = AssetService.get_user_active_borrows(user_id)
    assert any(b["transaction_id"] == trx_id for b in active_borrows)

    # 2. Try to borrow the same asset again -> Should raise ValueError
    with pytest.raises(ValueError, match="không thể mượn"):
        AssetService.borrow_device(user_id=user_id, asset_id=asset_id)

    # 3. Return Asset
    return_res = AssetService.return_device(transaction_id=trx_id, admin_id=user_id)
    assert return_res["status"] == "RETURNED"
    assert return_res["slot_number"] is not None

    # Verify Asset is back to AVAILABLE and has a slot assigned
    asset_after_return = AssetService.get_asset_by_id(asset_id)
    assert asset_after_return["status"] == "AVAILABLE"
    assert asset_after_return["current_slot_id"] is not None

    # Verify DOOR_OPEN recorded
    logs = SystemLogService.get_logs(limit=20, log_type="DOOR_OPEN")
    assert len(logs) >= 2, "Thiếu sự kiện DOOR_OPEN cho chu trình mượn và trả!"


def test_locked_user_cannot_borrow():
    """Verify that a locked employee account cannot borrow equipment."""
    emp_code = f"NV-LOCK-{uuid.uuid4().hex[:6].upper()}"
    new_user = UserService.create_user(emp_code, "Người Dùng Test Lock", role_code="USER", department="IT")
    user_id = new_user["id"]

    # Lock the user
    lock_res = UserService.toggle_user_lock(user_id)
    assert lock_res["status"] == "LOCKED"

    # Try to borrow
    avail_assets = AssetService.get_all_assets(status="AVAILABLE")
    asset_id = avail_assets[0]["id"]

    with pytest.raises(ValueError, match="KHÓA"):
        AssetService.borrow_device(user_id=user_id, asset_id=asset_id)


def test_permanent_admins_are_fixed_and_protected():
    """Verify ADMIN-01 and ADMIN-02 cannot be deleted or locked, and are fixed in DB."""
    from src.data.database import ensure_permanent_admins

    users = UserService.get_all_users()
    admin_user = next(u for u in users if u["employee_code"] == "ADMIN-01")
    subadmin_user = next(u for u in users if u["employee_code"] == "ADMIN-02")

    # 1. Try deleting ADMIN-01 -> Must raise ValueError
    with pytest.raises(ValueError, match="Không thể xóa tài khoản Quản trị viên cố định"):
        UserService.delete_user(admin_user["id"])

    # 2. Try deleting ADMIN-02 -> Must raise ValueError
    with pytest.raises(ValueError, match="Không thể xóa tài khoản Quản trị viên cố định"):
        UserService.delete_user(subadmin_user["id"])

    # 3. Try locking ADMIN-01 -> Must raise ValueError
    with pytest.raises(ValueError, match="Không thể khóa tài khoản Quản trị viên cố định"):
        UserService.toggle_user_lock(admin_user["id"])

    # 4. Try locking ADMIN-02 -> Must raise ValueError
    with pytest.raises(ValueError, match="Không thể khóa tài khoản Quản trị viên cố định"):
        UserService.toggle_user_lock(subadmin_user["id"])

    # 5. Verify ensure_permanent_admins keeps credentials active & valid
    ensure_permanent_admins()
    auth1 = UserService.verify_credentials("admin", "admin123")
    assert auth1["role_code"] == "ADMIN"
    assert auth1["employee_code"] == "ADMIN-01"

    auth2 = UserService.verify_credentials("subadmin", "subadmin123")
    assert auth2["role_code"] == "SUB_ADMIN"
    assert auth2["employee_code"] == "ADMIN-02"

