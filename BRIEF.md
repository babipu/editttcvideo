# BRIEF – Hoàn thiện phim "A LITTLE WARMTH. A BIGGER HOPE."

Bản cắt thô `rough_v2.mp4` (3:22) ĐÃ ĐƯỢC DUYỆT. Không thay đổi thứ tự hay độ dài các cảnh trong đó.
Làm lần lượt từng BƯỚC bên dưới. Xong mỗi bước thì DỪNG, báo ngắn gọn và chờ mình duyệt rồi mới sang bước sau.

## Quy tắc chung (để tiết kiệm token)
- KHÔNG mở ảnh, khung hình hay contact sheet để xem. Mình sẽ tự xem file xuất ra.
- Mỗi bước viết một script và chạy một lần. Trả lời ngắn, không in bảng dài ra chat.
- Footage gốc nằm trong `aTSV Charity 2026/`: không sửa, không ghi đè.
- Mọi file xuất ra đều phải đưa lên GitHub để mình tải về: file nhỏ thì commit, video thì đính kèm vào GitHub Release, rồi gửi link cho mình.
- Timecode luôn ghi dạng `m:ss` (ví dụ `0:41`), KHÔNG dùng dạng khung hình.

## Thay đổi timeline: thêm cảnh bản đồ ở đầu phim
Thêm một cảnh bản đồ dài **6 giây** vào TRƯỚC rough_v2 (chi tiết ở Bước 3).
Vì vậy toàn bộ rough_v2 lùi lại 6 giây: giây `0:00` của rough_v2 sẽ thành `0:06` của phim.
Thêm khung kết gây quỹ dài 8 giây vào SAU rough_v2 (Bước 3e). Tổng thời lượng phim khoảng 3:36.
**Mọi timecode từ Bước 1 trở đi đều tính theo timeline mới này.**

---

## BƯỚC 1: Bảng thời gian voice-over (mình sẽ tự thu VO bằng ElevenLabs)
Tạo file `VO_TIMING.md`, là một bảng Markdown để mình đọc trực tiếp trên GitHub. Mỗi dòng là MỘT đoạn VO ngắn, khoảng 1–2 câu, KHÔNG phải cả act.

Các cột của bảng:
| Tên file VO | Bắt đầu | Kết thúc | Khung trống (giây) | Lời VO (nguyên văn) | Số từ | Đọc ước tính (giây) | Cảnh đang chiếu |

Quy tắc chia đoạn:
- Lời VO lấy NGUYÊN VĂN từ phần PHỤ LỤC A bên dưới, chia theo câu. Không sửa chữ.
- Tên file VO đặt theo thứ tự: `vo_01`, `vo_02`, ... Mình sẽ xuất từ ElevenLabs đúng các tên này.
- Thời gian đọc ước tính = số từ ÷ 2.5. Mỗi đoạn VO phải nằm gọn trong khung trống, chừa ít nhất 0.5 giây đệm ở mỗi đầu.
- Đặt VO vào chỗ không có ai đang nói trong cảnh. Không để VO đè lên đoạn phỏng vấn các em (Act 2) hay khoảnh khắc trao áo có tiếng thật (Act 3).
- Không có VO trong cảnh bản đồ (0:00–0:06).
- Cột "Cảnh đang chiếu" mô tả ngắn, lấy từ tên file hoặc edl. Không mở hình ra xem.

Thêm một bảng thứ hai trong cùng file, tên **"Chữ trên màn hình"**, gồm các cột: | Bắt đầu | Kết thúc | Chữ | Lấy nguyên văn từ PHỤ LỤC B |

Bước này chỉ tạo bảng, không render video.

## BƯỚC 2: Chỉnh màu
- Màu theo phong cách phim tài liệu: tự nhiên, ấm, hơi earthy. Trung tính hơi ấm, không vàng quá, da người phải tự nhiên. Tương phản vừa phải, saturation giảm nhẹ.
- Đồng bộ màu giữa các clip quay từ máy hoặc điện thoại khác nhau. Không để clip nào lệch rõ so với các clip xung quanh.
- Dùng ffmpeg (eq / colorbalance / curves, hoặc tạo một LUT .cube rồi áp cho toàn phim). Render từ file gốc.
- Xuất `graded_v1.mp4` và 3 ảnh so sánh trước/sau (`compare_1.jpg` ... `compare_3.jpg`, mỗi ảnh ghép trái là trước, phải là sau) ở 3 act khác nhau. Mình tự xem, bạn KHÔNG mở các ảnh này.

## BƯỚC 3: Motion graphics (dùng Remotion)
**Font (BẮT BUỘC):** TẤT CẢ chữ trong phim đều dùng font adidas mình đã upload trong repo. "Tất cả" gồm tiêu đề, chữ từng act, nhãn bản đồ, phụ đề, lower-third và khung kết.
- Tìm mọi file `.ttf`/`.otf`/`.woff`/`.woff2` trong repo. Trước khi render, liệt kê tên font và các độ đậm tìm được.
- Dùng bản đậm (Bold/Black) cho tiêu đề và câu CTA. Dùng bản Regular/Light cho chữ act, phụ đề và nhãn.
- Kiểm tra font có đủ dấu tiếng Việt cho nhãn "TRÀ BỒNG, QUẢNG NGÃI". Nếu font thiếu dấu thì báo mình, KHÔNG tự đổi sang font khác.
- Nếu không tìm thấy font hoặc font không load được thì DỪNG và báo mình. KHÔNG được tự dùng font mặc định thay thế.

**Phong cách:** tối giản, ấm, chậm rãi. Chữ màu trắng ngà (#F5F0E6) hoặc vàng nắng nhạt, có bóng mờ rất nhẹ để đọc được trên mọi nền. Chữ hiện bằng fade kết hợp trượt nhẹ khoảng 20px. Mỗi đoạn chữ vào và ra trong khoảng 0.6–0.8 giây. Không dùng hiệu ứng giật, nảy mạnh hay nhấp nháy.

**3a. Cảnh bản đồ mở đầu (0:00–0:06):**
- 0:00–2:00 – bản đồ toàn bộ Việt Nam, nền tối ấm, đường viền mảnh màu kem.
- 2:00–4:00 – zoom mượt (ease-in-out) vào tỉnh Quảng Ngãi, tỉnh được tô sáng nhẹ.
- 4:00–6:00 – zoom tiếp vào Trà Bồng, một chấm ghim phát sáng nhẹ, nhãn "TRÀ BỒNG, QUẢNG NGÃI" hiện ra. Sau đó chuyển cảnh mềm (cross-dissolve) sang cảnh đường núi đầu tiên.
- BẮT BUỘC: bản đồ Việt Nam phải thể hiện quần đảo **Hoàng Sa** và **Trường Sa** thuộc Việt Nam.
- Dữ liệu bản đồ: dùng GeoJSON tỉnh của Việt Nam từ một nguồn tải được qua GitHub. Toạ độ Trà Bồng tra cứu chính xác. Nếu không tải được dữ liệu, DỪNG và báo mình để mình tự upload file bản đồ.

**3b. Tiêu đề phim:** "A LITTLE WARMTH. A BIGGER HOPE." hiện trên cảnh đường núi đầu tiên, ngay sau bản đồ. Giữ khoảng 4 giây.

**3c. Chữ từng act:** theo đúng bảng "Chữ trên màn hình" ở Bước 1.

**3d. Phụ đề phỏng vấn các em:** phụ đề tiếng Anh, chữ nhỏ ở cuối khung hình, style thống nhất. KHÔNG ghi tên các em. Nếu muốn có lower-third thì ghi ước mơ, ví dụ "Dream: teacher".

**3e. Khung kết (thêm vào cuối, khoảng 8 giây):** "LET'S KEEP THE WARMTH GOING." + "Be part of our next journey." + một ô QR để trống ghi `[QR CODE]` + "SCAN TO GIVE". Ô QR đặt đúng vị trí để sau này mình thay ảnh QR thật.

- Chỉ chèn số liệu (số áo, số em, mục tiêu quỹ) khi mình cung cấp. Chưa có thì để placeholder `[CẦN XÁC NHẬN]`.
- Render ghép motion lên `graded_v1.mp4`, xuất `motion_v1.mp4`.

## BƯỚC 4: Ghép âm thanh (khi mình đã upload VO và nhạc vào folder `audio/`)
- Ghép `vo_01`... vào đúng thời điểm "Bắt đầu" trong VO_TIMING.md.
- Nhạc nền: hạ khoảng 12dB khi có VO hoặc tiếng phỏng vấn (sidechain ducking). Giữ lại tiếng thật/tiếng môi trường ở Act 3. Nhạc fade in ở cảnh bản đồ và fade out ở khung kết.
- Chuẩn hoá âm lượng khoảng -16 LUFS. Xuất `final_v1.mp4`.

## BƯỚC 5: Xuất bản cuối
- `final_v1.mp4`: 1920x1080, 25fps, H.264 CRF 18, âm thanh AAC 320k.
- Kèm thêm `subtitles_en.srt` riêng.

---

## PHỤ LỤC A – Lời voice-over (nguyên văn từ concept.pptx bản cập nhật)
Phụ lục này là bản chuẩn. Nếu khác với pptx cũ hay script_table.csv cũ thì làm theo phụ lục này.

**Act 1 – The Journey**
Every day, we work hard to build our dreams, celebrate our achievements and create a better future. But beyond our everyday lives, there are people whose dreams are still waiting for a chance.

**Act 2 – The Little Lives**
Every child has a story. A dream. A future waiting to unfold. They may be young, but their dreams are just as big as ours. And sometimes, the smallest gestures of kindness can make their world a little brighter.

**Act 3a – Chuẩn bị quà**
KHÔNG có VO. Chỉ dùng nhạc và tiếng thật.

**Act 3b – Tặng quà**
We came with warm jackets, hoping to bring a little comfort to these children. But what we received in return was something far greater — their smiles, their excitement, and the reminder that kindness connects us all.

**Act 4 – Togetherness**
This journey reminds us that making a difference doesn't always require something extraordinary. It begins with people who care, hands willing to help, and hearts willing to share. When we come together, even the smallest contribution can create a meaningful impact.

**Act 5 – The Next Chapter**
We may not be able to change the whole world. But we can change someone's world. Through every helping hand, every shared moment and every act of kindness, we bring hope closer to those who need it.

## PHỤ LỤC B – Chữ trên màn hình
- Mở đầu: "A LITTLE WARMTH. A BIGGER HOPE."
- Act 1: "Somewhere beyond the mountains, there are little lives with big dreams."
- Act 2: "Every child deserves to feel safe, warm and loved."
- Act 3b (Tặng quà): "A simple gift. A meaningful moment."
- Act 4: "Together, we can make a difference."
- Act 5 (cuối Act 5, sau khi VO đọc xong): "Our journey doesn't end here. The next chapter starts with us."
- Khung kết: "LET'S KEEP THE WARMTH GOING." / "Be part of our next journey." / ô `[QR CODE]` / "SCAN TO GIVE"
