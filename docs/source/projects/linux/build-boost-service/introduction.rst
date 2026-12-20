What is boost designed for?
===========================

.. rubric:: Tổng quan

Khác với Ubuntu desktop hoặc server vốn được thiết kế cho các khối lượng công việc khó dự đoán trước, thiết bị nhúng thường chạy các tác vụ đã biết trước. Do đó, nhiều nhà sản xuất bổ sung thêm một lớp quản lý boost nằm phía trên bộ lập lịch (scheduler) của kernel.

.. rubric:: Lý do chính

* **Tài nguyên hạn chế:** Ít CPU, RAM nhỏ, thường không có quạt tản nhiệt và chịu giới hạn nhiệt. Mỗi mức tăng tần số đều đánh đổi bằng nhiệt lượng và pin, nên cần quyết định rõ khi nào "bung" hiệu năng và khi nào hạ xung.
* **Yêu cầu độ trễ cố định:** Màn hình cảm ứng, bộ điều khiển động cơ hoặc camera ADAS cần phản hồi trong khung thời gian xác định. Bộ lập lịch mặc định như CFS tối ưu công bằng và throughput, không đảm bảo độ trễ cố định.
* **Biết trước workload:** Trên desktop khó đoán thao tác kế tiếp, còn trên embedded có thể gắn trực tiếp sự kiện (chạm màn hình, mở app, khởi động luồng) với hành động tăng tốc tạm thời.
* **Chính sách của nhà sản xuất:** Mỗi vendor tự cân bằng hiệu năng, pin và nhiệt bằng daemon hoặc HAL riêng thay vì dùng cấu hình mặc định của distro.

.. rubric:: Khái niệm "Boost" trong embedded

Trong ngữ cảnh embedded, **boost** thường là mức tăng tạm thời (rồi giảm dần sau một khoảng thời gian) áp dụng cho:

* Tần số CPU/GPU (thông qua ``cpufreq`` hoặc DVFS).
* Độ ưu tiên hoặc mức sử dụng tối thiểu của tiến trình (như ``uclamp.min`` trên kernel mới).
* Phân bổ lõi xử lý (``cpuset``, CPU affinity).
* Gắn ngắt và luồng xử lý ngắt sang lõi lớn.

.. note::

   Ví dụ kinh điển là **input boost** của Android: khi người dùng chạm màn hình, service nâng tần số CPU lên cao trong vài trăm ms để UI phản hồi nhanh, sau đó trả về mức tiết kiệm.

.. rubric:: Cơ chế kernel thường được dùng

* **cpufreq governor:** ``schedutil``, ``performance``, hoặc governor tùy chỉnh.
* **uclamp (từ kernel 5.3):** Đặt sàn và trần utilization cho task; là cách "boost" chuẩn hiện nay.
* **Android schedtune:** Cơ chế trên kernel cũ (trước khi có ``uclamp``), tương tự các patch riêng trên kernel 5.1 của vendor.
* **Cgroup và cpuset:** Gom task để giới hạn hoặc ưu tiên tài nguyên.
* **PREEMPT_RT hoặc chỉnh IRQ affinity:** Dùng khi cần độ trễ rất thấp.

.. rubric:: Liên hệ với thí nghiệm thực tế

Khi đo bằng worker (ví dụ theo dõi ``chunks/s`` và ``max_gap``), dao động có thể xuất phát từ daemon boost đổi tần số hoặc nâng ``uclamp`` chứ không chỉ do tham số CFS. Trước khi kết luận về scheduler, nên kiểm tra:

.. code-block:: bash

   cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq
   systemctl list-units
   ps -eo pid,comm,cls,ni

* Đối chiếu thêm governor hiện tại cùng cấu hình ``cgroup`` và ``uclamp`` của worker (nếu kernel có hỗ trợ).
* Khi xác định rõ nền tảng (Raspberry Pi, Jetson, board i.MX hoặc Android), có thể khoanh vùng chính xác service boost có sẵn.