==============================================================================
Hướng Dẫn Cài Đặt & Thực Hành Yocto Project Cho NXP i.MX7 Sabre (imx7dsabresd)
==============================================================================

.. rubric:: Giới thiệu

Tài liệu này tổng hợp quy trình từ lúc chuẩn bị máy build host, thiết lập công cụ ``bitbake-setup``, tích hợp BSP layer của NXP (``meta-freescale``), build image và flash ra thẻ nhớ SD, đến các bài thực hành mở rộng cho board **NXP i.MX7 Sabre** (``imx7dsabresd``).

* **Môi trường host & công cụ:** Chuẩn bị Ubuntu/Debian, kích hoạt locale UTF-8, cài đặt ``bitbake-setup`` trong môi trường ảo Python (``venv``) và khởi tạo workspace.
* **BSP & Target cấu hình:** Nạp layer ``meta-freescale``, cấu hình biến ``MACHINE = "imx7dsabresd"``, chấp nhận EULA của Freescale/NXP và xử lý xung đột fragment/user namespace.
* **Build, Flash & Thực hành:** Biên dịch ``core-image-base``, ghi ra thẻ SD, khởi động qua UART và mở rộng với layer riêng, công cụ debug, tùy biến kernel, dịch vụ ``systemd`` và UI 2D/Framebuffer.

.. code-block:: text

   [Build Host (Ubuntu/Debian)]
          │
          ├── 1. bitbake-setup init + meta-freescale layer
          ├── 2. local.conf (MACHINE="imx7dsabresd", ACCEPT_FSL_EULA="1")
          └── 3. bitbake core-image-base ──► .wic.bz2 image
                                                   │
                                                   ▼ (bzcat + dd / SD Card)
   [NXP i.MX7 Sabre (imx7dsabresd)] ◄── Boot Mode SD + UART (115200 8N1)

---

.. rubric:: 1. Yêu Cầu Hệ Thống & Chuẩn Bị Máy Build Host (Ubuntu/Debian)

**1.1. Yêu cầu tài nguyên phần cứng tối thiểu**

* **Dung lượng đĩa trống:** Tối thiểu ``140 GB``.
* **RAM:** Khuyến nghị từ ``32 GB`` trở lên (nếu máy có ``16 GB`` RAM cần giới hạn số luồng build ở Mục 4 để tránh tràn RAM/OOM).
* **CPU:** Khuyến nghị từ ``16`` nhân trở lên để rút ngắn thời gian biên dịch.
* **Phiên bản công cụ tối thiểu trên host:** ``Git >= 2.22.0``, ``tar >= 1.28``, ``Python 3 >= 3.9.0``, ``gcc >= 10.1``, ``GNU make >= 4.0``.

**1.2. Cài đặt các gói phụ thuộc trên Ubuntu/Debian**

Mở terminal trên máy host và chạy các lệnh sau:

.. code-block:: bash

   sudo apt-get update
   sudo apt-get install -y build-essential chrpath cpio debianutils diffstat file gawk \
     gcc git iputils-ping libacl1 libcrypt-dev locales python3 python3-git \
     python3-jinja2 python3-pexpect python3-pip python3-subunit socat texinfo \
     unzip wget xz-utils zstd python3-venv

**1.3. Kiểm tra và bật Locale en_US.UTF-8**

Yocto Project yêu cầu hệ thống phải có locale UTF-8:

.. code-block:: bash

   locale --all-locales | grep en_US.utf8

Nếu lệnh trên không trả về kết quả ``en_US.utf8``, hãy chạy lệnh sau để kích hoạt:

.. code-block:: bash

   sudo dpkg-reconfigure locales
   # Hoặc bỏ comment dòng en_US.UTF-8 UTF-8 trong /etc/locale.gen rồi chạy:
   sudo locale-gen en_US.UTF-8

---

.. rubric:: 2. Cài Đặt bitbake-setup và Khởi Tạo Workspace

**2.1. Tạo môi trường ảo Python (venv) và cài bitbake-setup**

.. warning::

   Không chạy ``python3 -m venv pip install bitbake-setup`` trên cùng một dòng vì ``venv`` sẽ hiểu nhầm ``pip``, ``install`` là tên thư mục. Hãy tách riêng bước tạo ``venv``, kích hoạt (``source``), rồi mới chạy ``pip install``.

.. code-block:: bash

   mkdir -p ~/yocto-imx7 && cd ~/yocto-imx7

   # 1. Tạo thư mục môi trường ảo riêng
   python3 -m venv --clear ./bitbake-setup-venv

   # 2. Kích hoạt môi trường ảo (dấu nhắc terminal sẽ hiện tiền tố (bitbake-setup-venv))
   source ./bitbake-setup-venv/bin/activate

   # 3. Cài đặt công cụ bitbake-setup
   pip install bitbake-setup

   # 4. Kiểm tra đường dẫn lệnh
   which bitbake-setup

**2.2. Khởi tạo cấu hình với bitbake-setup init**

Chạy lệnh khởi tạo ngay trong thư mục ``~/yocto-imx7``:

.. code-block:: bash

   bitbake-setup init

Khi công cụ hiển thị các câu hỏi lựa chọn lần lượt, hãy chọn theo hướng dẫn sau:

1. **Choose a configuration (Template):** Chọn một bản **release ổn định** (ví dụ ``poky-scarthgap`` hoặc ``poky-blacksail`` tùy danh sách hiển thị) thay vì ``poky-master``, để đảm bảo khớp nhánh với BSP layer của NXP.
2. **Available bitbake configurations:** Chọn ``1. poky`` (hoặc ``poky-with-sstate`` nếu muốn tận dụng cache có sẵn để build nhanh hơn).
3. **Choose a target MACHINE:** Vì danh sách mặc định của ``bitbake-setup init`` chỉ có các máy tham chiếu chuẩn (``qemux86-64``, ``qemuarm64``, ``qemuriscv64``, ``genericarm64``, ``genericx86-64``) và chưa có sẵn ``imx7dsabresd``, hãy chọn tạm ``2. machine/qemuarm64`` (hoặc ``machine/qemuarm`` nếu danh sách có hỗ trợ 32-bit). Đây chỉ là cấu hình mồi để ``bitbake-setup`` tạo cấu trúc thư mục ban đầu (``build/``, ``layers/``, ``config/``); ngay ở Mục 3 và Mục 4, ta sẽ nạp BSP layer và chuyển sang kiến trúc ARMv7 32-bit của ``imx7dsabresd``.
4. **Choose a DISTRO:** Chọn ``distro/poky-altcfg`` (sử dụng ``systemd`` làm *init manager* — rất tiện cho việc quản lý *service* nền sau này) hoặc ``distro/poky`` (SysVinit truyền thống).
5. **Choose a setup directory name:** Nhập tên thư mục setup là ``poky-imx7`` rồi nhấn ``Enter``.

---

.. rubric:: 3. Tích Hợp BSP Layer Của NXP (meta-freescale)

**3.1. Xác minh thư mục setup vừa tạo**

Kiểm tra xem thư mục ``poky-imx7`` và script ``init-build-env`` đã tồn tại đúng vị trí chưa:

.. code-block:: bash

   cd ~/yocto-imx7
   ls -la
   find . -maxdepth 4 -name "init-build-env" 2>/dev/null

.. note::

   Nếu ở Mục 2.2 bạn đặt tên thư mục khác ``poky-imx7``, hãy thay thế đường dẫn trong các lệnh bên dưới bằng đúng đường dẫn mà lệnh ``find`` trả về.

**3.2. Clone layer meta-freescale**

Tải BSP layer của NXP/Freescale vào thư mục ``layers/``, lưu ý truyền tham số ``-b <tên-nhánh>`` trùng khớp với bản release Poky bạn đã chọn ở Mục 2.2 (ví dụ ``scarthgap`` hoặc ``blacksail``):

.. code-block:: bash

   git clone -b blacksail https://github.com/Freescale/meta-freescale.git ~/yocto-imx7/bitbake-builds/poky-imx7/layers/meta-freescale

   cd ~/yocto-imx7/bitbake-builds/poky-imx7/build
   ls -la ../layers
   source ./init-build-env
   bitbake-layers add-layer ../layers/meta-freescale
   bitbake-layers show-layers

**3.3. Nạp môi trường build và đăng ký layer**

Kích hoạt môi trường BitBake và thêm ``meta-freescale`` vào danh sách layer của dự án:

.. code-block:: bash

   ls -la ../layers
   source ./init-build-env
   bitbake-layers add-layer ../layers/meta-freescale
   bitbake-layers show-layers

---

.. rubric:: 4. Cấu Hình Target MACHINE Cho i.MX7 Sabre

Mở file cấu hình ``conf/local.conf`` (nằm tại ``~/yocto-imx7/poky-imx7/build/conf/local.conf`` hoặc đường dẫn ``build/conf/local.conf`` tương ứng trong thư mục setup) và bổ sung các thiết lập sau:

.. code-block:: text

   MACHINE = "imx7dsabresd"
   ACCEPT_FSL_EULA = "1"

   # Tùy chọn giới hạn số luồng nếu máy host có <= 16GB RAM
   BB_NUMBER_THREADS ?= "8"
   PARALLEL_MAKE ?= "-j 8"

**4.1. Gỡ xung đột fragment machine/qemuarm64 và lỗi User Namespace (AppArmor)**

Nếu BitBake báo xung đột giữa *fragment* ``machine/qemuarm64`` và biến ``MACHINE``, hoặc báo lỗi *User namespaces are not usable by BitBake* trên Ubuntu 24.04+:

.. code-block:: bash

   # 1. Tắt fragment machine/qemuarm64 đang xung đột
   bitbake-config-build list-fragments
   bitbake-config-build disable-fragment machine/qemuarm64
   bitbake-getvar MACHINE

   # 2. Bật unprivileged user namespace cho BitBake (tạm thời + lưu vĩnh viễn)
   sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0
   echo 'kernel.apparmor_restrict_unprivileged_userns=0' | sudo tee /etc/sysctl.d/60-apparmor-namespace.conf
   cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns

.. tip::

   Nếu phiên bản Yocto của bạn sử dụng ``bitbake-config-build`` và file ``conf/toolcfg.conf``, hãy kiểm tra xem có *fragment* ``machine/qemuarm64`` nào đang ghi đè biến ``MACHINE`` hay không; nếu có, hãy *disable fragment* đó bằng ``bitbake-config-build disable-fragment machine/qemuarm64`` để ``MACHINE = "imx7dsabresd"`` có hiệu lực.

---

.. rubric:: 5. Build Image Đầu Tiên & Flash Ra Thẻ Nhớ SD

**5.1. Biên dịch image console cơ bản (core-image-base)**

Để kiểm thử phần cứng nhanh chóng và nhẹ nhàng, hãy build ``core-image-base`` trước khi build các image đồ họa nặng:

.. code-block:: bash

   bitbake core-image-base

Lần build đầu tiên sẽ tải mã nguồn, biên dịch *cross-toolchain*, U-Boot, Linux Kernel và *RootFS* (mất khoảng 1–3 giờ tùy cấu hình máy và tốc độ mạng). Các lần build sau sẽ tận dụng ``sstate-cache`` nên nhanh hơn nhiều.

**5.2. Ghi (Flash) image ra thẻ nhớ SD**

Sau khi ``bitbake`` hoàn tất, file image đóng gói sẵn phân vùng *boot* và *rootfs* sẽ nằm tại:

``tmp/deploy/images/imx7dsabresd/core-image-base-imx7dsabresd.rootfs.wic.bz2``

1. Cắm thẻ nhớ SD vào máy host và xác định tên thiết bị bằng ``lsblk`` (ví dụ ``/dev/sdX``).
2. Chạy lệnh giải nén và ghi trực tiếp ra thẻ nhớ:

.. code-block:: bash

   bzcat tmp/deploy/images/imx7dsabresd/core-image-base-imx7dsabresd.rootfs.wic.bz2 | sudo dd of=/dev/sdX bs=4M status=progress conv=fsync
   sync

.. warning::

   Cẩn thận chọn đúng tên thiết bị thẻ nhớ (``/dev/sdX``) từ ``lsblk`` để tránh ghi đè nhầm vào ổ cứng hệ thống của máy tính.

**5.3. Khởi động trên board i.MX7 Sabre**

1. Cắm thẻ nhớ SD vào khe SD trên board **i.MX7 Sabre**.
2. Kiểm tra công tắc **Boot Mode DIP Switch** trên board đã gạt sang chế độ khởi động từ **SD Card**.
3. Kết nối cáp **UART Serial** từ cổng debug của board vào máy tính (tốc độ *baud* ``115200``, ``8N1``) và cấp nguồn cho board để theo dõi quá trình boot U-Boot và Linux Kernel.

---

.. rubric:: 6. Lộ Trình Thực Hành & Tùy Biến Nâng Cao

Khi đã *boot* thành công image cơ bản lên board, bạn có thể thực hiện tuần tự 4 bài thực hành sau:

**6.1. Tạo và đăng ký Layer riêng (meta-custom)**

Tách biệt mọi tùy biến ứng dụng, cấu hình hệ thống và bản vá kernel ra khỏi layer gốc của Poky/NXP:

.. code-block:: bash

   bitbake-layers create-layer ../layers/meta-custom
   bitbake-layers add-layer ../layers/meta-custom

   # Build thử recipe mẫu được sinh sẵn trong meta-custom
   bitbake example

**6.2. Tích hợp công cụ debug phần cứng & ứng dụng tự viết vào Image**

Thêm các gói công cụ kiểm tra *bus* phần cứng (I2C, SPI, CAN, Input) vào ``conf/local.conf`` (hoặc tạo *recipe image* riêng trong ``meta-custom``):

.. code-block:: text

   IMAGE_INSTALL:append = " i2c-tools spidev-test can-utils evtest gdbserver"

Sau đó chạy lại ``bitbake core-image-base`` để đóng gói các công cụ này vào image mới.

**6.3. Tùy chỉnh cấu hình Linux Kernel (menuconfig & diffconfig)**

Khi cần bật/tắt *driver* hoặc tính năng trong kernel của i.MX7:

.. code-block:: bash

   # 1. Mở giao diện cấu hình kernel
   bitbake -c menuconfig virtual/kernel

   # 2. Xuất phần thay đổi thành file cấu hình fragment (.cfg)
   bitbake -c diffconfig virtual/kernel

Đưa file ``.cfg`` (hoặc file *Device Tree* ``.dts`` tùy chỉnh cho ngoại vi trên board) vào thư mục ``recipes-kernel/linux/`` bên trong layer ``meta-custom`` thông qua file ``.bbappend``.

**6.4. Xây dựng dịch vụ nền (systemd) và giao diện đồ họa (UI)**

* **Dịch vụ nền (Daemon/Service):** Đóng gói các *daemon* xử lý phần cứng/IPC/logging bằng C/C++ thành *recipe* trong ``meta-custom``, cài đặt *unit file* ``.service`` vào ``/etc/systemd/system/`` và kích hoạt tự chạy khi khởi động.
* **Giao diện đồ họa (UI):** Do SoC **i.MX7D không tích hợp GPU 3D** (chỉ có bộ tăng tốc đồ họa 2D PXP và điều khiển màn hình EPDC), khi triển khai giao diện trên i.MX7 Sabre nên ưu tiên các *backend* 2D/Framebuffer như **Linux Framebuffer** (``linuxfb``), **LVGL**, **SDL2**, hoặc **Weston sử dụng Pixman** (2D *software/PXP compositor*) thay vì các *framework* yêu cầu OpenGL ES 3D.

---

.. rubric:: 7. Bảng Tóm Tắt Lệnh Nhanh Cho Mỗi Phiên Làm Việc Mới

Mỗi khi mở một cửa sổ terminal mới để tiếp tục làm việc với Yocto, bạn chỉ cần chạy 2 lệnh sau:

.. code-block:: bash

   source ~/yocto-imx7/bitbake-setup-venv/bin/activate
   source ~/yocto-imx7/poky-imx7/build/init-build-env

.. list-table:: Các bước thao tác chính trong quy trình Yocto i.MX7
   :header-rows: 1
   :widths: 22 38 40

   * - Giai đoạn
     - Lệnh / Cấu hình trọng tâm
     - Ghi chú
   * - Khởi tạo môi trường
     - ``bitbake-setup init``
     - Chọn nhánh release ổn định, ``poky``, ``poky-imx7``
   * - Thêm BSP NXP
     - ``bitbake-layers add-layer ../layers/meta-freescale``
     - Khớp nhánh với Poky; đặt ``ACCEPT_FSL_EULA = "1"``
   * - Build & Flash
     - ``bitbake core-image-base`` và ``bzcat ... | sudo dd ...``
     - Kiểm tra ``lsblk`` trước khi ghi thẻ SD
   * - Tùy biến nâng cao
     - ``bitbake-layers create-layer``, ``menuconfig``, ``diffconfig``
     - Ưu tiên đồ họa 2D/Framebuffer vì i.MX7D không có GPU 3D

---

.. rubric:: Tóm tắt nhanh

* Chuẩn bị tối thiểu ``140 GB`` đĩa trống, ``en_US.UTF-8``, và cài ``bitbake-setup`` trong môi trường ảo Python riêng.
* Nạp ``meta-freescale``, đặt ``MACHINE = "imx7dsabresd"`` và ``ACCEPT_FSL_EULA = "1"``, đồng thời xử lý *fragment* hoặc *unprivileged userns* nếu cần.
* Build ``core-image-base`` trước, ghi file ``.wic.bz2`` ra thẻ SD, *boot* với chế độ SD Card và theo dõi qua UART ``115200 8N1``.
* Tách mọi tùy biến vào layer ``meta-custom`` và dùng *backend* 2D/Framebuffer cho giao diện trên i.MX7D.

---

.. rubric:: Tài liệu tham khảo

* `Yocto Project Documentation <https://docs.yoctoproject.org/>`_
* `Freescale / NXP meta-freescale BSP Layer <https://github.com/Freescale/meta-freescale>`_