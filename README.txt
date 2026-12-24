============================================================
HAPGIS v1.6.3
CÔNG CỤ ĐÁNH SỐ NHÀ TỰ ĐỘNG
============================================================

1. CHỨC NĂNG
- Đọc dữ liệu ranh thửa (polygon) hoặc điểm nhà (point) và đường giao thông.
- Hỗ trợ File Geodatabase (.gdb), Shapefile (.shp), GeoPackage (.gpkg) và GeoJSON.
- Cửa sổ chọn tuyến riêng có tìm kiếm, con lăn chuột, bộ lọc nhanh và danh sách checkbox.
- Dữ liệu cũ hiển thị phẳng mỗi tenDuong một dòng; schema tenHem hiển thị đúng cây đường cha–hẻm.
- Chọn đường cha tự chọn đường chính và toàn bộ hẻm con; có thể bỏ từng hẻm.
- Nút Quy tắc giải thích điều kiện dữ liệu; Kiểm tra dữ liệu báo CRS, hình học, thửa đè lên đường và tuyến không khớp.
- Nút Dùng nguồn thửa giúp chọn nhanh hai layer cùng GDB/GPKG; Nạp lại để đọc lại dữ liệu.
- Lưu nhật ký phiên ra file .log để kiểm tra hoặc gửi khi gặp lỗi.
- Đường chính và hẻm nhận polygon mặt đường hoặc polyline tim đường (thử nghiệm).
- Tự động xác định hướng đánh số; có thể đảo chiều hoặc chọn hướng riêng cho từng đường chính.
- Tự lấy số hẻm theo căn nhà đầu hẻm (tùy chọn), đánh đường chính và hẻm trong một lần chạy.
- Phân loại bên TRÁI / PHẢI.
- Tạo thứ tự địa chỉ và sinh số nhà chẵn / lẻ.
- Hỗ trợ quan hệ tenDuong–tenHem và dữ liệu cũ; tìm miệng hẻm và ghép số như 236/1.
- Xem trước mẫu số dưới dropdown; báo cáo hẻm có bảng nhỏ cuộn được.
- Màn hình Bản đồ xem trước dữ liệu gốc và kết quả: tô màu theo trạng thái, bấm vào thửa để xem thông tin.
- Xuất GeoPackage (.gpkg) hoặc Shapefile (.shp).

2. DỮ LIỆU YÊU CẦU
- Lớp thửa và lớp đường phải cùng hệ tọa độ.
- Hệ tọa độ phải là projected, đơn vị mét.
- Ưu tiên VN-2000 dạng chiếu, đúng múi chiếu/kinh tuyến trục của khu vực. Không chỉ gán nhãn CRS.
- VN-2000 dạng địa lý (đơn vị độ) và hệ tọa độ dùng feet không được chấp nhận.
- Cả hai lớp bắt buộc có trường tên chính xác là tenDuong; đây là tên đường cha.
- tenHem là trường tùy chọn. Nếu dùng, cả hai lớp phải cùng có tenHem; đường chính để trống,
  hẻm ghi Hẻm 1, Hẻm 2, Hẻm Nam Long… Nếu chỉ một lớp có tenHem
  mà trường này có giá trị, tool chặn vì sai schema; trường tenHem để trống toàn bộ thì được bỏ qua.
- Dữ liệu cũ không có tenHem ở cả hai lớp vẫn chạy bằng tên đầy đủ trong tenDuong,
  ví dụ Hẻm 17 Đường Quyết Thắng.
- tenHem ghi mỗi số cũng được: 18, Hẻm18, hem 18 đều hiểu là Hẻm 18 (cột kiểu chữ hoặc kiểu số; số 0 coi như
  để trống). Ngõ 18, Kiệt 18 và tên có kèm đường như Đường 1A Hẻm 18, Hẻm 18, Đường 1A cũng hiểu là Hẻm 18.
  Phần chữ khác tên đường được giữ để phân biệt: Hẻm 6 ấp Bắc và Hẻm 6 ấp Nam là hai hẻm riêng, cùng ra 6/1, 6/2…
  (có lưu ý số trùng); ấp Bắc hẻm 6 cũng là Hẻm 6 ấp Bắc. Tên hẻm ở lớp thửa và lớp đường phải ghi giống nhau.
  Cột tenDuong của dữ liệu cũ không có tenHem thì vẫn phải bắt đầu bằng Hẻm/Hem và dấu cách.
- tenNgach là trường tùy chọn cho ngách (nhánh tẽ ra từ hẻm), xem mục NGÁCH bên dưới.
- Khóa tuyến là bộ (tenDuong, tenHem, tenNgach), nên Hẻm 1 của hai đường cha không bị nhập chung.
- Thửa có tên tuyến không khớp đường nào vẫn giữ trong file kết quả, không có số nhà mới, canRaSoat ghi
  "Không có đường cùng tên"; nhật ký báo số thửa này.
- Tool chuẩn hóa Unicode, bỏ khoảng trắng đầu/cuối và không phân biệt hoa/thường.
  Tool vẫn phân biệt dấu, chính tả và khoảng trắng bên trong.
- Thửa là Polygon/MultiPolygon (ranh thửa) hoặc Point (mỗi căn nhà một điểm), hợp lệ, không rỗng.
  Mỗi lớp thửa chỉ dùng một kiểu: toàn polygon hoặc toàn điểm. Xem mục THỬA DẠNG ĐIỂM bên dưới.
- Đường chính có thể là polygon mặt đường (Polygon/MultiPolygon) hoặc polyline tim đường
  (LineString/MultiLineString, chế độ thử nghiệm). Tool tự nhận kiểu theo từng tuyến và hiển thị
  kiểu layer sau khi chọn; mỗi tuyến chỉ được dùng một kiểu.
- Tim đường: lớp tim cũng phải có trường tenDuong (tim tạo từ polygon bằng ArcGIS cần Join để chép
  tenDuong sang). Tim không được cắt qua thửa và không khép vòng (vòng xoay) ở đoạn có thửa.
  Vẽ theo chiều nào cũng được.
- Tool tự xử lý tim tạo tự động từ polygon: nối đầu mút lệch tối đa 10 cm, bỏ râu cụt ngắn hơn 15 m
  ở điểm rẽ nhánh và bỏ qua phần tim không có thửa. Tim phân nhánh ở đoạn có thửa (vd. đường chữ T)
  được đánh từng nhánh như một đoạn riêng; tim đứt thành nhiều cụm được đánh liên tục theo chiều tuyến.
  Hai trường hợp này chạy được nhưng có cảnh báo để rà lại trên bản đồ.
- Hẻm vẽ bằng polygon cần đường cha polygon. Hẻm vẽ bằng tim đường dùng được với đường cha là tim
  hoặc polygon: miệng hẻm là đầu tim gần đường cha nhất (cách tối đa 20 m) và phải gần hơn hẳn
  các đầu tim khác. Tim hẻm phải liền một khối, không vòng; nhánh hẻm ngắn được giữ nguyên.
  Hẻm tim thông hai đường phải ghi đường cha trong tên hẻm hoặc tenHem (không so mặt cắt được).
- Với polygon mặt đường, thửa không được vẽ đè lên mặt đường cùng tuyến. Kiểm tra dữ liệu chặn chạy khi tâm thửa
  (representative point) nằm trong polygon đường, hoặc thửa bị đường cắt thành từ 2 phần trở lên
  (vẽ xuyên qua đường); thửa lấn quá 25% diện tích lên mặt đường được cảnh báo.
  Thửa tiếp giáp hoặc cách mép đường một khoảng vẫn đánh số bình thường.
- Khi đánh hẻm, lớp đường phải có cả đường chính để xác định miệng hẻm, kể cả khi chỉ chọn một hẻm.
- Hẻm phải là một mạng liên thông không tạo vòng. Hẻm phân nhánh được dựng thành cây tim tuyến,
  có gốc tại miệng hẻm. Tool chỉ nối tham chiếu ảo tới đúng đường cha khi khe hở không quá 10 cm;
  hình học nguồn không bị thay đổi.

3. CÁCH SỬ DỤNG
Bước 1: Chọn dữ liệu Thửa.
Bước 2: Chọn dữ liệu Đường.
Bước 3: Nếu dùng File Geodatabase hoặc GeoPackage, chọn đúng layer tương ứng.
Bước 4: Cây tuyến tự tải sau khi chọn đủ hai lớp hợp lệ.
        Tích đường cha để chọn đường chính và toàn bộ hẻm; bỏ tích từng hẻm nếu không chạy.
        Có thể chọn nhiều đường cha/hẻm độc lập, cuộn bằng con lăn, lọc Chỉ đường/Chỉ hẻm,
        chọn mọi kết quả tìm kiếm hoặc bỏ chọn. Bấm Áp dụng lựa chọn để xác nhận.
        Nút Tất cả chọn toàn bộ khóa tuyến có chung ở hai lớp.
        Nhập tay schema mới theo dạng Đường Quyết Thắng › Hẻm 1; nhiều tuyến dùng dấu ;.
        So khớp không phân biệt hoa/thường, chuẩn hóa Unicode và bỏ khoảng trắng đầu/cuối.
        Khi đổi nguồn hoặc layer, cần chọn lại giá trị; lớp thiếu tenDuong sẽ bị chặn.
        Muốn đánh từ đầu kia của đường: bấm Đảo chiều… (xem mục ĐẢO CHIỀU / CHỌN HƯỚNG).
Bước 5: Nhấn Kiểm tra dữ liệu, đọc các lỗi/lưu ý và chọn nơi lưu kết quả.
Bước 6: Nhấn Bắt đầu đánh số ở thanh cuối cửa sổ; nhấn Nhật ký ở thanh bên để mở/thu gọn log.
        Thanh bên trái có 3 bước Dữ liệu, Chọn tuyến, Lưu kết quả: bước xong hiện dấu ✓, bấm vào để tới ô đó.
        Công tắc Giao diện tối và nút Quy tắc dữ liệu ở cuối thanh bên. Các bảng dài đều có thể cuộn.
Bước 7: Bấm Xem bản đồ (thanh cuối) hoặc Bản đồ (thanh bên) để xem kết quả (xem mục BẢN ĐỒ XEM TRƯỚC).
        Kiểm tra đầu vào cũng tự chạy trước thuật toán; không tự sửa CRS hay hình học nguồn.

4. ĐỊNH DẠNG ĐẦU RA KHUYẾN NGHỊ
GeoPackage (.gpkg) được khuyến nghị vì giữ đầy đủ tên trường.
Trường thửa đất xuất theo đúng thứ tự cấu trúc thuộc tính (cauTrucDuLieuDanhSoNha.xlsx):
  maDinhDanh, soTo, soThua, loaiDat, dienTich, tenChuHo, soNha_ht, tenNgach, tenHem, tenDuong,
  tenAp, tenXa, tenTinh, maBuuChinh, maDVHCXa, maDVHCTinh, tenToaNha, loaiCongTr, capDuong,
  trucDuong, viTri, huongNha, traiPhai, toaDoX, toaDoY, rồi huong (hướng đánh số tool đã dùng).
  Tên trường đều không quá 10 ký tự nên Shapefile giữ nguyên tên.
- soNha_ht là số nhà tool đánh, kiểu chuỗi: số thường là "1", số trong hẻm là "236/1", ngách "18/5/1".
  Thửa không có tuyến tương ứng để trống số nhà, không biến thành "None" hay "nan".
- traiPhai là TRAI/PHAI theo chiều đánh số; huong là mã hướng (vd B-N), của hẻm là MIENG-HEM.
- toaDoX/toaDoY/dienTich còn trống thì điền từ hình học; dienTich, toaDoX, toaDoY ghi kiểu số
  (cột nguồn có chữ thì giữ nguyên). Các trường khác giữ giá trị nguồn, trường thiếu được tạo trống.
- Dữ liệu theo bộ trường cũ: maDinhDanhThua, tenThon, maXa, maTinh, loaiCongTrinh được chép sang
  maDinhDanh, tenAp, maDVHCXa, maDVHCTinh, loaiCongTr khi trường mới còn trống.
- Các trường khác của nguồn (vd soNhaCu, Id) được giữ, xếp sau cùng.
Công tắc "Thêm trường rà soát" (ô Lưu kết quả, mặc định bật) thêm canRaSoat, tenHemMoi, tenNgachMoi ngay sau huong.
Tắt thì file kết quả chỉ có các trường theo cấu trúc; nhật ký vẫn báo số thửa cần rà.
Nút GPKG / SHP cạnh ô nơi lưu đổi đuôi file kết quả.
canRaSoat ghi lý do thửa cần rà lại trên bản đồ, trống = không có gì đáng nghi:
  "Cách <tuyến> N m, nằm dọc <tuyến khác>"  -> thửa nằm dọc đường khác, thường ghi sai tenDuong;
  "Cách <tuyến> N m, nằm sau đầu cụt tim"   -> tim đường thiếu đoạn hoặc thửa ghi sai tenDuong;
  "Cách <tuyến> N m, không có mặt tiền"     -> thửa phía sau, số chen vào dãy mặt tiền;
  "Thửa góc, giáp cả <tuyến khác>"          -> thửa ngã tư, số theo tuyến ghi ở tenDuong;
  "Không có đường cùng tên" / "Chưa có số nhà";
  "soNhaCu ..."                             -> số nhà có sẵn không áp dụng được (xem mục Giữ số nhà có sẵn).
Trong ArcGIS: Select By Attributes canRaSoat <> '' để lọc các thửa này.

QUY TẮC HẺM
- Schema khuyến nghị: đường chính tenDuong=Đường A, tenHem trống; hẻm dùng tenDuong=Đường A,
  tenHem=Hẻm 1/Hẻm 236/Hẻm Nam Long. Số tiền tố được bóc từ tenHem.
- Dữ liệu cũ không có tenHem vẫn nhận dạng tên bắt đầu Hẻm/Hem trong tenDuong.
- Hẻm 1 đường A / Hẻm 1 A: trái 1/1, 1/3...; phải 1/2, 1/4...
- Hẻm 236 đường A: trái 236/1, 236/3...; phải 236/2, 236/4...
- Hẻm không có số: trái 1, 3...; phải 2, 4... (muốn có số hẻm: xem TỰ LẤY SỐ HẺM THEO CĂN ĐẦU HẺM)
- Đường số 236 không được nhận diện thành hẻm. Hẻm 1 đường số 236 chỉ lấy tiền tố 1.
- Chỉ hỗ trợ số nguyên ngay sau Hẻm/Hem; Hẻm 1A và Hẻm 236/5 bị chặn, không tự cắt mất ký tự.
- Đánh từ miệng hẻm vào trong, trái lẻ/phải chẵn theo chiều đi; hẻm cong dùng hướng tại từng đoạn.
- Hẻm thông hai đường: dùng đường gốc trong tên; chưa đặt tên thì so mặt cắt đường tại miệng khi đo chắc chắn.
- Trường hợp giao xiên, mặt cắt không ổn định/bằng nhau hoặc chưa khớp tên đường gốc phải kiểm tra lại dữ liệu.
- Chấp nhận tiếp giáp điểm hoặc khe hở tối đa 10 cm tại đầu hẻm khi đường cha đã xác định rõ.
  Mọi lần dùng dung sai đều hiện cảnh báo; không dùng đường gần nhất làm đường cha.
- Dải chồng hẻm–hẻm có diện tích nhưng mỏng dưới ngưỡng được coi là sai số digitize.
- Hẻm phân nhánh được đánh theo khoảng cách ngắn nhất trên cây tim tuyến tính từ miệng hẻm;
  bên trái/phải được xác định theo hướng đi cục bộ trên từng nhánh. Báo cáo luôn ghi rõ số nhánh.
- Hai hẻm có cùng đường cha, mỗi hẻm có miệng riêng, được phép tiếp giáp nhau; chỗ tiếp giáp chỉ
  là cảnh báo và không được dùng để thay thế miệng hẻm.
- Thiếu đường cha, nhiều miệng phù hợp, vòng, đoạn rời hoặc hẻm cấp 2 chỉ nối qua hẻm khác vẫn
  chặn ghi file vì không xác định được một gốc đánh số duy nhất.
- Nhánh rẽ vẽ hở không quá 10 cm so với thân hẻm được tự nối khi tính (có lưu ý), không sửa file nguồn.
- Báo lỗi hẻm tim ghi rõ vị trí X, Y (dán vào Go To XY của ArcGIS), nguyên nhân và cách sửa:
  "vẽ chưa dính"                 -> hở dưới 1 m: bật snap, nối đầu tim lại;
  "thiếu đoạn tim ở giữa"        -> hở từ 1 m: vẽ thêm đoạn nối;
  "miệng riêng ra đường cha"     -> có thể hai hẻm khác nhau ghi trùng tên: đặt tên riêng ở cả hai lớp;
  "mẩu tim thừa"                 -> đoạn dưới 1 m nằm rời: xóa;
  "có vòng", "gần trùng nhau"    -> tim khép kín hoặc vẽ hai nét: bỏ bớt một cạnh/một nét;
  "chồng hoặc trùng lên nhau"    -> thửa vẽ dư: xóa bớt.
- Nhà quanh cuối hẻm cụt (từ 2 thửa cùng bên): xếp theo khoảng cách tới điểm cuối tim, kèm lưu ý để xem lại;
  không cần kéo tim vào thửa. Hẻm còn đi tiếp thì kéo dài tim để thứ tự chắc chắn đúng.
- Tim đường có cao độ (PolylineZ của ArcGIS) dùng được, tool chỉ tính theo X, Y.
- Chỉ hình học của tuyến đã chọn và đường cha cần dùng mới được kiểm tra; lỗi của tuyến không liên quan
  không chặn lượt chạy. Lỗi của hẻm đang chọn hoặc đường cha của nó vẫn chặn trước khi ghi file.
- Dấu / là quy cách hiển thị theo yêu cầu dữ liệu. Quy định về chiều, trái lẻ/phải chẵn tham chiếu Điều 6–7,
  VBHN 05/VBHN-BXD ngày 13/02/2026, hợp nhất Thông tư 08/2024/TT-BXD và sửa đổi tại Thông tư 09/2025/TT-BXD.
  Nguồn: https://congbao.cdnchinhphu.vn/180507251028987904/2026/3/24/cong-bao-so-159-ngay-25-03-47073_1774343631_signed.pdf

ĐIỂM ĐẦU VÀ CHIỀU ĐÁNH SỐ
Tool chỉ chọn điểm đầu; số tăng dần dọc tuyến, hết thửa ở đâu thì đó là cuối tuyến.

Đường chính (theo 4 hướng):
- Lấy 2 điểm xa nhau nhất của tuyến:
    tuyến tim đường : 2 đỉnh xa nhất trên các đoạn tim có thửa;
    tuyến polygon   : 2 thửa xa nhất (điểm đại diện bên trong thửa).
- Góc nghiêng giữa 2 điểm quyết định hướng và điểm đầu (góc đo từ trục Đông, ngược chiều kim đồng hồ):
    dưới 22,5° hoặc từ 157,5°  -> Đông→Tây (D-T)           , bắt đầu đầu xa nhất phía Đông;
    22,5° đến dưới 67,5°       -> Đông Bắc→Tây Nam (DB-TN)  , bắt đầu đầu xa nhất phía Đông Bắc;
    67,5° đến dưới 112,5°      -> Bắc→Nam (B-N)             , bắt đầu đầu xa nhất phía Bắc;
    112,5° đến dưới 157,5°     -> Đông Nam→Tây Bắc (DN-TB)  , bắt đầu đầu xa nhất phía Đông Nam.
  Kết quả ghi ở cột huong.
- Chiếu từng thửa lên tim/trục đường, đo khoảng cách từ điểm đầu rồi đánh số tăng dần.
  Theo chiều đi: bên trái số lẻ 1, 3, 5…; bên phải số chẵn 2, 4, 6…
- Tim đứt nhiều cụm được nối nối tiếp theo chiều tuyến.
- Lưu ý ngưỡng: tuyến có góc sát 22,5° / 67,5° / 112,5° / 157,5° chỉ lệch 1° là đổi hướng, và điểm đầu
  có thể nhảy sang đầu kia (rõ nhất quanh 112,5°: Bắc→Nam đổi thành Đông Nam→Tây Bắc). Đường cong
  chữ L, chữ U nên rà lại cột huong trên bản đồ.

Hẻm (không dùng 4 hướng, luôn bắt đầu từ miệng hẻm):
- Nhận diện hẻm: có trường tenHem thì tuyến có tenHem khác trống là hẻm, đường cha = tenDuong;
  không có tenHem thì tên tenDuong bắt đầu bằng Hẻm/Hem là hẻm. Tên như H106 KHÔNG được coi là hẻm.
- Hẻm polygon: tool dựng tim giữa của polygon hẻm, tìm đoạn polygon hẻm chạm polygon đường cha
  (đoạn tiếp giáp chung). Lấy điểm giữa của đoạn tiếp giáp đó; đầu tim hẻm gần điểm này nhất là miệng.
  Chạm đường cha ở giữa thân hẻm (không phải ở đầu) thì bị chặn.
- Hẻm tim đường: đầu tim gần đường cha nhất là miệng, phải cách đường cha tối đa 20 m.
  Có đầu tim khác cũng gần tương đương (≤ 2 lần khoảng cách đó + 2 m) thì bị chặn.
- Cuối hẻm là chỗ sâu nhất; hẻm phân nhánh đánh theo quãng đường đi từ miệng vào trên từng nhánh.
  Trái lẻ, phải chẵn theo chiều đi từ miệng vào trong.

Hẻm thông hai đường (hai đầu đều chạm đường lớn) - miệng hẻm chọn theo thứ tự:
  1. Có trường tenHem: miệng là đầu chạm đường ghi ở tenDuong; đường bên kia không được xét.
  2. Không có tenHem nhưng tên ghi đường cha (vd. Hẻm 17 Đường Quyết Thắng): miệng ở đầu chạm
     Quyết Thắng.
  3. Không ghi đường cha:
     - hẻm polygon: so bề rộng mặt cắt hai đường tại hai đầu, miệng ở phía đường rộng hơn. Hai đường
       rộng gần bằng nhau (lệch ≤ 5% hoặc ≤ 10 cm), hẻm giao xiên hoặc mặt cắt không đo ổn định
       thì bị chặn;
     - hẻm tim: không so mặt cắt; đầu tim gần đường lớn (trong 20 m) hơn hẳn là miệng, hai đầu gần
       tương đương (≤ 2 lần khoảng cách + 2 m) thì bị chặn.
  Cả hai đầu cùng chạm một đường cha ghi trong tên/tenDuong cũng bị chặn.
  => Cách chắc chắn nhất: dùng trường tenHem và ghi tenDuong là đường muốn làm miệng hẻm.

ĐẢO CHIỀU / CHỌN HƯỚNG (tùy chọn, từng đường chính)
- Mặc định tool tự chọn điểm đầu như trên. Khi cần đánh từ đầu kia (vd. khu dân cư tập trung ở phía Tây),
  bấm Đảo chiều… ở ô Chọn tuyến, chọn một hoặc nhiều tuyến rồi bấm Đảo chiều, hoặc chọn một hướng:
    Đông→Tây (D-T), Tây→Đông (T-D), Bắc→Nam (B-N), Nam→Bắc (N-B), Đông Bắc→Tây Nam (DB-TN),
    Tây Nam→Đông Bắc (TN-DB), Đông Nam→Tây Bắc (DN-TB), Tây Bắc→Đông Nam (TB-DN).
  Bấm Áp dụng rồi chạy. Tuyến không đổi vẫn theo hướng tự động. Về tự động để bỏ lựa chọn.
- Hướng chọn quyết định đầu nào của đường là điểm đầu; thứ tự nhà vẫn đi dọc theo đường.
  Hướng gần vuông góc với đường (lệch trục quá 67,5°) không chọn được vì không biết đầu nào là đầu.
- Đảo chiều thì dãy lẻ và dãy chẵn đổi cho nhau: vẫn trái lẻ, phải chẵn nhưng tính theo chiều đi mới.
- soNhaCu được áp theo hướng đã chọn: tuyến bị báo "ngược chiều đánh số" có thể chạy lại sau khi đảo chiều.
- Cột huong ghi hướng đã dùng; nhật ký ghi các tuyến đã đổi hướng. Đổi nguồn dữ liệu thì lựa chọn bị xóa.
- Hẻm không đảo được, luôn đánh từ miệng hẻm. Hướng tự động theo quy định; chỉ đổi khi có lý do.

BẢN ĐỒ XEM TRƯỚC
- Mở bằng mục Bản đồ ở thanh bên hoặc nút Xem bản đồ. Cần chọn đủ hai lớp có tenDuong.
- Dữ liệu gốc: vẽ thửa (hoặc điểm nhà) và đường để xem trước khi chạy. Kết quả: đọc file vừa xuất,
  tô xanh = đã có số, vàng = canRaSoat có ghi, đỏ = chưa có số. Thống kê có thêm số trùng trên cùng đường.
- Kéo chuột để di chuyển, cuộn chuột hoặc + / − để phóng, ⤢ để về toàn cảnh. Nhãn số nhà tự hiện khi
  phóng đủ gần. Bật/tắt lớp Thửa, Đường, Số nhà ở thanh công cụ.
- Bấm vào một thửa để xem tuyến, traiPhai, tenHemMoi, canRaSoat… Bản đồ chỉ đọc, không sửa dữ liệu.
- Khung nhìn ban đầu ôm lớp thửa. Đổi nguồn dữ liệu thì kết quả cũ không còn hiện trên bản đồ.

TỰ LẤY SỐ HẺM THEO CĂN ĐẦU HẺM (tùy chọn)
- Dùng khi hẻm chưa có số. Đặt tên tạm cho hẻm, khác nhau trong cùng một đường và không bắt đầu bằng số
  (Hẻm A, Hẻm B, A1, B0, Hẻm A1.4…), ghi giống nhau ở tenHem của lớp thửa và lớp đường. Bật công tắc
  Tự lấy số hẻm theo căn đầu hẻm ở ô Chọn tuyến rồi chạy một lần.
- Tool đánh đường chính trước (đã tính Đảo chiều và soNhaCu), sau đó lấy số của căn đứng ngay trước miệng hẻm,
  cùng phía với hẻm, theo chiều đánh số: căn đó là 18 thì nhà trong hẻm ra 18/1, 18/2…
- Không có căn nào đứng trước thì lấy căn ngay sau miệng hẻm và ghi vào canRaSoat. Phía đó không có căn nào thì
  hẻm vẫn đánh 1, 2, 3… và ghi vào canRaSoat. Hai hẻm ra cùng một số cũng được ghi vào canRaSoat.
- tenHem trong file kết quả giữ nguyên tên nguồn; cột tenHemMoi ghi tên theo số mới (vd Hẻm 18).
  Nhật ký liệt kê từng hẻm đã lấy số nào.
- Hẻm đã có số trong tên (Hẻm 24) giữ nguyên số đó. Hẻm có tên riêng không số (Hẻm Nam Long) cũng được lấy số.
- Phải chọn cả đường chính trong phạm vi chạy. Không bật công tắc này thì kết quả như cũ.

NGÁCH (tenNgach, nhánh tẽ ra từ hẻm)
- Theo Điều 3 VBHN 05/VBHN-BXD, ngách là lối đi có một đầu thông ra ngõ (hẻm), không thông thẳng ra đường.
- Ghi dữ liệu: nhà và tim/polygon của ngách ghi tenDuong và tenHem của hẻm cha, thêm tenNgach. Hẻm cha để
  tenNgach trống. Ví dụ ngách 5 của Hẻm 18 đường A: tenDuong = Đường A, tenHem = 18, tenNgach = 5.
  tenNgach ghi 5, Ngách 5 hay ngach5 đều hiểu là Ngách 5; cả hai lớp phải cùng có trường tenNgach.
- Số nhà: ngách ghi số thì nối sau số hẻm: Hẻm 18 · Ngách 5 → 18/5/1, 18/5/2…
- Ngách chưa có số (tên tạm như Ngách A) và bật Tự lấy số hẻm theo căn đầu hẻm: lấy số căn trên hẻm đứng ngay
  trước miệng ngách, cùng phía (căn 18/8 → 18/8/1, 18/8/2…), đúng Điều 7 khoản 2. Cột tenNgachMoi ghi tên mới
  (vd Ngách 18/8). Không có căn đứng trước, hai ngách trùng số, hẻm cha chưa có số: ghi vào canRaSoat.
- Hẻm cha chưa có số thì ngách chờ hẻm lấy số xong mới lấy số. Không bật tự lấy số mà hẻm cha không có số
  thì ngách chỉ ghi số ngách (5/1, 5/2…) và ghi vào canRaSoat.
- Miệng ngách là đầu ngách chạm hẻm cha: tim ngách phải có đầu cách tim hẻm tối đa 20 m; polygon ngách phải
  chạm polygon hẻm. Đánh từ miệng ngách vào, trái lẻ phải chẵn, như hẻm.
- Muốn tự lấy số ngách thì phải chọn cả hẻm cha (và đường chính nếu hẻm cũng tự lấy số).
- Nhánh của ngách (sâu hơn một cấp) chưa có quy định; hiện ghi chung tenNgach thì được đánh như ngách phân nhánh.

THỬA DẠNG ĐIỂM (Point, mỗi căn nhà một điểm)
- Dùng khi không vẽ ranh thửa: chấm một điểm cho mỗi căn nhà, gán tenDuong (và tenHem nếu có) như thửa.
  Lớp đường giữ nguyên (polygon mặt đường hoặc tim đường). Có thể dùng chung với soNhaCu.
- Cách tính giống thửa polygon: hướng đánh số, bên TRÁI/PHẢI (chẵn/lẻ) và thứ tự dọc đường đều tính từ
  vị trí điểm so với đường (tool coi điểm như vòng tròn bán kính 0,5 m). File kết quả giữ nguyên điểm,
  dienTich để trống, toaDoX/toaDoY là tọa độ điểm.
- NÊN CHẤM ĐIỂM Ở MẶT TIỀN (gần cửa chính, phía trong mép đường vài mét), không chấm ở giữa thửa sâu
  hoặc thửa méo: thứ tự số nhà lấy theo vị trí điểm chiếu lên đường. Điểm không được nằm trên mặt đường
  (polygon đường) và không cách tim đường dưới 0,5 m, nếu không Kiểm tra dữ liệu sẽ chặn.
- Khác thửa polygon: không có ranh thửa nên tool không dùng được cạnh mặt tiền và ranh chung giữa các thửa
  liền kề để tự sửa bên TRÁI/PHẢI. Thửa ở góc đường, ở chỗ đường rẽ nhánh dễ bị xếp sai bên hơn; cảnh báo
  "Thửa góc" trong canRaSoat với điểm chỉ dựa vào khoảng cách tới hai đường. Nên rà các vị trí này.
- Thử trên dữ liệu mẫu 345 thửa (chuyển mỗi thửa thành một điểm bên trong thửa): đường polygon lệch 13 số
  do 2 thửa đổi bên (1 thửa góc, 1 thửa ở chỗ đường chữ T); tim đường lệch 3 số. Các thửa còn lại trùng.

GIỮ SỐ NHÀ CÓ SẴN (trường soNhaCu, tùy chọn)
- Thêm trường soNhaCu vào lớp thửa, chỉ điền cho căn đã có số nhà thật cần giữ; căn khác để trống.
  Không có trường này hoặc để trống toàn bộ thì tool đánh số như bình thường.
- Giá trị: số nguyên, vd 65 (đường chính); hẻm ghi 236/15 hoặc 15. Số kiểu 7A, 1B chưa hỗ trợ.
- Cách đánh (dồn đầu): chiều đánh vẫn theo 4 hướng / miệng hẻm như trên. Mỗi bên đi từ điểm đầu,
  căn có soNhaCu giữ nguyên số làm mốc, các căn khác nhận số kế tiếp cùng chẵn/lẻ:
    10 căn bên lẻ, căn thứ 5 có soNhaCu = 65 -> 1, 3, 5, 7, 65, 67, 69, 71, 73, 75
    (9 → 63 để trống). Có nhiều mốc thì làm lần lượt từng đoạn giữa hai mốc.
- Tool không tự lật chiều (muốn lật thì dùng Đảo chiều…) và không ép số. Tuyến có mốc lỗi thì GIỮ SỐ TOOL ĐÁNH như bình thường
  cho cả tuyến, lý do ghi vào canRaSoat:
    "soNhaCu 64 là số chẵn nhưng thửa ở bên lẻ (trái)"     -> số cũ đánh theo chiều ngược lại;
    "soNhaCu 21 đứng sau mốc 65: ngược chiều đánh số"        -> số cũ đánh theo chiều ngược lại;
    "soNhaCu 3: không đủ số cho 2 thửa đứng trước"            -> số cũ sai hoặc thiếu chỗ;
    "soNhaCu 21 trùng mốc 21" / "soNhaCu '7A' không phải số nguyên dương";
    "soNhaCu chưa áp dụng: tuyến có mốc lỗi"                  -> mốc đúng nhưng tuyến có mốc khác lỗi.
- Trường soNhaCu được giữ trong file kết quả để đối chiếu với soNha_ht.

5. PHIÊN BẢN
HAPGIS v1.6.3
Tác giả: Phạm Gia Hào

6. PHẠM VI KIỂM THỬ
Phiên bản 1.6.3 đã được kiểm thử trên bộ dữ liệu hiện tại của dự án (Phong Điền, Châu Văn Liêm).
Một số hình học đặc biệt như vòng xuyến / vòng xoay chưa được kiểm thử đầy đủ.
Nhánh đánh hẻm có kiểm thử tổng hợp cho nhiều hướng, hẻm rẽ góc/chữ U, mạng phân nhánh,
hai đầu thông đường, polygon nhiều mảnh liền nhau, tọa độ lớn, lỗi hình học/miệng hẻm và xuất GPKG/Shapefile.
Chế độ tim đường (thử nghiệm) có kiểm thử tổng hợp cho đường thẳng, đường cong, chữ L, nhiều góc xoay,
tim vẽ ngược chiều, tim nhiều đoạn, thửa lấn mặt đường, các lỗi tim và chạy từ GPKG/Shapefile.
Quan hệ hai trường được kiểm thử với 10 hẻm cùng đường cha, trùng tên Hẻm 1 ở hai đường,
Unicode/hoa thường, schema lệch và cô lập lỗi hình học ngoài phạm vi chọn.

Tham khảo hệ tọa độ/đơn vị:
- pyproj CRS: https://pyproj4.github.io/pyproj/stable/api/crs/crs.html
- EPSG Geodetic Parameter Dataset: https://epsg.org/

============================================================
HAPGIS | House Address Processing GIS
GIS FOR BETTER CITIES
============================================================
