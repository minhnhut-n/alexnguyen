.. _armbian-compile-reference:

===========================================
Tài liệu tham chiếu lệnh ``./compile.sh``
===========================================

Tài liệu này tổng hợp cú pháp, các hành động (commands), biến cấu hình
(switches), và cơ chế áp dụng cấu hình/patch khi sử dụng framework
``armbian/build`` thông qua script ``./compile.sh``.

Cú pháp chung
=============

.. code-block:: bash

   ./compile.sh [COMMAND] [PARAM=value ...]

Trong đó:

* ``COMMAND``: Hành động chính cần thực hiện (mặc định là ``build`` nếu không
  chỉ định).
* ``PARAM=value``: Các biến cấu hình build dùng để khóa trước lựa chọn thay vì
  mở menu tương tác. Các biến này có thể truyền theo thứ tự bất kỳ trên CLI
  hoặc khai báo cố định trong ``userpatches/config-*.conf``.

.. note::

   Khi chạy trên máy host đã cài Docker, ``./compile.sh`` sẽ tự động nhận diện
   và chạy bên trong container khi cần. **Không** truyền thêm từ khóa ``docker``
   vào đầu lệnh build (ví dụ ``./compile.sh docker BOARD=...``) vì dễ gây lỗi
   ``asking for docker... inside docker`` (exit code 43). Nếu muốn thao tác trực
   tiếp trong container, hãy dùng subcommand ``docker-shell``.

Danh sách Command (hành động chính)
===================================

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Command
     - Tác dụng
   * - ``build`` *(mặc định)*
     - Dựng toàn bộ OS image (hoặc chỉ một phần artifact tùy theo switch).
   * - ``kernel`` / ``kernel-config``
     - Biên dịch riêng kernel hoặc mở giao diện cấu hình kernel.
   * - ``uboot`` / ``uboot-config``
     - Biên dịch riêng bootloader U-Boot hoặc mở giao diện cấu hình U-Boot.
   * - ``kernel-patch`` / ``uboot-patch``
     - Tạm dừng ở cây mã nguồn để chỉnh sửa và xuất file ``.patch``.
   * - ``kernel-dtb`` / ``dts-check``
     - Biên dịch riêng Device Tree Blob (DTB) hoặc kiểm tra cú pháp/binding DTS.
   * - ``rewrite-kernel-config`` / ``rewrite-kernel-patches``
     - Chuẩn hóa và kiểm tra chuỗi ``.config`` hoặc bộ patch kernel.
   * - ``docker-shell``
     - Mở shell tương tác bên trong container build của Armbian.
   * - ``docker-purge``
     - Xóa container build, volume cache và image build tạm để giải phóng ổ đĩa.
   * - ``requirements``
     - Cài đặt các gói phụ thuộc trên máy host (dùng khi build native/WSL 2 không
       qua Docker).
   * - ``targets``
     - Xuất thông tin/danh sách target và ``git_sources.json``.

Danh sách Switch / Biến ``PARAM=value`` thường dùng
====================================================

Cấu hình mục tiêu và hệ điều hành
---------------------------------

.. list-table::
   :header-rows: 1
   :widths: 28 72

   * - Biến
     - Ý nghĩa và giá trị thường gặp
   * - ``BOARD=<tên>``
     - Tên board mục tiêu khớp với file trong ``config/boards/`` (ví dụ:
       ``bananapim4``).
   * - ``BRANCH=<nhánh>``
     - Dòng kernel mục tiêu: ``current`` (ổn định/mainline), ``edge`` (mới
       nhất), hoặc ``legacy`` (tùy board hỗ trợ).
   * - ``RELEASE=<bản_os>``
     - Phiên bản rootfs Debian/Ubuntu (ví dụ: ``trixie``, ``bookworm``,
       ``noble``).

Phạm vi build và giao diện
--------------------------

.. list-table::
   :header-rows: 1
   :widths: 28 72

   * - Biến
     - Ý nghĩa
   * - ``KERNEL_ONLY=yes|no``
     - Chỉ biên dịch gói kernel ``.deb`` (``linux-image-*.deb``,
       ``linux-dtb-*.deb``), bỏ qua dựng rootfs/image.
   * - ``BUILD_ONLY=<danh_sách>``
     - Giới hạn artifact cần build, cách nhau bởi dấu phẩy (ví dụ:
       ``u-boot,kernel``).
   * - ``COMPILE_ONLY=yes``
     - Chỉ biên dịch mà không đóng gói image hoàn chỉnh.
   * - ``BUILD_DESKTOP=yes|no``
     - Bật hoặc tắt môi trường đồ họa desktop (XFCE/GNOME/KDE...). Chọn ``no``
       cho bản headless/server.
   * - ``BUILD_MINIMAL=yes|no``
     - Thu gọn tập gói cài sẵn trong rootfs để giảm thời gian build và dung
       lượng image.
   * - ``INSTALL_HEADERS=yes|no``
     - Tùy chọn cài kèm gói ``linux-headers`` vào image.
   * - ``BSPFREEZE=yes|no``
     - Đóng băng phiên bản các gói BSP khi cần giữ cố định trạng thái hệ thống.

Kernel, Patch và Bảo trì
------------------------

.. list-table::
   :header-rows: 1
   :widths: 28 72

   * - Biến
     - Ý nghĩa
   * - ``KERNEL_CONFIGURE=yes|no``
     - Bật (``yes``) để mở ``menuconfig``/``nconfig`` trước khi compile; tắt
       (``no``) để dùng thẳng ``.config`` và patch hiện có.
   * - ``KERNEL_KEEP_CONFIG=yes|no``
     - Giữ lại cấu hình kernel hiện tại trong quá trình build lặp lại.
   * - ``CREATE_PATCHES=yes|no``
     - Hỗ trợ quy trình tạo patch từ các thay đổi trên cây nguồn.
   * - ``CLEAN_LEVEL=<danh_sách>``
     - Mức dọn dẹp (phân tách bằng dấu phẩy): ``make``, ``images``, ``debs``,
       ``alldebs``, ``cache``, ``oldcache``, ``sources``, ``extras``.
   * - ``COMPRESS_OUTPUTIMAGE=<loại>``
     - Định dạng nén/checksum cho image xuất ra (ví dụ: ``sha``, ``gpg``,
       ``7z``... tùy phiên bản nhánh).
   * - ``DOWNLOAD_MIRROR=<mirror>``
     - Chỉ định mirror tải gói/tài nguyên khi cần.
   * - ``PREFER_DOCKER=yes|no``
     - Ưu tiên hoặc tắt chế độ tự động dùng Docker (cấu hình container bổ sung
       đặt tại ``userpatches/config-docker.conf``).

Cơ chế ``userpatches/`` và ``KERNEL_CONFIGURE=yes``
===================================================

Thư mục lưu trữ patch và cấu hình cá nhân là ``userpatches/`` (có chữ ``s`` ở
cuối), trong đó patch kernel được đặt tại ``userpatches/kernel/``.

Khi bật ``KERNEL_CONFIGURE=yes``, hệ thống tổng hợp file ``.config`` theo thứ tự
ưu tiên từ thấp lên cao (bước sau ghi đè bước trước):

1. Cấu hình nền của framework/family trong ``config/kernel/``.
2. Các file ``.patch`` từ framework và từ ``userpatches/kernel/`` (giúp các tùy
   chọn Kconfig/driver mới xuất hiện trong menu).
3. Cache / ``.config`` từ lần build trước (nếu tái sử dụng build directory hoặc
   artifact tương thích).
4. Cấu hình cá nhân trong ``userpatches/`` (ví dụ:
   ``linux-<family>-<branch>.config`` nếu có).
5. Các thay đổi thủ công của bạn trong giao diện ``menuconfig``/``nconfig``.

.. tip::

   Thao tác trong ``KERNEL_CONFIGURE=yes`` chỉ áp dụng cho phiên build đó. Để
   giữ cố định cấu hình lâu dài (đặc biệt khi dùng Docker), hãy xuất phần thay
   đổi thành file config hoặc patch trong ``userpatches/``.

Ví dụ lệnh build cho Banana Pi M4
=================================

Build image tối giản (không giao diện desktop, không dừng cấu hình kernel):

.. code-block:: bash

   ./compile.sh \
     BOARD=bananapim4 \
     BRANCH=current \
     RELEASE=trixie \
     BUILD_DESKTOP=no \
     BUILD_MINIMAL=yes \
     KERNEL_CONFIGURE=no

Chỉ build nhanh gói kernel ``.deb`` để kiểm tra patch:

.. code-block:: bash

   ./compile.sh KERNEL_ONLY=yes \
     BOARD=bananapim4 \
     BRANCH=current \
     RELEASE=trixie \
     KERNEL_CONFIGURE=no

Mở shell tương tác bên trong container build:

.. code-block:: bash

   ./compile.sh docker-shell \
     BOARD=bananapim4 \
     BRANCH=current \
     RELEASE=trixie

Kiểm tra thêm theo commit hiện tại
==================================

Vì danh sách command và switch có thể thay đổi theo từng phiên bản của
``armbian/build``, bạn có thể đối chiếu trực tiếp trong thư mục repo:

.. code-block:: bash

   ls -la lib/functions/cli/
   grep -rn "TEN_BIEN" lib/functions/