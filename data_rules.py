# -*- coding: utf-8 -*-
"""User-facing data contract, shared by the rules panel and documentation."""
RULES = [
    ("01", "tenDuong bắt buộc, tenHem tùy chọn",
     "Cả lớp thửa và lớp đường phải có trường tên chính xác là tenDuong. Nên thêm tenHem vào cả hai lớp khi một đường cha có nhiều hẻm: đường chính để tenHem trống, hẻm ghi Hẻm 1, Hẻm 2… Nếu chỉ một lớp có tenHem mà trường này có giá trị, tool báo lỗi schema; nếu trường đó để trống toàn bộ thì được bỏ qua và chạy chỉ với tenDuong. Dữ liệu cũ không có tenHem ở cả hai lớp vẫn được hỗ trợ bằng tên đầy đủ trong tenDuong."),
    ("02", "Giá trị khớp nhau, không phải tên file", 
     "Tên file và tên layer không cần giống nhau. Khóa (tenDuong, tenHem) ở hai lớp phải tương ứng. Tool chuẩn hóa Unicode, bỏ khoảng trắng đầu/cuối và không phân biệt hoa/thường; hẻm nAm LONG khớp Hẻm Nam Long. Tool vẫn phân biệt dấu, chính tả và khoảng trắng bên trong; Hem Nam Long không tự ghép với Hẻm Nam Long."),
    ("03", "Cùng hệ tọa độ phẳng, đơn vị mét", 
     "Hai lớp phải có CRS, cùng CRS dạng projected và hai trục ngang có đơn vị mét (meter/metre). Không dùng tọa độ kinh/vĩ độ theo độ hoặc hệ dùng feet. Khi sai CRS, hãy chuyển hệ bằng Project/Reproject; chỉ gán nhãn CRS không làm thay đổi tọa độ."),
    ("04", "VN-2000 đúng khu vực", 
     "Với dữ liệu địa chính Việt Nam, ưu tiên VN-2000 dạng chiếu, đúng múi chiếu và kinh tuyến trục của địa phương. VN-2000 dạng địa lý vẫn có đơn vị độ và không đáp ứng yêu cầu. Tool không tự chọn múi chiếu hoặc chuyển hệ. CRS phẳng khác dùng mét vẫn được xử lý, kèm nhắc kiểm tra tính phù hợp."),
    ("05", "Hình học và phạm vi tuyến", 
     "Thửa là Polygon/MultiPolygon (ranh thửa) hoặc Point (mỗi căn nhà một điểm, nên chấm ở mặt tiền), hợp lệ, không rỗng; mỗi lớp thửa chỉ một kiểu. Điểm nhà không được nằm trên mặt đường hoặc sát tim dưới 0,5 m. Đường chính và hẻm vẽ bằng polygon mặt đường hoặc polyline tim đường (LineString/MultiLineString, chế độ thử nghiệm); tool tự nhận kiểu theo từng tuyến, mỗi tuyến chỉ một kiểu. Lớp tim cũng phải có tenDuong. Tim đường không được cắt qua thửa và không khép vòng ở đoạn có thửa; vẽ theo chiều nào cũng được. Tool tự nối đầu mút lệch tối đa 10 cm, tự bỏ râu cụt ngắn hơn 15 m ở điểm rẽ nhánh (thường gặp khi tạo tim từ polygon) và bỏ qua phần tim không có thửa. Tim phân nhánh hoặc đứt thành nhiều cụm ở đoạn có thửa vẫn chạy, kèm cảnh báo. Với polygon mặt đường, thửa không được vẽ đè lên mặt đường cùng tuyến: thửa có tâm (representative point) nằm trong polygon đường hoặc bị đường cắt thành từ 2 phần trở lên là lỗi chặn chạy; thửa lấn quá 25% diện tích lên mặt đường được cảnh báo. Thửa chỉ tiếp giáp hoặc cách đường một khoảng vẫn hợp lệ. Khóa nội bộ là cặp (tenDuong, tenHem), nên Hẻm 1 của hai đường cha không bị nhập chung. Kiểm tra chỉ xét tuyến đã chọn và đường cha thực sự cần tham chiếu."),
    ("06", "Tên hẻm và số nhà hiển thị",
     "Với schema mới, số hẻm được lấy từ tenHem, ghi Hẻm 1 hoặc chỉ ghi 1 đều được: Hẻm 1 tạo 1/1, 1/2…; Hẻm 236 tạo 236/1, 236/2… Với dữ liệu cũ, tên đầy đủ Hẻm 1 đường A trong tenDuong vẫn hoạt động. Chỉ lấy số nguyên ngay sau Hẻm/Hem. Hẻm không số đánh 1, 2…; bật Tự lấy số hẻm theo căn đầu hẻm thì lấy số căn ngay trước miệng hẻm, cùng phía (căn 18 → 18/1, 18/2…). Ngõ 18, Kiệt 18, Đường 1A Hẻm 18 cũng hiểu là Hẻm 18. Hẻm 6 ấp Bắc và Hẻm 6 ấp Nam là hai hẻm riêng, cùng ra 6/1, 6/2…; phần chữ này phải ghi giống nhau ở cả hai lớp. Ngách (nhánh của hẻm) ghi thêm tenNgach: Hẻm 18 · Ngách 5 tạo 18/5/1, 18/5/2…; ngách chưa có số thì khi bật tự lấy số, lấy số căn trên hẻm ngay trước miệng ngách (căn 18/8 → 18/8/1). Hẻm 1A và Hẻm 236/5 phải chuẩn hóa. soNha_ht là chuỗi; dấu / là quy cách dữ liệu, không phải công thức tại Điều 7."),
    ("07", "Miệng hẻm và chiều đánh số",
     "Lớp đường phải chứa hẻm và đường chính với tenHem trống. Hẻm vẽ bằng polygon cần đường cha polygon. Hẻm vẽ bằng tim đường: miệng hẻm là đầu tim gần đường cha nhất, cách tim hoặc mép đường cha tối đa 20 m và phải gần hơn hẳn các đầu khác; tim hẻm phải liền một khối, không vòng, không bị tỉa râu. Hẻm tim thông hai đường phải ghi đường cha trong tên hoặc tenHem. Chọn riêng hẻm vẫn tự dùng đường cha làm tham chiếu. Tool chấp nhận tiếp giáp điểm hoặc khe hở tối đa 10 cm chỉ với đúng đường cha, tại đầu tim hẻm, và ghi cảnh báo sai số digitize; không sửa hình học nguồn. Hẻm một cửa và hẻm phân nhánh được đánh từ miệng theo khoảng cách trên mạng tim hẻm; trái lẻ/phải chẵn theo hướng cục bộ từng nhánh. Hai hẻm cùng đường cha có miệng riêng được phép tiếp giáp và có cảnh báo. Ngách (tenNgach) lấy hẻm cha làm đường cha: miệng ngách là đầu chạm hẻm cha. Vòng, đoạn rời, nhiều miệng mơ hồ hoặc hẻm nối vào hẻm mà không ghi tenNgach vẫn chặn lượt ghi. Đường chính được tool tự chọn chiều; muốn đánh từ đầu kia thì bấm Đảo chiều… ở ô Chọn tuyến, chọn được riêng từng đường. Hẻm không đảo được. Căn cứ Điều 6–7, VBHN 05/VBHN-BXD ngày 13/02/2026."),
    ("08", "Kiểm tra trước, lưu ra file mới", 
     "Danh sách cây cho phép chọn nhiều đường/hẻm. Tích đường cha sẽ tích đường chính và toàn bộ hẻm con; có thể bỏ từng hẻm. Nhập tay schema mới theo dạng Đường Quyết Thắng › Hẻm 1, nhiều tuyến cách nhau bằng dấu ;. Nhấn Kiểm tra dữ liệu trước khi chạy. Khuyến nghị GeoPackage. File kết quả theo cấu trúc thuộc tính thửa đất (maDinhDanh … toaDoY) và thêm huong; soNha_ht, traiPhai, huong được tạo lại. Tích Thêm trường rà soát để có thêm canRaSoat, tenHemMoi, tenNgachMoi."),
]


def format_report(report):
    title = "CẦN SỬA DỮ LIỆU" if report["errors"] else "ĐỦ ĐIỀU KIỆN CƠ BẢN"
    lines = [title, "", *report["details"]]
    if report["errors"]:
        lines += ["", "LỖI CẦN SỬA", *[f"• {item}" for item in report["errors"]]]
    if report["warnings"]:
        lines += ["", "LƯU Ý", *[f"• {item}" for item in report["warnings"]]]
    lines += ["", "Kiểm tra này không thay thế việc kiểm tra đúng vị trí, múi chiếu và chất lượng dữ liệu trên bản đồ."]
    return "\n".join(lines)
