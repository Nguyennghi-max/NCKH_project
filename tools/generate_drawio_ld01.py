"""Generate a multi-page native Draw.io (.drawio) file for Nghị's Face Recognition & Auth diagrams.

Produces 5 tabs inside a single .drawio file ready to open in Draw.io Desktop or https://app.diagrams.net/:
  1. KT-01 (Kiến trúc Nhận diện)
  2. LD-01 (Xác thực & Phân quyền)
  3. LD-01A (Đăng ký khuôn mặt)
  4. LD-01B (Quản trị tài khoản & Quyền)
  5. LD-07 (Phối hợp Quyền Quản đốc)

Usage:
    python tools/generate_drawio_ld01.py
"""
from __future__ import annotations

from pathlib import Path
import xml.etree.ElementTree as ET


STYLES: dict[str, str] = {
    "title": (
        "rounded=1;whiteSpace=wrap;html=1;fillColor=#1b365d;strokeColor=#0f223d;"
        "fontColor=#ffffff;fontSize=14;fontStyle=1;align=left;spacingLeft=16;"
    ),
    "meta": (
        "rounded=1;whiteSpace=wrap;html=1;fillColor=#f5f7fa;strokeColor=#cbd5e1;"
        "fontColor=#1e293b;fontSize=11;align=left;spacingLeft=12;verticalAlign=middle;"
    ),
    "start": (
        "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#d5e8d4;"
        "strokeColor=#82b366;fontColor=#1b4332;fontSize=12;fontStyle=1;"
    ),
    "end_ok": (
        "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#d5e8d4;"
        "strokeColor=#82b366;fontColor=#1b4332;fontSize=12;fontStyle=1;"
    ),
    "end_err": (
        "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#f8cecc;"
        "strokeColor=#b85450;fontColor=#7f1d1d;fontSize=12;fontStyle=1;"
    ),
    "end_warn": (
        "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#ffe6cc;"
        "strokeColor=#d79b00;fontColor=#7c2d12;fontSize=12;fontStyle=1;"
    ),
    "action": (
        "rounded=0;whiteSpace=wrap;html=1;fillColor=#dae8fc;"
        "strokeColor=#6c8ebf;fontColor=#0f172a;fontSize=12;"
    ),
    "error_action": (
        "rounded=0;whiteSpace=wrap;html=1;fillColor=#fde8e8;"
        "strokeColor=#c81e1e;fontColor=#7f1d1d;fontSize=12;"
    ),
    "decision": (
        "rhombus;whiteSpace=wrap;html=1;fillColor=#fff2cc;"
        "strokeColor=#d6b656;fontColor=#1e293b;fontSize=11;fontStyle=1;"
    ),
    "subproc": (
        "shape=process;whiteSpace=wrap;html=1;backgroundOutline=1;fillColor=#e1d5e7;"
        "strokeColor=#9673a6;fontColor=#3b0764;fontSize=12;fontStyle=1;"
    ),
    "db": (
        "shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=12;"
        "fillColor=#f1f5f9;strokeColor=#475569;fontColor=#0f172a;fontSize=12;fontStyle=1;"
    ),
    "hw": (
        "rounded=1;whiteSpace=wrap;html=1;fillColor=#fff7ed;"
        "strokeColor=#ea580c;fontColor=#7c2d12;fontSize=12;fontStyle=1;"
    ),
    "group": (
        "rounded=1;whiteSpace=wrap;html=1;dashed=1;dashPattern=6 4;"
        "fillColor=#f8fafc;strokeColor=#94a3b8;fontColor=#334155;"
        "fontSize=12;fontStyle=1;verticalAlign=top;align=left;spacingLeft=10;spacingTop=8;"
    ),
    "note": (
        "shape=note;whiteSpace=wrap;html=1;backgroundOutline=1;size=14;"
        "fillColor=#fefce8;strokeColor=#ca8a04;fontColor=#422006;"
        "fontSize=11;align=left;spacingLeft=10;spacingRight=8;"
    ),
}

BASE_EDGE_STYLE = (
    "edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;"
    "html=1;strokeWidth=1.6;strokeColor=#334155;fontSize=11;fontStyle=1;"
    "labelBackgroundColor=#ffffff;"
)


class DrawioPage:
    """Builder for one Draw.io diagram page (<diagram>)."""

    def __init__(self, page_id: str, name: str, width: int = 1600, height: int = 2000):
        self.page_id = page_id
        self.name = name
        self.width = width
        self.height = height
        self._edge_counter = 1
        self.diagram = ET.Element("diagram", {"id": page_id, "name": name})
        self.model = ET.SubElement(
            self.diagram,
            "mxGraphModel",
            {
                "dx": "1200",
                "dy": "800",
                "grid": "1",
                "gridSize": "10",
                "guides": "1",
                "tooltips": "1",
                "connect": "1",
                "arrows": "1",
                "fold": "1",
                "page": "1",
                "pageScale": "1",
                "pageWidth": str(width),
                "pageHeight": str(height),
                "math": "0",
                "shadow": "0",
            },
        )
        self.root = ET.SubElement(self.model, "root")
        ET.SubElement(self.root, "mxCell", {"id": "0"})
        ET.SubElement(self.root, "mxCell", {"id": "1", "parent": "0"})

    def add_header(self, code: str, title: str, meta_line: str, width: int = 1360) -> None:
        self.add_box("hdr_title", f"{code} — {title}", 40, 20, width, 42, "title")
        self.add_box("hdr_meta", meta_line, 40, 66, width, 34, "meta")

    def add_box(
        self,
        cell_id: str,
        label: str,
        x: int,
        y: int,
        w: int,
        h: int,
        kind: str = "action",
        parent: str = "1",
        style_override: str = "",
    ) -> str:
        style = STYLES[kind] + style_override
        cell = ET.SubElement(
            self.root,
            "mxCell",
            {
                "id": cell_id,
                "value": label,
                "style": style,
                "vertex": "1",
                "parent": parent,
            },
        )
        ET.SubElement(
            cell,
            "mxGeometry",
            {
                "x": str(x),
                "y": str(y),
                "width": str(w),
                "height": str(h),
                "as": "geometry",
            },
        )
        return cell_id

    def add_edge(
        self,
        source: str,
        target: str,
        label: str = "",
        extra_style: str = "",
        waypoints: list[tuple[int, int]] | None = None,
    ) -> str:
        edge_id = f"e_{self.page_id}_{self._edge_counter}"
        self._edge_counter += 1
        cell = ET.SubElement(
            self.root,
            "mxCell",
            {
                "id": edge_id,
                "value": label,
                "style": BASE_EDGE_STYLE + extra_style,
                "edge": "1",
                "parent": "1",
                "source": source,
                "target": target,
            },
        )
        geom = ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
        if waypoints:
            arr = ET.SubElement(geom, "Array", {"as": "points"})
            for px, py in waypoints:
                ET.SubElement(arr, "mxPoint", {"x": str(px), "y": str(py)})
        return edge_id


def build_kt01() -> DrawioPage:
    p = DrawioPage("kt01", "KT-01 Kien truc Nhan dien", width=1550, height=900)
    p.add_header(
        "KT-01 (Trích phân hệ của Nghị)",
        "Kiến trúc Nhận diện Khuôn mặt, Xác thực & Phân quyền — Tủ xoay Vertical Carousel",
        "Phiên bản: R0 | Chủ sở hữu: Nghị | Phạm vi: Camera 1 ↔ FaceEngine ↔ UserService ↔ CSDL ↔ LD-00 & LD-07",
        width=1440,
    )

    # Groups (columns)
    p.add_box("g_ext", "1. Người dùng & Phần cứng", 40, 125, 250, 520, "group")
    p.add_box("g_app", "2. Ứng dụng Kiosk / Pi (Chưa chốt phần cứng cuối)", 330, 125, 290, 520, "group")
    p.add_box("g_ai", "3. Phân hệ Nhận diện (Phạm vi của Nghị)", 660, 125, 310, 520, "group")
    p.add_box("g_db", "4. Cơ sở dữ liệu & Audit", 1010, 125, 210, 520, "group")
    p.add_box("g_link", "5. Liên kết Lưu đồ hệ thống", 1260, 125, 220, 520, "group")

    # Nodes
    p.add_box("u", "Người dùng\n(Nhân viên / Quản đốc)", 65, 200, 200, 75, "start")
    p.add_box("cam1", "Camera 1 (Nhận diện mặt)\nUSB/CSI — Chưa xác minh cuối", 65, 420, 200, 85, "hw")

    p.add_box("ui", "Giao diện Kiosk / Web Admin\n(index.html, industrial_kiosk.html)", 355, 195, 240, 80, "action")
    p.add_box("api", "FastAPI Auth & Face API\n(src/server/app.py)", 355, 330, 240, 80, "action")
    p.add_box("cammgr", "CameraManager\n(MJPEG Stream & Snapshot)", 355, 465, 240, 80, "action")

    p.add_box("us", "UserService\n(Xác thực, Phân quyền, Đăng ký,\nKhóa tài khoản, Cache Pool 1.5s)", 685, 260, 260, 100, "subproc")
    p.add_box("fe", "FaceEngine\n(YuNet Detector conf>=0.6 +\nSFace 128D Cosine>=0.363)", 685, 455, 260, 100, "subproc")

    p.add_box("db", "CSDL (SQLite / PostgreSQL)\n• users & roles\n• face_samples (128D)\n• system_logs (Audit)", 1030, 315, 170, 150, "db")

    p.add_box("ld00", "LD-00: Luồng vận hành tổng thể\n(Mượn LD-02 / Trả LD-03)", 1280, 210, 180, 95, "subproc")
    p.add_box("ld07", "LD-07: Xử lý sai lệch\n& Quản đốc xác minh\n(Phương án A - CHỜ XÁC MINH)", 1280, 415, 180, 110, "end_warn")

    p.add_box(
        "note_kt",
        "Lưu ý phạm vi:\n"
        "• Camera 1 (Nghị): Nhận diện khuôn mặt, xác thực & phân quyền (LD-01).\n"
        "• Camera 2 (Vũ): Chụp ảnh đối soát vật tư trước/sau khi mở cửa khay (LD-02/03/04/06).",
        40,
        670,
        1440,
        75,
        "note",
    )

    # Edges
    p.add_edge("u", "ui", "Thao tác màn hình")
    p.add_edge("u", "cam1", "Đứng trước Camera 1")
    p.add_edge("cam1", "cammgr", "Khung hình BGR")
    p.add_edge("ui", "api", "HTTP/JSON")
    p.add_edge("cammgr", "api", "Frame / Snapshot")
    p.add_edge("cammgr", "fe", "Ảnh khuôn mặt")
    p.add_edge("api", "us", "Gọi nghiệp vụ")
    p.add_edge("us", "fe", "Detect + Embed + Match")
    p.add_edge("us", "db", "Đọc/Ghi hồ sơ & log")
    p.add_edge("us", "ld00", "AUTH_OK (Nhân viên / Quản đốc)", waypoints=[(975, 290), (975, 165), (1370, 165)])
    p.add_edge("us", "ld07", "AUTH_OK_SUPERVISOR", waypoints=[(975, 340), (975, 600), (1370, 600)])

    return p


def build_ld01() -> DrawioPage:
    p = DrawioPage("ld01", "LD-01 Xac thuc & Phan quyen", width=1550, height=2050)
    p.add_header(
        "LD-01",
        "Lưu đồ Xác thực & Phân quyền qua Camera 1 (Bản nháp R0)",
        "Chủ sở hữu: Nghị | Ưu tiên: 2 | Đầu vào: Yêu cầu từ LD-00/LD-07, Camera 1, CSDL | Đầu ra: AUTH_OK_EMPLOYEE / AUTH_OK_SUPERVISOR / AUTH_DENIED / TIMEOUT / CAMERA_ERROR",
        width=1440,
    )

    # Main vertical trunk (x center = 640)
    p.add_box("s", "BẮT ĐẦU LD-01\n(Nhận yêu cầu từ LD-00 hoặc LD-07)", 490, 120, 300, 58, "start")
    p.add_box("a1", "Ứng dụng: Kiểm tra kết nối Camera 1\nvà nạp tập mẫu khuôn mặt từ CSDL", 490, 210, 300, 60, "action")
    p.add_box("d1", "[N1] Camera 1 và\nCSDL sẵn sàng?", 535, 305, 210, 95, "decision")

    # Right branch from D1
    p.add_box("e1", "Ứng dụng: Ghi log AUTH_ERROR\nvà báo lỗi phần cứng", 920, 322, 240, 60, "error_action")
    p.add_box("end_err", "KẾT THÚC: AUTH_CAMERA_ERROR\n(Trả về LD-00 - Chưa sẵn sàng)", 1200, 320, 260, 64, "end_err")

    # Continue trunk
    p.add_box("a2", "Ứng dụng: Bắt đầu đếm T_auth (TBD)\nvà kích hoạt chụp ảnh từ Camera 1", 490, 440, 300, 60, "action")
    p.add_box("a3", "FaceEngine: Chạy YuNet phát hiện\nkhuôn mặt (conf >= 0.6)", 490, 535, 300, 60, "action")
    p.add_box("d2", "[N2] Phát hiện đúng\n1 khuôn mặt hợp lệ?", 530, 630, 220, 95, "decision")

    # Left retry / timeout branch from D2
    p.add_box("d3", "[N3] Hết T_auth hoặc\nvượt N_retry (TBD)?", 130, 630, 210, 95, "decision")
    p.add_box("a4", "Ứng dụng: Nhắc người dùng\nnhìn thẳng Camera 1 & thử lại", 115, 515, 240, 60, "action")
    p.add_box("e2", "Ứng dụng: Ghi log AUTH_TIMEOUT\n(Không coi là sai danh tính)", 115, 775, 240, 60, "error_action")
    p.add_box("end_to", "KẾT THÚC: AUTH_TIMEOUT\n(Quay về màn hình chờ)", 115, 875, 240, 58, "end_warn")

    # Continue trunk
    p.add_box("a5", "FaceEngine: Căn chỉnh 5 điểm mốc\nvà trích xuất vector SFace 128D", 490, 765, 300, 60, "action")
    p.add_box("a6", "UserService: So khớp Cosine với CSDL\n(ngưỡng >= 0.363 - cần hiệu chỉnh)", 490, 860, 300, 60, "action")
    p.add_box("d4", "[N4] Có hồ sơ khớp\nđạt ngưỡng?", 535, 955, 210, 95, "decision")

    # Right branch from D4 (UNKNOWN)
    p.add_box("a7", "Ứng dụng: Ghi log UNKNOWN_FACE\nvà thông báo chưa nhận diện được", 890, 972, 250, 60, "error_action")
    p.add_box("d5", "[N5] Chọn đăng ký mặt,\nthử lại hay hủy?", 910, 1080, 210, 95, "decision")
    p.add_box("sub_1a", "Quy trình con LD-01A\nĐăng ký khuôn mặt", 1220, 1097, 230, 62, "subproc")
    p.add_box("end_unk", "KẾT THÚC: AUTH_DENIED\n(Khuôn mặt chưa đăng ký)", 895, 1225, 240, 58, "end_err")

    # Continue trunk
    p.add_box("a8", "UserService: Truy vấn trạng thái\ntài khoản (status) & vai trò (role_code)", 490, 1095, 300, 60, "action")
    p.add_box("d6", "[N6] Tài khoản đang\nACTIVE?", 535, 1190, 210, 95, "decision")

    # Left branch from D6 (LOCKED)
    p.add_box("e3", "Ứng dụng: Ghi log AUTH_LOCKED\nvà từ chối truy cập", 115, 1207, 240, 60, "error_action")
    p.add_box("end_lock", "KẾT THÚC: AUTH_DENIED\n(Tài khoản bị khóa / thu hồi quyền)", 105, 1315, 260, 60, "end_err")

    # Continue trunk
    p.add_box("a9", "UserService: Ghi nhật ký đăng nhập\nvào system_logs (kèm điểm khớp)", 490, 1325, 300, 60, "action")
    p.add_box("d7", "[N7] Phân quyền theo\nrole_code & ngữ cảnh?", 525, 1420, 230, 100, "decision")

    # Left from D7 (Employee -> LD-00)
    p.add_box("end_emp", "KẾT THÚC: AUTH_OK_EMPLOYEE\n-> Chuyển LD-00 (Mượn LD-02 / Trả LD-03)", 85, 1440, 290, 64, "end_ok")

    # Right from D7 (Employee blocked on LD-07)
    p.add_box("e4", "Ứng dụng: Báo thiếu quyền Quản đốc\nvà ghi log PERMISSION_DENIED", 890, 1440, 250, 60, "error_action")
    p.add_box("end_noperm", "KẾT THÚC: AUTH_DENIED\n(Thiếu quyền Quản đốc)", 1200, 1440, 250, 60, "end_err")

    # Down from D7 (Supervisor / Admin)
    p.add_box("d8", "[N8] Ngữ cảnh là xác minh\nsai lệch từ LD-07?", 525, 1570, 230, 95, "decision")
    p.add_box("end_ld07", "KẾT THÚC: AUTH_OK_SUPERVISOR\n-> Trả quyền xác minh về LD-07", 920, 1587, 290, 62, "end_ok")

    p.add_box("d9", "[N9] Quản đốc chọn\nthao tác nào?", 535, 1710, 210, 95, "decision")
    p.add_box("sub_1b", "Quy trình con LD-01B\nQuản trị tài khoản & phân quyền", 515, 1850, 250, 62, "subproc")
    p.add_box("end_adm", "KẾT THÚC: Hoàn tất phiên Quản trị\n-> Quay về LD-00", 495, 1950, 290, 58, "end_ok")

    # Edges
    p.add_edge("s", "a1")
    p.add_edge("a1", "d1")
    p.add_edge("d1", "e1", "Không")
    p.add_edge("e1", "end_err")
    p.add_edge("d1", "a2", "Có")
    p.add_edge("a2", "a3")
    p.add_edge("a3", "d2")

    p.add_edge("d2", "d3", "Không (0 hoặc >1 mặt)")
    p.add_edge("d3", "a4", "Chưa hết")
    p.add_edge("a4", "a3", waypoints=[(235, 480), (430, 480), (430, 565)])
    p.add_edge("d3", "e2", "Đã hết")
    p.add_edge("e2", "end_to")

    p.add_edge("d2", "a5", "Có (1 mặt)")
    p.add_edge("a5", "a6")
    p.add_edge("a6", "d4")

    p.add_edge("d4", "a7", "Không khớp")
    p.add_edge("a7", "d5")
    p.add_edge("d5", "sub_1a", "Đăng ký mặt")
    p.add_edge("sub_1a", "a2", "Quay lại xác thực", waypoints=[(1490, 1128), (1490, 470)])
    p.add_edge("d5", "end_unk", "Hủy")
    p.add_edge("d5", "a2", "Thử lại", waypoints=[(835, 1128), (835, 470)])

    p.add_edge("d4", "a8", "Khớp user_id")
    p.add_edge("a8", "d6")
    p.add_edge("d6", "e3", "Không (LOCKED)")
    p.add_edge("e3", "end_lock")
    p.add_edge("d6", "a9", "Có (ACTIVE)")
    p.add_edge("a9", "d7")

    p.add_edge("d7", "end_emp", "EMPLOYEE (từ LD-00)")
    p.add_edge("d7", "e4", "EMPLOYEE (từ LD-07)")
    p.add_edge("e4", "end_noperm")
    p.add_edge("d7", "d8", "ADMIN / SUB_ADMIN")

    p.add_edge("d8", "end_ld07", "Có (CHỜ XÁC MINH)")
    p.add_edge("d8", "d9", "Không (Phiên LD-00)")
    p.add_edge("d9", "end_emp", "Mượn / Trả vật tư", waypoints=[(230, 1757)])
    p.add_edge("d9", "sub_1b", "Quản trị tài khoản")
    p.add_edge("sub_1b", "end_adm")

    return p


def build_ld01a() -> DrawioPage:
    p = DrawioPage("ld01a", "LD-01A Dang ky khuon mat", width=1350, height=1300)
    p.add_header(
        "LD-01A",
        "Quy trình con: Đăng ký khuôn mặt (Tách riêng khỏi quản trị tài khoản theo Chặng 2)",
        "Chủ sở hữu: Nghị | Phiên bản: R0 | Gọi từ: LD-01 hoặc LD-01B | Đầu ra: Mẫu embedding 128D lưu vào face_samples hoặc Hủy/Từ chối",
        width=1240,
    )

    p.add_box("s", "BẮT ĐẦU LD-01A: Đăng ký khuôn mặt", 490, 125, 290, 54, "start")
    p.add_box("d1", "[A1] Chế độ đăng ký?\n(Chưa xác minh chính sách cuối)", 515, 215, 240, 95, "decision")

    p.add_box("a1", "Quản đốc: Chọn tài khoản (user_id)\ncó sẵn trên giao diện", 220, 355, 260, 62, "action")
    p.add_box("a2", "Người dùng: Nhập mã nhân viên\nvà họ tên (nếu cho phép tự đăng ký)", 790, 355, 260, 62, "action")

    p.add_box("a3", "Ứng dụng: Mở Camera 1 chụp trực tiếp\nhoặc nhận ảnh chân dung trực diện tải lên", 480, 465, 310, 62, "action")
    p.add_box("a4", "FaceEngine: Kiểm tra chất lượng ảnh\nvà chạy YuNet phát hiện khuôn mặt", 480, 565, 310, 62, "action")
    p.add_box("d2", "[A2] Ảnh hợp lệ?\n(Đúng 1 mặt, đủ nét, conf>=0.6)", 515, 665, 240, 95, "decision")

    # Right branch: invalid photo
    p.add_box("a5", "Ứng dụng: Thông báo lỗi cụ thể\n(0 mặt / nhiều mặt / ảnh mờ)", 875, 682, 260, 60, "error_action")
    p.add_box("d3", "[A3] Người dùng muốn\nchụp / tải ảnh lại?", 900, 790, 210, 90, "decision")
    p.add_box("end_cancel", "KẾT THÚC LD-01A\nHủy đăng ký", 885, 930, 240, 56, "end_warn")

    # Continue trunk
    p.add_box("a6", "FaceEngine: Căn chỉnh ảnh cắt (crop)\nvà trích xuất vector SFace 128D", 480, 800, 310, 62, "action")
    p.add_box("a7", "UserService: Kiểm tra trùng khuôn mặt\nvới các hồ sơ khác (Đề xuất)", 480, 900, 310, 62, "action")
    p.add_box("d4", "[A4] Khuôn mặt đã gắn\nvới tài khoản khác?", 525, 1000, 220, 95, "decision")

    # Left branch: duplicate
    p.add_box("e1", "Ứng dụng: Cảnh báo trùng danh tính\nvà từ chối ghi đè trái phép", 120, 1017, 260, 60, "error_action")
    p.add_box("end_dup", "KẾT THÚC LD-01A\nTừ chối do trùng khuôn mặt", 120, 1135, 260, 56, "end_err")

    # Success
    p.add_box("a8", "UserService: Lưu embedding 128D vào face_samples,\nlưu avatar & làm mới Face Pool Cache", 460, 1130, 350, 62, "action")
    p.add_box("a9", "SystemLogService: Ghi log ENROLL_FACE\nvào system_logs", 480, 1220, 310, 54, "action")
    p.add_box("end_ok", "KẾT THÚC LD-01A: Đăng ký thành công\n-> Trả về LD-01 / LD-01B", 890, 1218, 290, 58, "end_ok")

    # Edges
    p.add_edge("s", "d1")
    p.add_edge("d1", "a1", "Quản đốc gán")
    p.add_edge("d1", "a2", "Tự đăng ký nhanh")
    p.add_edge("a1", "a3")
    p.add_edge("a2", "a3")
    p.add_edge("a3", "a4")
    p.add_edge("a4", "d2")

    p.add_edge("d2", "a5", "Không")
    p.add_edge("a5", "d3")
    p.add_edge("d3", "a3", "Có", waypoints=[(1185, 835), (1185, 496)])
    p.add_edge("d3", "end_cancel", "Không")

    p.add_edge("d2", "a6", "Có")
    p.add_edge("a6", "a7")
    p.add_edge("a7", "d4")
    p.add_edge("d4", "e1", "Có (Trùng)")
    p.add_edge("e1", "end_dup")
    p.add_edge("d4", "a8", "Không")
    p.add_edge("a8", "a9")
    p.add_edge("a9", "end_ok")

    return p


def build_ld01b() -> DrawioPage:
    p = DrawioPage("ld01b", "LD-01B Quan tri tai khoan", width=1350, height=1150)
    p.add_header(
        "LD-01B",
        "Quy trình con: Quản trị tài khoản & Thêm/Thu hồi quyền (Chỉ dành cho Quản đốc)",
        "Chủ sở hữu: Nghị | Phiên bản: R0 | Đầu vào: Phiên đã xác thực ADMIN/SUB_ADMIN từ LD-01 | Đầu ra: Cập nhật users/roles/face_samples & ghi ADMIN_ACTION",
        width=1240,
    )

    p.add_box("s", "BẮT ĐẦU LD-01B: Quản trị tài khoản & Phân quyền", 460, 125, 360, 54, "start")
    p.add_box("d1", "[B1] Đã xác thực quyền\nQuản đốc (ADMIN / SUB_ADMIN)?", 510, 215, 260, 95, "decision")
    p.add_box("end_deny", "KẾT THÚC LD-01B: Từ chối\n(Yêu cầu xác thực lại LD-01)", 920, 232, 260, 60, "end_err")

    p.add_box("d2", "[B2] Chọn nghiệp vụ\nquản trị tài khoản", 525, 355, 230, 95, "decision")

    # Branch 1: Create account (Left)
    p.add_box("a1", "Quản đốc: Nhập hồ sơ &\ngán vai trò (EMPLOYEE / SUB_ADMIN / ADMIN)", 90, 500, 300, 65, "action")
    p.add_box("a2", "UserService: Lưu bản ghi vào bảng users\nvới trạng thái ACTIVE", 90, 600, 300, 60, "action")
    p.add_box("d3", "[B3] Đăng ký khuôn mặt\nngay cho tài khoản?", 135, 695, 210, 90, "decision")
    p.add_box("sub_1a", "Quy trình con LD-01A\nĐăng ký khuôn mặt", 125, 825, 230, 60, "subproc")

    # Branch 2: Lock / Unlock (Center)
    p.add_box("a3", "UserService: Chuyển trạng thái user\ngiữa ACTIVE và LOCKED\n(Thu hồi / Cấp lại quyền)", 490, 540, 300, 80, "action")

    # Branch 3: Delete account (Right)
    p.add_box("d4", "[B4] Tài khoản còn vật tư\nđang mượn chưa trả?", 925, 505, 230, 95, "decision")
    p.add_box("e1", "Ứng dụng: Chặn xóa & hiển thị\ndanh sách vật tư chưa trả", 905, 645, 270, 62, "error_action")
    p.add_box("end_blk", "KẾT THÚC LD-01B\nKhông thể xóa tài khoản đang giữ vật tư", 895, 745, 290, 58, "end_warn")
    p.add_box("a4", "UserService: Xóa hồ sơ user và toàn bộ\nmẫu face_samples liên quan", 520, 730, 280, 65, "action")

    # Converge to Log & End
    p.add_box("log", "SystemLogService: Ghi ADMIN_ACTION vào system_logs\nvà làm mới bộ đệm Face Pool Cache", 460, 930, 360, 62, "action")
    p.add_box("end_ok", "KẾT THÚC LD-01B: Hoàn tất quản trị\n-> Trả về LD-01", 495, 1030, 290, 56, "end_ok")

    # Edges
    p.add_edge("s", "d1")
    p.add_edge("d1", "end_deny", "Chưa")
    p.add_edge("d1", "d2", "Đã xác thực")

    p.add_edge("d2", "a1", "Tạo tài khoản")
    p.add_edge("a1", "a2")
    p.add_edge("a2", "d3")
    p.add_edge("d3", "sub_1a", "Có")
    p.add_edge("sub_1a", "log")
    p.add_edge("d3", "log", "Để sau", waypoints=[(420, 740), (420, 961)])

    p.add_edge("d2", "a3", "Khóa / Mở khóa")
    p.add_edge("a3", "log", waypoints=[(465, 580), (465, 890), (640, 890)])

    p.add_edge("d2", "d4", "Xóa tài khoản")
    p.add_edge("d4", "e1", "Còn đang mượn")
    p.add_edge("e1", "end_blk")
    p.add_edge("d4", "a4", "Không còn", waypoints=[(660, 552)])
    p.add_edge("a4", "log")

    p.add_edge("log", "end_ok")

    return p


def build_ld07_coord() -> DrawioPage:
    p = DrawioPage("ld07", "LD-07 Phoi hop Quyen Quan doc", width=1450, height=780)
    p.add_header(
        "LD-07 (Điểm phối hợp của Nghị)",
        "Cơ chế Xác thực Quyền Quản đốc khi Hệ thống rơi vào CHỜ XÁC MINH (Phương án A)",
        "Chủ sở hữu: Cả nhóm (Nghị phụ trách phần xác thực quyền Quản đốc) | Phiên bản: R0 | Liên kết: LD-02 / LD-03 -> LD-07 <-> LD-01",
        width=1340,
    )

    p.add_box("s", "BẮT ĐẦU (Từ LD-02 / LD-03)\nPhát hiện sai lệch vật tư sau 1 lượt sửa", 60, 210, 250, 72, "end_err")
    p.add_box("hold", "Hệ thống: Dừng phiên giao dịch,\nlưu trạng thái CHỜ XÁC MINH\n(Khóa khay kế tiếp & không tự về Home)", 365, 200, 265, 92, "end_warn")
    p.add_box("call", "Gọi quy trình con LD-01\n(Ngữ cảnh = LD-07)\nYêu cầu Quản đốc xác thực Camera 1", 685, 200, 250, 92, "subproc")
    p.add_box("chk", "Kết quả trả về\ntừ LD-01?", 995, 198, 190, 96, "decision")

    p.add_box("rev", "LD-07: Quản đốc đối chiếu ảnh Camera 2\n(trước/sau), lập biên bản sai lệch\nvà chọn phương án khôi phục", 945, 375, 290, 88, "action")
    p.add_box("res", "Hệ thống: Ghi audit log kèm user_id Quản đốc\n-> Mở khóa trạng thái CHỜ XÁC MINH", 545, 383, 330, 72, "action")
    p.add_box("end_ok", "KẾT THÚC: Hệ thống trở lại sẵn sàng\n(Trả về LD-00)", 195, 388, 280, 62, "end_ok")

    p.add_box(
        "note",
        "Điểm Nghị cần chốt với Tùng & Vũ:\n"
        "1. Định dạng bản tin xác nhận quyền Quản đốc từ LD-01 trả sang LD-07 (user_id, role_code, timestamp, similarity_score).\n"
        "2. Nếu Camera 1 bị lỗi ngay lúc đang CHỜ XÁC MINH, Quản đốc có được đăng nhập dự phòng bằng tài khoản/mật khẩu không?",
        60,
        525,
        1320,
        85,
        "note",
    )

    p.add_edge("s", "hold")
    p.add_edge("hold", "call")
    p.add_edge("call", "chk")
    p.add_edge("chk", "hold", "AUTH_DENIED / TIMEOUT (Giữ nguyên khóa)", waypoints=[(1090, 145), (497, 145)])
    p.add_edge("chk", "rev", "AUTH_OK_SUPERVISOR")
    p.add_edge("rev", "res")
    p.add_edge("res", "end_ok")

    return p


def generate_drawio_file(output_path: Path) -> Path:
    mxfile = ET.Element(
        "mxfile",
        {
            "host": "app.diagrams.net",
            "agent": "NCKH-LD01-Generator/1.0",
            "version": "24.7.17",
            "type": "device",
        },
    )
    for page in (
        build_kt01(),
        build_ld01(),
        build_ld01a(),
        build_ld01b(),
        build_ld07_coord(),
    ):
        mxfile.append(page.diagram)

    ET.indent(mxfile, space="  ")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    xml_text = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(
        mxfile, encoding="unicode"
    )
    output_path.write_text(xml_text, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    out = project_root / "docs" / "diagrams" / "LD01_Nghi_Flowcharts.drawio"
    written = generate_drawio_file(out)
    print(f"Generated Draw.io file successfully: {written} ({written.stat().st_size:,} bytes)")
