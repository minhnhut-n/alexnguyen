Tài liệu kỹ thuật: Công cụ đo lập lịch CPU (``worker_test``)
============================================================

.. rubric:: Tổng quan

``worker_test`` (mã nguồn tại ``~/workspaces/test_code/main.c``) là một công cụ dòng lệnh nhẹ viết bằng C dùng để tạo tải CPU (CPU-bound workload) và đo lường hành vi lập lịch (scheduling) của Linux kernel. Chương trình cho phép gắn tiến trình vào một lõi CPU cố định (CPU affinity), thay đổi độ ưu tiên (``nice``) và phát hiện số lần tiến trình bị chiếm quyền (preempted) thông qua việc đo khoảng thời gian thực thi của từng "chunk" công việc.

* **Throughput:** Số lượng chunk hoàn thành mỗi giây (``chunks/s``).
* **Độ trễ cực đại:** Thời gian lớn nhất để hoàn thành một chunk (``max_gap`` tính bằng ``ms``).
* **Số lần bị chiếm quyền:** Số chunk có thời gian thực thi vượt quá ngưỡng ``1 ms`` (``preempt(>1ms)``).

.. code-block:: text

   [ Khởi tạo: setaffinity / setpriority ]
                    |
                    v
   +-----> [ Chạy 1 chunk: loop 10,000 lần cộng dồn vào volatile sink ]
   |                |
   |                v
   |       [ Đo thời gian: gap = now_sec() - last ]
   |         |-- nếu gap > max_gap  -> cập nhật max_gap
   |         |-- nếu gap > 0.001 s  -> preempt++
   |                |
   |                v
   |       [ Đủ 1.0 s? ] --(Có)--> [ In log & reset bộ đếm chu kỳ ]
   |                |
   +-----(Chưa hết thời gian dur)---+

---

.. rubric:: 1. Cú pháp và tham số dòng lệnh

.. code-block:: bash

   ./worker_test [nice] [duration_sec] [cpu]

.. list-table:: Bảng tham số đầu vào
   :header-rows: 1
   :widths: 18 16 14 52

   - - Tham số
     - Kiểu dữ liệu
     - Mặc định
     - Mô tả
   - - ``nice``
     - ``int``
     - ``0``
     - Giá trị độ ưu tiên ``nice`` của tiến trình (từ ``-20`` đến ``19``). Giá trị càng nhỏ độ ưu tiên càng cao.
   - - ``duration_sec``
     - ``double``
     - ``10.0``
     - Tổng thời gian chạy chương trình (giây). Đặt ``0`` để chạy vô hạn cho đến khi nhấn ``Ctrl+C``.
   - - ``cpu``
     - ``int``
     - ``-1``
     - Chỉ số lõi CPU muốn pin tiến trình (``0, 1, 2, ...``). Đặt ``-1`` để không pin (để scheduler tự phân bổ).

.. note::

   Đặt giá trị ``nice`` âm (ưu tiên cao hơn ``0``) trên Linux yêu cầu quyền ``root`` hoặc capability ``CAP_SYS_NICE``. Nếu không đủ quyền, lời gọi ``setpriority()`` sẽ thất bại và in lỗi ra ``stderr``.

---

.. rubric:: 2. Mã nguồn (``main.c``)

.. code-block:: c

   #define _GNU_SOURCE
   #include <stdio.h>
   #include <stdlib.h>
   #include <unistd.h>
   #include <sched.h>
   #include <time.h>
   #include <sys/resource.h>

   static double now_sec(void) {
       struct timespec ts;
       clock_gettime(CLOCK_MONOTONIC, &ts);
       return ts.tv_sec + ts.tv_nsec * 1e-9;
   }

   /*
    * Usage: ./worker [nice] [duration_sec] [cpu]
    *   nice         : nice value (-20..19), mặc định 0
    *   duration_sec : thời gian chạy, 0 = chạy mãi, mặc định 10
    *   cpu          : pin vào CPU này, -1 = không pin (mặc định)
    */
   int main(int argc, char *argv[]) {
       int nice_val = argc > 1 ? atoi(argv[1]) : 0;
       double dur   = argc > 2 ? atof(argv[2]) : 10.0;
       int cpu      = argc > 3 ? atoi(argv[3]) : -1;

       if (cpu >= 0) {
           cpu_set_t set;
           CPU_ZERO(&set);
           CPU_SET(cpu, &set);
           if (sched_setaffinity(0, sizeof(set), &set) != 0)
               perror("sched_setaffinity");
       }
       if (nice_val != 0 && setpriority(PRIO_PROCESS, 0, nice_val) != 0)
           perror("setpriority");

       double start = now_sec();
       double last = start, report_t = start, max_gap = 0;
       long total = 0, period = 0, preempt = 0;
       volatile unsigned long sink = 0;

       printf("pid=%d nice=%d cpu=%d\n", getpid(), nice_val, cpu);

       for (;;) {
           /* một "chunk" công việc, ~5-10 us */
           for (int i = 0; i < 10000; i++)
               sink += i;
           total++;
           period++;

           double t = now_sec();
           double gap = t - last;        /* thời gian chunk này thực sự mất */
           if (gap > max_gap) max_gap = gap;
           if (gap > 0.001) preempt++;   /* > 1 ms => đã bị preempt */
           last = t;

           if (t - report_t >= 1.0) {
               printf("t=%5.1fs  chunks/s=%-8ld  max_gap=%7.2f ms  preempt(>1ms)=%ld\n",
                      t - start, period, max_gap * 1e3, preempt);
               fflush(stdout);
               period = 0;
               max_gap = 0;
               preempt = 0;
               report_t = t;
           }

           if (dur > 0 && t - start >= dur)
               break;
       }
       return 0;
   }

---

.. rubric:: 3. Phân tích cơ chế hoạt động

* **Đo thời gian đơn điệu (``CLOCK_MONOTONIC``):** Hàm ``now_sec()`` đảm bảo thời gian không bị ảnh hưởng nếu hệ thống đồng bộ NTP hoặc người dùng đổi giờ hệ thống.
* **Ngăn trình biên dịch tối ưu hóa vòng lặp:** Biến ``sink`` được khai báo với từ khóa ``volatile`` để buộc CPU thực sự thực thi đủ ``10000`` phép cộng trong mỗi chunk (~5–10 µs) ngay cả khi biên dịch với cờ tối ưu hóa ``-O2`` hoặc ``-O3``.
* **Phát hiện preemption:** Vì một chunk bình thường chỉ mất vài microsecond, nếu khoảng thời gian thực tế ``gap > 0.001`` giây (1 ms), tiến trình gần như chắc chắn đã bị kernel tạm dừng để nhường CPU cho tác vụ khác hoặc xử lý ngắt.
* **Ghi nhận định kỳ:** Mỗi ``1.0`` giây, chương trình xuất kết quả và gọi ``fflush(stdout)`` ngay lập tức để dữ liệu không bị kẹt trong bộ đệm khi chuyển hướng output sang file hoặc pipe.

---

.. rubric:: 4. Biên dịch và ví dụ kết quả

Biên dịch mã nguồn bằng ``gcc``:

.. code-block:: bash

   gcc -O2 -Wall -o worker_test main.c

Chạy thử với ``nice=0``, thời gian chạy vô hạn (``0``), gắn vào CPU ``0``:

.. code-block:: bash

   ./worker_test 0 0 0

Mẫu kết quả ghi nhận trên terminal (ví dụ thực tế từ phiên chạy):

.. code-block:: text

   t=16520.7s  chunks/s=27665     max_gap= 148.07 ms  preempt(>1ms)=5
   t=16521.8s  chunks/s=28287     max_gap= 148.02 ms  preempt(>1ms)=5

.. tip::

   Khi thực hiện thí nghiệm so sánh giữa các giá trị ``nice``, nên chạy đồng thời hai tiến trình ``worker_test`` được pin vào **cùng một lõi CPU** để ép bộ lập lịch CFS tranh chấp tài nguyên rõ rệt. Kết hợp theo dõi tần số CPU (``scaling_cur_freq``) và ``uclamp`` để loại trừ ảnh hưởng từ cơ chế boost của thiết bị nhúng.