Thông tin các thanh ghi trên ST7735
===================================

.. rubric:: Giới thiệu

Tài liệu này tổng hợp các nhóm thanh ghi cấu hình trên chip điều khiển màn hình TFT LCD **ST7735** (``FRMCTR``, ``INVCTR``, ``PWCTR``, ``GMCTR``, ``VMCTR``, ``DISSET``), cách đọc ký hiệu lưu đồ (*Flow Chart Legend*) trong *datasheet* và ví dụ chuỗi khởi tạo (*init sequence*) truyền qua giao tiếp SPI từ vi điều khiển (*MCU*).

* **Thanh ghi cấu hình (Control Registers):** Lưu thông số vận hành của *driver* như tần số quét khung hình, cực tính đảo tín hiệu, điện áp nguồn nội, đường cong *gamma* và điện áp ``VCOM``.
* **Bộ nhớ đồ họa (``GRAM``):** Lưu dữ liệu màu của từng điểm ảnh (*pixel*), tách biệt hoàn toàn với các thanh ghi cài đặt thông số điều khiển.
* **Giao tiếp SPI 4 dây:** Mỗi lệnh được gửi khi chân điều khiển lệnh/dữ liệu ở mức thấp (``DC = 0``), theo sau là các byte tham số nối tiếp (``DC = 1``).

.. code-block:: text

   +-------------+      DC=0 (Command)        +-----------------------------------+
   | MCU / Host  | -------------------------> | ST7735 Controller                 |
   | (STM32F103) |      DC=1 (Parameters)     |  - Control Registers (FRMCTR...)  |
   +-------------+ -------------------------> |  - GRAM (Pixel color data)        |
                                              +-----------------------------------+
                                                             |
                                                             v
                                              +-----------------------------------+
                                              | TFT Panel Scan (Lines & Frames)   |
                                              +-----------------------------------+

----

.. rubric:: 1. FRMCTR — Frame Rate Control (0xB1, 0xB2, 0xB3)

Nhóm thanh ghi ``FRMCTR`` điều khiển tần số quét khung hình (*frame rate*, đơn vị ``Hz``) theo từng chế độ hiển thị, thông qua số chu kỳ xung trên mỗi dòng (*line*) và các khoảng *front porch* / *back porch*.

**1.1. Các thanh ghi trong nhóm FRMCTR**

* ``FRMCTR1`` (``0xB1``): Điều khiển tần số quét ở chế độ bình thường đầy đủ màu (*normal mode / full colors*).
* ``FRMCTR2`` (``0xB2``): Điều khiển tần số quét ở chế độ tiết kiệm điện 8 màu (*idle mode / 8 colors*).
* ``FRMCTR3`` (``0xB3``): Điều khiển tần số quét ở chế độ hiển thị một phần đầy đủ màu (*partial mode + full colors*).

**1.2. Cấu trúc tham số và công thức tần số quét**

Trong *datasheet* (ví dụ ``FRMCTR1``), chuỗi tham số gồm các byte cấu hình các trường như ``RTNA`` (số chu kỳ xung điều chỉnh độ dài một dòng), ``FPA`` (*front porch*) và ``BPA`` (*back porch*); một số tham số/bit dự phòng hoặc tùy biến thể có thể không dùng tới (*don't care*).

.. code-block:: text

   Frame Rate (Hz) = f_OSC / ((RTNA + 20) * (LINE + FPA + BPA))

* ``f_OSC``: Tần số dao động nội của mạch quét trên *driver* (tùy cấu hình / biến thể IC, ví dụ ``333 kHz``).
* ``RTNA``: Tham số thời gian trên mỗi dòng quét, cộng thêm hằng số bù ``20`` chu kỳ theo công thức chuẩn của ``ST7735``.
* ``LINE + FPA + BPA``: Tổng số dòng quét hiệu dụng gồm số dòng hiển thị (``LINE``) cộng với *front porch* (``FPA``) và *back porch* (``BPA``) trong một khung hình.

.. note::

   Khi thay đổi ``RTNA``, ``FPA`` hoặc ``BPA`` trong ``FRMCTR1`` (``0xB1``), tần số khung hình thay đổi trực tiếp: tăng mẫu số làm giảm tần số quét (giảm công suất động nhưng có thể tăng nhấp nháy nếu quá thấp), giảm mẫu số làm tăng tần số quét. Một số biến thể như ``ST7735S`` có công thức hệ số/dòng riêng trong *datasheet*; luôn đối chiếu đúng mã IC thực tế.


**Thứ tự điều khiển** frame rate, từ vi điều khiển MCU
(1)lệnh -> 
Các lệnh được gửi tới chip màn hình

(2)cài đặt thông số -> 
Các bộ thông số được gửi ngay say command

(3)hiển thị -> 
Xuất thông tin lên màn hình

(4)hành động -> 
Những xử lý khác trong VXL của Board LCD

(5)mode -> 
Các chế độ của màn hình, ví dụ (quét một phần/ quét toàn phần/ tiết kiệm điện/ giảm màu,...)

(6)truyền dữ liệu tuần tự (quét cho line tiếp theo)
Tuần tự như vậy dữ liệu được đẩy lên ST7735

**FRMCTL2** --> Parameter (được ghi đè liên tục và đẩy vào VXL liên tục)


----

.. rubric:: 2. INVCTR — Display Inversion Control (0xB4)

Thanh ghi ``INVCTR`` (``0xB4``) cấu hình kiểu đảo cực tính tín hiệu điều khiển tấm nền LCD (ví dụ đảo theo *line*, theo *frame*, hoặc theo điểm ảnh tùy chế độ hoạt động).

* **Tác dụng thực tế:** Giảm hiện tượng nhấp nháy (*flicker*), sọc nhiễu hoặc lưu ảnh (*ghosting*) trên tấm nền TFT.
* **Phân biệt:** Khác với lệnh đảo màu dữ liệu *pixel* trong bộ nhớ (``INVOFF`` ``0x20`` / ``INVON`` ``0x21``).

----

.. rubric:: 3. PWCTR — Power Control (0xC0 đến 0xC4)

Nhóm thanh ghi ``PWCTR`` điều khiển mạch bơm áp, mạch ổn áp nội và dòng cấp cho các tầng *driver* / *op-amp* để tạo mức điện áp thiên áp phù hợp cho tấm nền.

.. list-table:: Các thanh ghi nguồn chính trên ST7735
   :header-rows: 1
   :widths: 18 14 68

   * - Thanh ghi
     - Mã Hex
     - Chức năng chính
   * - ``PWCTR1``
     - ``0xC0``
     - Cấu hình nguồn tham chiếu/điện áp chính và hệ số mạch tạo áp.
   * - ``PWCTR2``
     - ``0xC1``
     - Cấu hình mức điện áp cấp cho tầng tăng áp / nguồn phụ của *driver*.
   * - ``PWCTR3``
     - ``0xC2``
     - Điều chỉnh dòng/cấu hình mạch nguồn ở chế độ bình thường đầy đủ màu (*normal / full colors*).
   * - ``PWCTR4``
     - ``0xC3``
     - Điều chỉnh dòng/cấu hình mạch nguồn ở chế độ tiết kiệm điện 8 màu (*idle / 8 colors*).
   * - ``PWCTR5``
     - ``0xC4``
     - Điều chỉnh dòng/cấu hình mạch nguồn ở chế độ hiển thị một phần (*partial + full colors*).

----

.. rubric:: 4. GMCTR — Gamma Correction Characteristics Setting (0xE0, 0xE1)

Tấm nền LCD đảo cực tính điện áp luân phiên qua các chu kỳ quét để tránh phân cực tinh thể lỏng; do đó *gamma* được chia thành hai bảng cho hai cực tính:

* **Biến thể dương (``+``) — ``GMCTRP1`` (``0xE0``):** Hiệu chỉnh đường cong *gamma* cho các chu kỳ có cực tính dương (*positive polarity*).
* **Biến thể âm (``-``) — ``GMCTRN1`` (``0xE1``):** Hiệu chỉnh đường cong *gamma* cho các chu kỳ có cực tính âm (*negative polarity*).

.. tip::

   Cấu hình đồng bộ cả ``GMCTRP1`` (``0xE0``) và ``GMCTRN1`` (``0xE1``) giúp thang xám và độ tương phản đều nhau giữa hai nửa chu kỳ đảo cực, hạn chế ám màu hoặc lệch sắc.

----

.. rubric:: 5. VMCTR — VCOM Control (0xC5) và DISSET — Display Function Set (0xB6)

* ``VMCTR1`` (``0xC5``): Điều chỉnh điện áp chung ``VCOM`` của điện cực đối diện trên tấm nền, giúp tối ưu độ tương phản, giảm nhấp nháy (*flicker*) và hạn chế bóng mờ khi đổi hình.
* ``DISSET5`` (``0xB6``): Thiết lập tham số vận hành hiển thị cấp thấp của khối điều khiển (thường nạp theo mảng tham số chuẩn của từng *panel* trong chuỗi khởi tạo *init sequence*).

----

.. rubric:: 6. Đọc lưu đồ Legend và mô hình nạp tham số

Trong mục *Flow Chart* của *datasheet* Sitronix, khung *Legend* liệt kê các ký hiệu hình học đại diện cho từng loại thành phần trong lưu đồ:

* **Command:** Mã lệnh gửi tới ``ST7735`` (chân ``DC`` ở mức thấp).
* **Parameter:** Các byte tham số đi ngay sau lệnh (chân ``DC`` ở mức cao).
* **Action:** Hành động xử lý/cập nhật nội bộ của *driver* sau khi nhận đủ lệnh và tham số.
* **Mode:** Chế độ hoạt động của màn hình (*normal*, *idle*, *partial*, hướng quét hoặc định dạng màu).
* **Display:** Khối / trạng thái điều khiển xuất hình ảnh ra tấm nền.
* **Sequential transfer:** Truyền nối tiếp tuần tự từng byte/tham số hoặc dữ liệu theo thứ tự.

.. warning::

   Tham số của các thanh ghi cấu hình như ``FRMCTR1``/``FRMCTR2`` nạp vào **thanh ghi cấu hình (control register)** trên chip ``ST7735`` để đặt chế độ và thời gian quét, **không nạp vào ``GRAM``**. ``GRAM`` lưu dữ liệu màu *pixel* (qua lệnh ghi bộ nhớ như ``RAMWR`` ``0x2C``).

.. code-block:: text

   [MCU] --(1. Command: e.g. FRMCTR2 0xB2)--> [ST7735: Decode Command]
   [MCU] --(2. Sequential Parameters)---------> [ST7735: Load Control Register]
   [ST7735] --(3. Action & Mode Apply)-------> [Active Mode Timing / Scan]

----

.. rubric:: 7. Bảng tổng hợp các nhóm thanh ghi

.. list-table:: Bảng tra cứu nhanh các thanh ghi cấu hình trên ST7735
   :header-rows: 1
   :widths: 15 16 20 49

   * - Nhóm
     - Thanh ghi
     - Địa chỉ Hex
     - Vai trò cốt lõi
   * - ``FRMCTR``
     - ``FRMCTR1`` / ``2`` / ``3``
     - ``0xB1`` / ``0xB2`` / ``0xB3``
     - Đặt thông số thời gian dòng/porch để tính tần số quét theo chế độ.
   * - ``INVCTR``
     - ``INVCTR``
     - ``0xB4``
     - Đặt kiểu đảo cực tính tín hiệu điều khiển tấm nền chống *flicker*.
   * - ``PWCTR``
     - ``PWCTR1`` .. ``PWCTR5``
     - ``0xC0`` .. ``0xC4``
     - Điều khiển mạch tạo áp và dòng cấp cho các chế độ hiển thị.
   * - ``GMCTR``
     - ``GMCTRP1`` / ``GMCTRN1``
     - ``0xE0`` / ``0xE1``
     - Cân chỉnh đường cong *gamma* cho cực tính dương (``+``) và âm (``-``).
   * - ``VMCTR``
     - ``VMCTR1``
     - ``0xC5``
     - Chỉnh mức điện áp ``VCOM`` tối ưu tương phản và giảm bóng mờ.
   * - ``DISSET``
     - ``DISSET5``
     - ``0xB6``
     - Cấu hình tham số vận hành hiển thị cấp thấp trong *init sequence*.

----

.. rubric:: 8. Ví dụ mã nguồn C chuỗi khởi tạo đầy đủ

Đoạn mã dưới đây minh họa hàm ``st7735_init_registers()`` nạp lần lượt các thanh ghi ``FRMCTR1``–``3``, ``INVCTR``, ``DISSET5``, ``PWCTR1``–``5``, ``VMCTR1``, ``GMCTRP1`` và ``GMCTRN1``.

.. code-block:: c

   #include <stdint.h>

   /* Khai báo hàm gửi 1 byte lệnh (DC = LOW) và 1 byte tham số (DC = HIGH) */
   extern void st7735_write_cmd(uint8_t cmd);
   extern void st7735_write_data(uint8_t data);
   extern void st7735_delay_ms(uint32_t ms);

   /* Địa chỉ lệnh cấu hình trên ST7735 */
   #define ST7735_SWRESET   0x01
   #define ST7735_SLPOUT    0x11
   #define ST7735_COLMOD    0x3A
   #define ST7735_DISPON    0x29

   #define ST7735_FRMCTR1   0xB1
   #define ST7735_FRMCTR2   0xB2
   #define ST7735_FRMCTR3   0xB3
   #define ST7735_INVCTR    0xB4
   #define ST7735_DISSET5   0xB6

   #define ST7735_PWCTR1    0xC0
   #define ST7735_PWCTR2    0xC1
   #define ST7735_PWCTR3    0xC2
   #define ST7735_PWCTR4    0xC3
   #define ST7735_PWCTR5    0xC4
   #define ST7735_VMCTR1    0xC5

   #define ST7735_GMCTRP1   0xE0
   #define ST7735_GMCTRN1   0xE1

   static void st7735_send_list(const uint8_t *buf, uint8_t len)
   {
       for (uint8_t i = 0; i < len; i++) {
           st7735_write_data(buf[i]);
       }
   }

   void st7735_init_registers(void)
   {
       /* 1. Thoát chế độ ngủ và chờ mạch nguồn ổn định */
       st7735_write_cmd(ST7735_SLPOUT);
       st7735_delay_ms(120);

       /* 2. FRMCTR1 / FRMCTR2 / FRMCTR3: Tần số quét theo từng chế độ */
       st7735_write_cmd(ST7735_FRMCTR1);
       static const uint8_t frmctr1_params[] = { 0x01, 0x2C, 0x2D };
       st7735_send_list(frmctr1_params, sizeof(frmctr1_params));

       st7735_write_cmd(ST7735_FRMCTR2);
       static const uint8_t frmctr2_params[] = { 0x01, 0x2C, 0x2D };
       st7735_send_list(frmctr2_params, sizeof(frmctr2_params));

       st7735_write_cmd(ST7735_FRMCTR3);
       static const uint8_t frmctr3_params[] = {
           0x01, 0x2C, 0x2D, /* Normal mode trong partial mode */
           0x01, 0x2C, 0x2D  /* Idle mode trong partial mode */
       };
       st7735_send_list(frmctr3_params, sizeof(frmctr3_params));

       /* 3. INVCTR: Kiểu đảo cực tính điều khiển tấm nền */
       st7735_write_cmd(ST7735_INVCTR);
       st7735_write_data(0x07);

       /* 4. DISSET5: Tham số hiển thị cấp thấp */
       st7735_write_cmd(ST7735_DISSET5);
       static const uint8_t disset5_params[] = { 0x15, 0x02 };
       st7735_send_list(disset5_params, sizeof(disset5_params));

       /* 5. PWCTR1 .. PWCTR5: Điều khiển nguồn nội cho các chế độ */
       st7735_write_cmd(ST7735_PWCTR1);
       static const uint8_t pwctr1_params[] = { 0xA2, 0x02, 0x84 };
       st7735_send_list(pwctr1_params, sizeof(pwctr1_params));

       st7735_write_cmd(ST7735_PWCTR2);
       st7735_write_data(0xC5);

       st7735_write_cmd(ST7735_PWCTR3);
       static const uint8_t pwctr3_params[] = { 0x0A, 0x00 };
       st7735_send_list(pwctr3_params, sizeof(pwctr3_params));

       st7735_write_cmd(ST7735_PWCTR4);
       static const uint8_t pwctr4_params[] = { 0x8A, 0x2A };
       st7735_send_list(pwctr4_params, sizeof(pwctr4_params));

       st7735_write_cmd(ST7735_PWCTR5);
       static const uint8_t pwctr5_params[] = { 0x8A, 0xEE };
       st7735_send_list(pwctr5_params, sizeof(pwctr5_params));

       /* 6. VMCTR1: Điều chỉnh điện áp VCOM */
       st7735_write_cmd(ST7735_VMCTR1);
       st7735_write_data(0x0E);

       /* 7. GMCTRP1 (+ variant) và GMCTRN1 (- variant): Hiệu chỉnh Gamma */
       st7735_write_cmd(ST7735_GMCTRP1);
       static const uint8_t gmctrp1_params[] = {
           0x02, 0x1C, 0x07, 0x12, 0x37, 0x32, 0x29, 0x2D,
           0x29, 0x25, 0x2B, 0x39, 0x00, 0x01, 0x03, 0x10
       };
       st7735_send_list(gmctrp1_params, sizeof(gmctrp1_params));

       st7735_write_cmd(ST7735_GMCTRN1);
       static const uint8_t gmctrn1_params[] = {
           0x03, 0x1D, 0x07, 0x06, 0x2E, 0x2C, 0x29, 0x2D,
           0x2E, 0x2E, 0x37, 0x3F, 0x00, 0x00, 0x02, 0x10
       };
       st7735_send_list(gmctrn1_params, sizeof(gmctrn1_params));

       /* 8. Định dạng màu 16-bit RGB565 và bật hiển thị */
       st7735_write_cmd(ST7735_COLMOD);
       st7735_write_data(0x05);
       st7735_delay_ms(10);

       st7735_write_cmd(ST7735_DISPON);
       st7735_delay_ms(100);
   }

----

.. rubric:: Tóm tắt nhanh

* ``FRMCTR1``/``2``/``3`` (``0xB1``–``0xB3``) điều khiển tần số quét theo từng chế độ; ``INVCTR`` (``0xB4``) điều khiển đảo cực tính quét.
* ``PWCTR1``–``5`` (``0xC0``–``0xC4``) và ``VMCTR1`` (``0xC5``) quản lý nguồn nội và ``VCOM``; ``GMCTRP1`` (``0xE0``) và ``GMCTRN1`` (``0xE1``) chỉnh *gamma* hai cực tính.
* Luôn gửi *command* trước rồi mới gửi *parameter* tuần tự vào thanh ghi cấu hình; giữ ``GRAM`` riêng cho dữ liệu màu *pixel*.

----

.. rubric:: Tài liệu tham khảo

* Sitronix ``ST7735`` *Single-Chip TFT-LCD Controller/Driver Datasheet* (mục *Command Descriptions*, *Frame Rate Control*, *Power Control*, *Gamma* và *Flow Chart* *Legend*).