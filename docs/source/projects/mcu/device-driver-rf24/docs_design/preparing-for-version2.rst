Phân tích và đề xuất cải thiện driver RF24 trên STM32
=====================================================

.. rubric:: Giới thiệu

Tài liệu này chuyển hóa nội dung đánh giá driver RF24 từ ảnh chụp sang định dạng reStructuredText (``.rst``) chuẩn Sphinx/Read the Docs. Repo hiện tại gồm ``rf24-library/lib.c`` + ``lib.h`` (API blocking, polling, payload cố định 32 byte) và mẫu STM32F103 (``rf24_sample``), đáp ứng tốt demo 1-TX/1-RX ``"Hello World"`` nhưng chưa tối ưu cho các bài toán thực tế.

* **Điểm mạnh hiện tại:** Đã xử lý đúng ``TX_DS/MAX_RT`` + ``FLUSH_TX`` trong ``rf24_transmit``, ``RX_ADDR_P0 = TX_ADDR`` cho auto-ack, timeout ``100ms`` cho worst-case retry, và bộ macro thanh ghi đầy đủ trong ``lib.h``.
* **Điểm nghẽn chính:** SPI blocking/polling, payload cố định 32 byte, thiếu kiểm tra sự tồn tại của chip, và phân mảnh cấu hình phần cứng giữa các bản ``lib.h``.

.. code-block:: text

   [MCU / STM32F103]
     |-- SPI (blocking/polling) ---> [nRF24L01+ Radio]
     |-- CE / CSN (GPIO) ----------> [TX FIFO / RX FIFO (3 mức)]
     +-- IRQ (chưa tận dụng) ------> [EXTI Interrupt - đề xuất]

---

.. rubric:: 1. Bug và hạn chế hiện tại (ảnh hưởng mọi use case)

.. list-table:: Tổng hợp lỗi và mức độ ảnh hưởng của driver hiện tại
   :header-rows: 1
   :widths: 30 22 48

   - - Vấn đề
     - Vị trí
     - Ảnh hưởng
   - - Bỏ qua mã lỗi HAL SPI
     - Mọi ``HAL_SPI_Transmit/Receive``
     - Lỗi SPI im lặng — treo ngầm, không phát hiện được.
   - - Luôn gửi đủ 32 byte
     - ``rf24_transmit`` (dòng 162)
     - Gửi ``"Hello World\n"`` (12 byte) vẫn tốn 32 byte on-air — giảm throughput, tăng thời gian retry, tốn pin.
   - - Hard-code pipe 1 khi RX
     - ``rf24_rx_mode`` (dòng 205–220)
     - Không dùng được multi-pipe cho mạng star (nhiều node gửi về 1 hub).
   - - ``is_data_available(pipenum)`` chỉ đúng khi payload nằm đúng pipe được hỏi
     - Dòng 230–244
     - Payload ở pipe khác bị kẹt trong RX FIFO (3 mức) — chặn dữ liệu mới.
   - - Polling STATUS bằng SPI trong busy-loop 100ms
     - ``rf24_transmit`` (dòng 173–179)
     - CPU blocked hoàn toàn; mỗi vòng lặp là 1 SPI transaction riêng.
   - - ``HAL_Delay(2)`` blocking khi vào TX mode
     - Dòng 144
     - Chấp nhận được lúc init, lãng phí khi chuyển mode runtime.
   - - Không kiểm tra chip có tồn tại
     - ``rf24_init``
     - Không có ``is_chip_connected()`` (đọc ``SETUP_AW`` so sánh) — debug khó khi lỗi dây.
   - - SPI/GPIO hard-code bằng ``#define`` trong ``.c``
     - Dòng 6–11
     - Không port được sang board/MCU khác, không chạy được 2 module.

.. note::

   Khi rà soát driver hiện tại, hãy kiểm tra sớm các điểm gọi ``HAL_SPI_*`` và ``rf24_init`` trên phần cứng thực tế để tách biệt lỗi dây nối/nguồn (SPI/``SETUP_AW``) khỏi lỗi cấu hình RF (địa chỉ, kênh, data rate).

---

.. rubric:: 2. Đề xuất cải thiện theo từng use case

**2.1. Node cảm biến chạy pin (low-power) — quan trọng nhất**

* Thêm ``rf24_power_down()`` / ``rf24_power_up()``: set ``PWR_UP=0`` trong ``CONFIG`` giữa các lần gửi (datasheet: idle ~900nA vs ~11mA).
* Dùng IRQ pin + EXTI interrupt thay cho polling ``is_data_available()``: config bit ``MASK_RX_DR=0``, nối IRQ -> EXTI, MCU ngủ ``HAL_PWR_EnterSTOPMode``, wake khi có gói. Hiện driver đã define ``MASK_RX_DR``, ``RX_DR`` trong ``lib.h`` nhưng chưa dùng.
* Bỏ busy-loop trong ``rf24_transmit``, thay bằng chờ ngắt IRQ hoặc ``FIFO_STATUS.TX_EMPTY`` với timeout ngắn.

**2.2. Độ tin cậy cao (telemetry, điều khiển)**

* Tăng CRC lên 2 byte (đã đúng: ``rf24_crc_setting(1,2)``).
* Tune ARD theo data-rate: hiện ``rf24_autoAck_config(15,15)`` = ARD 4000µs. Ở 250kbps, 32 byte on-air ~1.4ms -> ARD 1500µs (giá trị 5) đủ và giảm ~2.6x chu kỳ retry; tốc độ retry hiện tại rất chậm.
* Thêm API đọc ``OBSERVE_TX`` (``PLOS_CNT/ARC_CNT``) + RPD (carrier detect, reg ``0x09`` — đã define ``CD`` nhưng không dùng) để đo chất lượng kênh, phục vụ channel hopping tự động khi WiFi nhiễu.

**2.3. Throughput cao (stream dữ liệu)**

* Thêm Dynamic Payload Length (đã define sẵn ``DYNPD``, ``FEATURE``, ``EN_DPL``, ``R_RX_PL_WID`` nhưng chưa implement): gửi đúng độ dài thực, tăng tốc độ hiệu dụng gấp ~2–3x với payload ngắn.
* Thêm ACK payload (``W_ACK_PAYLOAD``, ``EN_ACK_PAY``) cho giao thức bidirectional không cần reverse TX.
* Thêm API FIFO-level (``rf24_write_fifo``/``rf24_is_fifo_full``, TX FIFO sâu 3 mức) để stream liên tục không đợi ack từng gói, kèm ``RF24_2MBPS`` cho dữ liệu lớn.

**2.4. Độ trễ thấp (điều khiển RC, real-time)**

* Thêm chế độ no-ack broadcast: enable ``EN_DYN_ACK`` + lệnh ``W_TX_PAYLOAD_NOACK`` (``0xB0``) — gửi không chờ ack, không retry, latency ~1.5ms cố định.
* Giảm ARC xuống 3–5, ARD 250µs với payload ngắn.

**2.5. Mạng star (n TX -> 1 hub)**

* Mở rộng ``rf24_rx_mode`` sang pipes 0–5 (pipe 2–5 chỉ cần ghi LSB, comment ở dòng 210–216 cho thấy bạn đã hiểu — chỉ cần implement). Hiện ``rf24_sample`` dùng 1 pipe duy nhất.
* Sửa ``is_data_available`` thành ``uint8_t is_data_available(void)`` trả về số pipe có dữ liệu (đọc ``RX_P_NO`` từ ``STATUS`` — thông tin đã có sẵn ở dòng 233), hoặc nhận ``pipe*`` out-param.

**2.6. Tính portability và chất lượng code**

* Tách config phần cứng ra ``rf24_config.h`` riêng (SPI handle, CE/CS pin) hoặc dùng struct handle ``rf24_t`` — mục tiêu ``"modifiable declare"`` hiện nằm ngay đầu ``lib.c``, mỗi board phải sửa file driver.
* Gộp ``HAL_SPI_Transmit`` + ``HAL_SPI_Receive`` thành ``HAL_SPI_TransmitReceive`` (full-duplex, ít chi phí hơn, đúng chuẩn SPI của nRF24L01).
* Kiểm tra return ``HAL_OK``, thêm ``rf24_is_connected()``.
* Đồng bộ 2 bản ``lib.h``: ``rf24-library/lib.h`` (3.5KB, không doxygen) và ``rf24_sample/Core/Inc/lib.h`` (5.5KB, có doxygen) đã lệch nhau — nên đưa vào 1 thư mục dùng chung.

.. code-block:: c

   /* Ví dụ định hướng tách handle và kiểm tra kết nối phần cứng */
   typedef struct {
       SPI_HandleTypeDef *hspi;
       GPIO_TypeDef *ce_port;
       uint16_t ce_pin;
       GPIO_TypeDef *csn_port;
       uint16_t csn_pin;
   } rf24_t;

   bool rf24_is_connected(const rf24_t *dev);
   uint8_t rf24_is_data_available(const rf24_t *dev);

---

.. rubric:: 3. Kết luận và thứ tự ưu tiên theo ROI

Có, và có nhiều dư địa cải thiện rõ rệt. Ưu tiên theo ROI:

.. list-table:: Thứ tự triển khai khuyến nghị theo ROI
   :header-rows: 1
   :widths: 12 42 46

   - - Ưu tiên
     - Hạng mục
     - Lợi ích chính
   - - 1
     - Payload có độ dài biến số (tham số ``len`` trước, DPL sau)
     - Lợi ích tức thì cho mọi use case.
   - - 2
     - IRQ thay polling
     - Mở đường cho low-power và không chặn CPU.
   - - 3
     - Tune ``SETUP_RETR`` theo data-rate + expose ``OBSERVE_TX``/RPD
     - Tăng độ tin cậy và khả năng đo lường.
   - - 4
     - Multi-pipe
     - Cần thiết nếu mở rộng thành mạng star.
   - - 5
     - Tách SPI abstraction + sửa bug return-code
     - Nền tảng bảo trì lâu dài.

.. tip::

   Nếu bắt đầu implement ngay, ưu tiên cặp ``payload length + IRQ`` trước, sau đó mới chuẩn hóa ``rf24_t`` và gộp ``lib.h`` dùng chung để tránh xung đột giữa ``rf24-library`` và ``rf24_sample``.

---

.. rubric:: Tài liệu tham khảo

* Datasheet nRF24L01+ Single Chip 2.4GHz Transceiver (thanh ghi ``CONFIG``, ``SETUP_AW``, ``SETUP_RETR``, ``OBSERVE_TX``, ``FIFO_STATUS``, ``DYNPD``, ``FEATURE``).
* `Sphinx reStructuredText Documentation <https://www.sphinx-doc.org/en/master/usage/restructuredtext/index.html>`_