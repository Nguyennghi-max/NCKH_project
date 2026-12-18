"""Reset and Purge all data from NCKH SMART HUB.
Leaves ONLY the login credentials and PINs of:
- Admin (Trưởng phòng): ADMIN-01 / username: 'admin' / PIN: 'admin123'
- Deputy (Phó phòng): ADMIN-02 / username: 'subadmin' / PIN: 'subadmin123'

Clears:
- All employee accounts (NV-202601, NV-202602, etc.)
- All face photos and crop files in data/avatars
- All FaceID embeddings in face_samples
- All faces in data/faces_db.json
- All borrow/return transactions in borrow_transactions
- All system logs and audit history in system_logs
- Resets all assets and locker slots to fresh default state
"""
import os
import sys
import glob
import json
import sqlite3
import hashlib

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def hash_password(password: str) -> str:
    salt = "nckh_smart_hub_salt_2026"
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()


def reset_all_data():
    print("=" * 65)
    print("   LÀM SẠCH TOÀN BỘ HỆ THỐNG - CHỈ GIỮ LẠI ADMIN & PHÓ PHÒNG")
    print("=" * 65)

    # 1. Clear data/avatars
    avatars_dir = os.path.join(BASE_DIR, "data", "avatars")
    os.makedirs(avatars_dir, exist_ok=True)
    deleted_images = 0
    for f in glob.glob(os.path.join(avatars_dir, "*")):
        if os.path.isfile(f):
            os.remove(f)
            deleted_images += 1
    print(f"[*] 1. Đã xóa {deleted_images} tệp ảnh trong thư mục: {avatars_dir}")

    # 2. Reset faces_db.json
    faces_json_path = os.path.join(BASE_DIR, "data", "faces_db.json")
    with open(faces_json_path, "w", encoding="utf-8") as f:
        json.dump({"users": []}, f, indent=2, ensure_ascii=False)
    print(f"[*] 2. Đã làm sạch tệp JSON khuôn mặt: {faces_json_path}")

    # 3. Clean smart_hub_v3.db
    db_path = os.path.join(BASE_DIR, "data", "smart_hub_v3.db")
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        # Delete all face samples
        cur.execute("DELETE FROM face_samples;")
        print("[*] 3. Đã xóa toàn bộ bản ghi FaceID trong 'face_samples'.")

        # Delete all borrow transactions
        cur.execute("DELETE FROM borrow_transactions;")
        print("[*] 4. Đã xóa toàn bộ lịch sử mượn trả trong 'borrow_transactions'.")

        # Delete all users EXCEPT Trưởng phòng (ADMIN-01) and Phó phòng (ADMIN-02)
        cur.execute("""
        DELETE FROM users
        WHERE id NOT IN ('USR-ADMIN-01', 'USR-SUBADMIN-01')
          AND employee_code NOT IN ('ADMIN-01', 'ADMIN-02');
        """)
        print("[*] 5. Đã xóa toàn bộ tài khoản nhân viên. Chỉ giữ lại Trưởng phòng và Phó phòng.")

        # Ensure Admin & Phó phòng credentials & PINs are active
        admin_pass = hash_password("admin123")
        subadmin_pass = hash_password("subadmin123")

        cur.execute("""
        UPDATE users
        SET username = 'admin', password_hash = ?, employee_code = 'ADMIN-01',
            full_name = 'Trưởng Phòng Quản Trị', department = 'Ban Giám Đốc',
            role_id = 'ROLE-ADMIN', status = 'ACTIVE'
        WHERE id = 'USR-ADMIN-01' OR employee_code = 'ADMIN-01';
        """, (admin_pass,))

        cur.execute("""
        UPDATE users
        SET username = 'subadmin', password_hash = ?, employee_code = 'ADMIN-02',
            full_name = 'Phó Phòng Quản Trị', department = 'Phòng Điều Hành Thiết Bị',
            role_id = 'ROLE-SUB-ADMIN', status = 'ACTIVE'
        WHERE id = 'USR-SUBADMIN-01' OR employee_code = 'ADMIN-02';
        """, (subadmin_pass,))

        # Delete all system logs and record 1 clean system initialization log
        cur.execute("DELETE FROM system_logs;")
        cur.execute("""
        INSERT INTO system_logs (log_type, user_id, locker_id, details)
        VALUES ('ADMIN_ACTION', 'USR-ADMIN-01', 'HUB-A01', ?);
        """, (json.dumps({
            "action": "SYSTEM_PURGE",
            "message": "Đã làm sạch toàn bộ dữ liệu hệ thống. Chỉ giữ lại tài khoản đăng nhập và mã PIN của Trưởng phòng (admin/admin123) và Phó phòng (subadmin/subadmin123)."
        }, ensure_ascii=False),))
        print("[*] 6. Đã xóa toàn bộ nhật ký hệ thống cũ và ghi nhận phiên làm sạch.")

        # Reset assets and locker slots to clean initial state
        cur.execute("UPDATE assets SET status = 'AVAILABLE';")
        cur.execute("UPDATE assets SET current_slot_id = 'SLOT-A01-01' WHERE id = 'ASSET-01';")
        cur.execute("UPDATE assets SET current_slot_id = 'SLOT-A01-02' WHERE id = 'ASSET-02';")
        cur.execute("UPDATE assets SET current_slot_id = 'SLOT-B02-01' WHERE id = 'ASSET-03';")
        cur.execute("UPDATE assets SET current_slot_id = 'SLOT-C03-01' WHERE id = 'ASSET-04';")
        cur.execute("UPDATE assets SET current_slot_id = 'SLOT-A01-03' WHERE id = 'ASSET-05';")

        cur.execute("UPDATE locker_slots SET is_door_open = 0, status = 'AVAILABLE';")
        cur.execute("UPDATE locker_slots SET status = 'IN_USE' WHERE id IN ('SLOT-A01-01', 'SLOT-A01-02', 'SLOT-A01-03', 'SLOT-B02-01', 'SLOT-C03-01');")
        print("[*] 7. Đã đặt lại trạng thái toàn bộ thiết bị và ngăn tủ đồ về mặc định sẵn sàng.")

        conn.commit()

        # Display remaining users
        print("\n--- DANH SÁCH TÀI KHOẢN DUY NHẤT CÒN LẠI TRONG HỆ THỐNG ---")
        cur.execute("SELECT id, employee_code, username, full_name, role_id, status FROM users;")
        for u in cur.fetchall():
            print(f"  • Mã NV: {u[1]} | Username: {u[2]} | Họ tên: {u[3]} | Vai trò: {u[4]} | Trạng thái: {u[5]}")

        conn.close()

    # 4. Clean legacy asset_management.db if exists
    legacy_db = os.path.join(BASE_DIR, "data", "asset_management.db")
    if os.path.exists(legacy_db):
        try:
            conn2 = sqlite3.connect(legacy_db)
            cur2 = conn2.cursor()
            cur2.execute("DELETE FROM face_samples;")
            cur2.execute("DELETE FROM borrow_transactions;")
            cur2.execute("DELETE FROM recognition_events;")
            cur2.execute("DELETE FROM login_history;")
            cur2.execute("DELETE FROM audit_logs;")
            cur2.execute("DELETE FROM users WHERE employee_code NOT IN ('ADMIN-01', 'ADMIN-02');")
            conn2.commit()
            conn2.close()
            print("[*] 8. Đã làm sạch cơ sở dữ liệu phụ asset_management.db.")
        except Exception as e:
            pass

    print("=" * 65)
    print("  HOÀN TẤT THÀNH CÔNG!")
    print("  Thông tin đăng nhập duy nhất hiện tại:")
    print("  1. Trưởng phòng: Mã: ADMIN-01 | Tài khoản: admin    | Mã PIN: admin123")
    print("  2. Phó phòng:    Mã: ADMIN-02 | Tài khoản: subadmin | Mã PIN: subadmin123")
    print("=" * 65)


if __name__ == "__main__":
    reset_all_data()
