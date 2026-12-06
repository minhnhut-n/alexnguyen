=======================================================
Quy trình tổng quát thiết lập và vận hành Device Driver
=======================================================

.. rubric:: Giới thiệu

Dù phát triển *driver* cho vi điều khiển trần (*bare-metal* / *RTOS*) hay hệ điều hành nhúng (như *Embedded Linux*), vòng đời thiết lập và vận hành của bất kỳ **device driver** nào cũng xoay quanh **6 giai đoạn chuẩn** để đưa phần cứng từ trạng thái tĩnh sang trạng thái sẵn sàng phục vụ ứng dụng.

* **Độc lập phần cứng cụ thể:** Quy trình áp dụng chung cho mọi ngoại vi (cảm biến, bộ nhớ ngoài, màn hình, bộ thu phát, bộ chuyển đổi ADC/DAC...) trên các bus phổ biến như ``SPI``, ``I2C``, ``UART``, ``PCIe`` hoặc ``USB``.
* **Tách bạch hai pha:** Phân tách rõ pha *khởi tạo & ràng buộc phần cứng* (chạy một lần khi *boot* hoặc *probe*) với pha *trao đổi dữ liệu & phục hồi lỗi* (chạy liên tục trong lúc vận hành).
* **Dựa trên đặc tả kỹ thuật:** Mọi ràng buộc về thứ tự lệnh, độ trễ ổn định nguồn/xung và quyền truy cập thanh ghi đều được suy ra trực tiếp từ *datasheet* của linh kiện.

.. code-block:: text

   [1. Hardware & Bus] --> [2. Reset & Wake-up] --> [3. ID & Probing]
                                                             |
                                                             v
   [6. Runtime I/O]   <-- [5. Enable & Register] <-- [4. Register Config]

---

.. rubric:: 1. Chuẩn bị tài nguyên và Đường truyền vật lý (Hardware & Bus Binding)

Trước khi giao tiếp được với thiết bị ngoại vi, hệ thống phải mở thông đường dẫn vật lý và logic từ *CPU* tới thiết bị đó.

* **Cấp nguồn và xung nhịp (*Power & Clock*):** Bật nguồn cho ngoại vi và cấp *clock* cho bộ điều khiển bus trên *CPU*/*SoC*. Nếu chưa cấp *clock*, mọi thao tác đọc/ghi thanh ghi của bộ điều khiển bus đều vô hiệu hoặc gây treo hệ thống (*bus fault*).
* **Ánh xạ chân và ghép kênh (*Pinmux & GPIO*):** Cấu hình các chân vật lý sang đúng chức năng ngoại vi (``SPI``, ``I2C``, ``UART``...), thiết lập chiều vào/ra, điện trở kéo (``pull-up`` / ``pull-down``) và tốc độ chuyển mạch (*slew rate*).
* **Khởi tạo bộ điều khiển bus (*Bus Controller Init*):** Thiết lập thông số truyền thông gồm tốc độ *baud*/*clock*, cực tính và pha xung (``CPOL``/``CPHA``), độ rộng khung dữ liệu và thứ tự truyền bit (``MSB``/``LSB``).

.. warning::

   Luôn kiểm tra tương thích mức điện áp logic giữa *CPU*/*SoC* và thiết bị ngoại vi (ví dụ ``1.8V``, ``3.3V`` hoặc ``5V``) trước khi cấp nguồn và kích hoạt chân giao tiếp để tránh hư hỏng phần cứng.

---

.. rubric:: 2. Khởi động lại và Đánh thức thiết bị (Reset & Wake-up)

Phần cứng ngoại vi cần được đưa về trạng thái mặc định xác định trước khi nạp cấu hình mới.

* **Reset phần cứng hoặc phần mềm:** Tác động chân *reset* vật lý (nếu thiết bị có chân chuyên dụng) hoặc gửi lệnh *software reset* qua bus.
* **Thoát trạng thái tiết kiệm điện (*Power-up / Exit Sleep*):** Đánh thức khối dao động nội (*internal oscillator*) và mạch tạo áp/ổn áp bên trong thiết bị.
* **Tuân thủ thời gian ổn định (*Timing Constraints*):** Chờ đủ khoảng trễ tối thiểu theo *datasheet* để điện áp và xung nhịp nội ổn định hoàn toàn trước khi gửi lệnh tiếp theo.

---

.. rubric:: 3. Nhận diện và Kiểm tra tương thích (Identification & Probing)

*Driver* xác nhận đúng phần cứng đang gắn trên bus và kiểm tra tình trạng sẵn sàng trước khi nạp cấu hình sâu.

* **Đọc định danh (*Device ID / Signature*):** Đọc thanh ghi định danh (thường gọi là ``WHO_AM_I``, ``CHIP_ID``, ``DEVICE_ID`` hoặc ``REVISION``) để xác nhận thiết bị phản hồi đúng địa chỉ và đúng dòng chip hỗ trợ.
* **Kiểm tra trạng thái bận hoặc lỗi (*Status Check*):** Đọc thanh ghi cờ trạng thái để bảo đảm thiết bị không kẹt ở cờ lỗi và đã hoàn tất quá trình tự khởi tạo nội bộ (*self-init* / *boot*).

---

.. rubric:: 4. Cấu hình tham số vận hành (Register & Feature Configuration)

Đây là giai đoạn nạp toàn bộ thông số hoạt động cho thiết bị thông qua các thanh ghi điều khiển.

* **Chế độ hoạt động (*Operating Mode*):** Lựa chọn chế độ làm việc (bình thường, tiết kiệm điện, đo liên tục hay kích hoạt đơn lẻ, tần số lấy mẫu, độ phân giải...).
* **Định dạng dữ liệu (*Data Format*):** Quy định cách đóng gói và diễn giải dữ liệu trao đổi (độ rộng bit, thứ tự byte *endianness*, chuẩn mã hóa).
* **Ngắt và bộ đệm (*Interrupts & FIFO / DMA*):** Cấu hình điều kiện phát sinh ngắt (khi có dữ liệu mới, khi truyền xong, khi tràn bộ đệm hoặc gặp lỗi) và thiết lập cơ chế truyền khối lượng lớn qua ``FIFO`` hoặc ``DMA`` nếu cần.

---

.. rubric:: 5. Kích hoạt hoạt động và Đăng ký vào hệ thống (Enable & Registration)

Sau khi toàn bộ tham số đã chốt xong, *driver* mới mở cổng cho thiết bị chạy thực tế và cung cấp giao diện cho tầng trên.

* **Bật ngoại vi (*Enable Output / Start Engine*):** Ghi bit kích hoạt trong thanh ghi điều khiển để thiết bị bắt đầu thu thập dữ liệu, phát tín hiệu hoặc xuất ngõ ra.
* **Cung cấp giao diện cho tầng trên (*API / OS Interface*):** Trên *bare-metal*, đóng gói thành các hàm chuẩn hóa (``init``, ``read``, ``write``, ``ioctl``, ``deinit``); trên hệ điều hành (như *Linux*), đăng ký thiết bị vào nhân (tạo *device node* trong ``/dev/``, thuộc tính ``sysfs`` hoặc gắn vào *subsystem* tương ứng).

---

.. rubric:: 6. Vận hành, Đồng bộ và Xử lý lỗi (Runtime I/O & Error Handling)

Khi *driver* đã đi vào vòng lặp vận hành chính, trọng tâm chuyển sang thông lượng, tính đồng bộ và khả năng phục hồi sự cố.

* **Trao đổi dữ liệu và đồng bộ (*Polling / Interrupt / DMA*):** Đọc hoặc ghi dữ liệu theo cơ chế thăm dò, ngắt phần cứng hoặc ``DMA``; sử dụng cơ chế khóa đồng bộ (*mutex*, *semaphore*, *spinlock*) khi nhiều luồng hoặc ngữ cảnh ngắt cùng truy cập tài nguyên.
* **Giám sát và phục hồi (*Fault Recovery*):** Kiểm tra các cờ lỗi phần cứng (tràn bộ đệm *overrun*, mất phản hồi *timeout*, sai *checksum*/*CRC*) và thực thi kịch bản đặt lại hoặc tái khởi tạo thiết bị khi xảy ra sự cố.

---

.. rubric:: Tổng hợp vòng đời 6 giai đoạn của Device Driver

.. list-table:: Tóm tắt các giai đoạn thiết lập và vận hành Device Driver
   :header-rows: 1
   :widths: 8 28 36 28

   * - Bước
     - Giai đoạn
     - Tác vụ cốt lõi
     - Điều kiện hoàn tất
   * - ``1``
     - *Hardware & Bus Binding*
     - Cấp nguồn, bật *clock*, cấu hình *pinmux* và thông số bộ điều khiển bus.
     - Đường truyền vật lý và bus sẵn sàng trao đổi khung dữ liệu.
   * - ``2``
     - *Reset & Wake-up*
     - Thực hiện *reset* cứng/mềm, đánh thức mạch nguồn và dao động nội.
     - Hết thời gian trễ ổn định theo đặc tả *timing*.
   * - ``3``
     - *Identification & Probing*
     - Đọc thanh ghi định danh (``ID``) và kiểm tra cờ trạng thái sẵn sàng.
     - Khớp mã thiết bị và không có cờ bận/lỗi.
   * - ``4``
     - *Register Configuration*
     - Thiết lập *mode*, định dạng dữ liệu, ngưỡng ngắt và bộ đệm ``FIFO``/``DMA``.
     - Toàn bộ thanh ghi cấu hình được nạp đúng thứ tự.
   * - ``5``
     - *Enable & Registration*
     - Bật bit kích hoạt ngoại vi và đăng ký giao diện *API*/*OS* cho tầng trên.
     - Ứng dụng có thể gọi hàm giao tiếp với thiết bị.
   * - ``6``
     - *Runtime I/O & Recovery*
     - Truyền nhận dữ liệu đồng bộ, xử lý ngắt và phục hồi khi phát sinh lỗi.
     - Dữ liệu truyền ổn định, lỗi được phát hiện và xử lý kịp thời.

---

.. rubric:: Quy tắc tra cứu nhanh trong mọi Datasheet

Để không bỏ sót bước bắt buộc nào khi đọc tài liệu của một linh kiện bất kỳ, hãy tra cứu trực tiếp 4 phần cốt lõi sau:

**1. Power-up / Reset Sequence & Timing**

* Xác định thứ tự cấp nguồn giữa các đường điện áp (nếu có nhiều miền nguồn), độ rộng xung *reset* tối thiểu và các mốc thời gian chờ bắt buộc sau *reset* hoặc sau lệnh đánh thức.

**2. State Diagram / Operating Modes**

* Xác định các trạng thái hoạt động của thiết bị (*Sleep*, *Standby*, *Idle*, *Active*...) và điều kiện chuyển trạng thái; nhiều thanh ghi cấu hình chỉ cho phép ghi khi thiết bị đang ở trạng thái *Standby* hoặc *Idle*.

**3. Register Map & Bit Descriptions**

* Kiểm tra địa chỉ thanh ghi, giá trị mặc định sau *reset* (*reset value*), quyền truy cập (``R``, ``W``, ``R/W``, ``W1C`` — ghi ``1`` để xóa cờ) và giữ nguyên giá trị mặc định cho các bit *reserved*.

**4. Application / Initialization Flow Chart**

* Đối chiếu sơ đồ luồng khởi tạo mẫu để bảo đảm thứ tự nạp thanh ghi từ lúc cấp nguồn đến khi bắt đầu truyền nhận dữ liệu tuân thủ đúng ràng buộc phần cứng.

.. tip::

   Khi triển khai *driver* mới, luôn kiểm thử theo từng chặng từ bước ``1`` đến bước ``3`` (đọc thành công thanh ghi định danh hoặc cờ trạng thái) trước khi viết logic cấu hình nâng cao và tối ưu ``DMA``/ngắt ở bước ``4``–``6``.

---

.. rubric:: Tóm tắt nhanh

* Mọi *device driver* đều đi qua 6 bước tuần tự: **Chuẩn bị bus** -> **Reset & đánh thức** -> **Nhận diện** -> **Cấu hình thanh ghi** -> **Kích hoạt & đăng ký** -> **Vận hành & phục hồi lỗi**.
* Luôn tuân thủ thứ tự chuyển trạng thái và thời gian trễ ổn định trong *datasheet* trước khi nạp thanh ghi cấu hình.
* Tách biệt rõ lớp giao tiếp bus cấp thấp với lớp logic điều khiển thiết bị để dễ tái sử dụng *driver* giữa nhiều nền tảng vi điều khiển hoặc hệ điều hành.