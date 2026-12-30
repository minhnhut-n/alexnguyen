===========================================
Cài đặt Docker và Clone dự án Armbian Build
===========================================

Tài liệu này tổng hợp quy trình chuẩn bị môi trường trên Linux (host hoặc WSL 2),
cài đặt Docker Engine, và clone framework ``armbian/build`` để phục vụ phát triển
kernel patch và đóng gói image.

.. note::
   Khuyến nghị đặt thư mục mã nguồn tại đường dẫn **không có khoảng trắng**
   (ví dụ: ``~/workspace/build``) và sử dụng phân vùng có dung lượng trống
   tối thiểu khoảng 50 GB để chứa cache, artifact và log.

Chuẩn bị trên Linux
-------------------

Trước khi cài Docker, đảm bảo hệ thống có ``git``, ``curl`` và chứng chỉ TLS:

.. code-block:: bash

   sudo apt-get update
   sudo apt-get install -y git ca-certificates curl

.. code-block:: bash

   git --version

Cài đặt Docker Engine
---------------------

Cài đặt Docker Engine từ kho lưu trữ chính thức của Docker cho Ubuntu/Debian:

.. code-block:: bash

   sudo install -m 0755 -d /etc/apt/keyrings
   sudo curl -fsSL https://download.docker.com/linux/$(. /etc/os-release && echo "$ID")/gpg -o /etc/apt/keyrings/docker.asc
   sudo chmod a+r /etc/apt/keyrings/docker.asc

   echo \
     "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/$(. /etc/os-release && echo "$ID") \
     $(. /etc/apt/keyrings/docker.asc && echo "$VERSION_CODENAME") stable" | \
     sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

   sudo apt-get update
   sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

Cấp quyền chạy ``docker`` không cần ``sudo``:

.. code-block:: bash

   sudo usermod -aG docker $USER
   newgrp docker

.. code-block:: bash

   docker run --rm hello-world

.. tip::
   Nếu sau ``newgrp docker`` vẫn gặp lỗi quyền truy cập, hãy đăng xuất và đăng nhập
   lại để nhóm ``docker`` được áp dụng cho toàn bộ phiên làm việc.

Clone dự án Armbian Build
-------------------------

Clone repository chính thức ``armbian/build`` và kiểm tra cấu trúc cơ bản:

.. code-block:: bash

   mkdir -p ~/workspace
   cd ~/workspace
   git clone https://github.com/armbian/build
   cd build

.. code-block:: bash

   ls -la compile.sh userpatches/

Ghi chú vận hành với Docker
----------------------------

* **Không truyền ``docker`` lặp lại bên trong container:** Khi chạy build từ host,
  dùng ``./compile.sh BOARD=... BRANCH=...``; nếu cần vào môi trường tương tác,
  dùng ``./compile.sh docker-shell ...``.
* **Lưu trữ tùy biến:** Đặt patch kernel trong ``userpatches/kernel/`` và biến/hook
  cấu hình trong ``userpatches/config-*.conf``.
* **Dọn cache khi cần:** Dùng ``./compile.sh docker-purge`` để làm sạch container
  và volume tạm nếu quá trình tải artifact hoặc build bị gián đoạn.

.. warning::
   Khi tải bundle lớn qua ORAS từ ``ghcr.io`` (ví dụ ``kernel-git:latest``),
   đường truyền có thể gặp lỗi ngắt luồng HTTP/2 (``PROTOCOL_ERROR``). Nếu lặp
   lại, hãy kiểm tra log trong ``output/logs/`` và cân nhắc chuẩn bị sẵn nguồn/cache
   hoặc đổi mạng trước khi build lại.