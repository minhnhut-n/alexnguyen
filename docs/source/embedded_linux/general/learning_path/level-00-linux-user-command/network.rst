==========
Networking
==========

Tài liệu này tổng hợp các lệnh thực tế dùng để kiểm tra trạng thái giao diện mạng, nạp driver và khởi tạo kết nối Wi-Fi (đặc biệt trên hệ thống nhúng NXP i.MX / Yocto), cũng như quy trình khoanh vùng và chẩn đoán lỗi kết nối mạng từ tầng phần cứng đến tầng ứng dụng.

1. Kiểm tra trạng thái mạng hiện tại
====================================

Trước khi cấu hình hoặc xử lý sự cố, cần xác định trạng thái hoạt động của các giao diện mạng (network interfaces), địa chỉ IP, bảng định tuyến và tiến trình quản lý mạng đang chạy.

1.1. Kiểm tra giao diện mạng và địa chỉ IP
------------------------------------------

.. code-block:: bash

   # Liệt kê toàn bộ giao diện mạng và cờ trạng thái (UP, LOWER_UP, NO-CARRIER)
   ip link show

   # Xem tóm tắt trạng thái và địa chỉ IPv4/IPv6 của từng giao diện
   ip -br addr

   # Xem chi tiết thông số driver/link của một giao diện cụ thể (ví dụ: wlan0)
   ip -d link show wlan0

.. note::

   Nếu giao diện hiển thị cờ ``<NO-CARRIER,BROADCAST,MULTICAST,UP>`` kèm ``state DOWN``, giao diện đã được bật ở tầng phần mềm nhưng chưa liên kết vật lý hoặc chưa xác thực xong với Access Point (AP).

1.2. Kiểm tra định tuyến, DNS và các cổng đang lắng nghe
--------------------------------------------------------

.. code-block:: bash

   # Kiểm tra đường đi mặc định (default gateway)
   ip route show default

   # Kiểm tra cấu hình máy chủ DNS đang áp dụng
   resolvectl status 2>/dev/null || cat /etc/resolv.conf

   # Liệt kê các socket TCP/UDP đang mở và tiến trình sở hữu
   ss -tulnp

1.3. Kiểm tra khóa vô tuyến (rfkill) và tiến trình mạng
-------------------------------------------------------

.. code-block:: bash

   # Kiểm tra trạng thái khóa cứng/khóa mềm của Wi-Fi và Bluetooth
   rfkill list

   # Kiểm tra các dịch vụ/daemon quản lý mạng đang hoạt động
   ps | grep -iE "wpa|network|connman|dhcp|udhcpc"

   # Kiểm tra trạng thái xác thực và liên kết của wpa_supplicant
   wpa_cli -p /var/run/wpa_supplicant -i wlan0 status

2. Khởi tạo và kết nối Wi-Fi trên hệ thống nhúng (i.MX / Yocto)
================================================================

Trên các bản rootfs Yocto tối giản hoặc board nhúng (như ``imx7dsabresd``), driver Wi-Fi có thể chưa được nạp tự động hoặc thiếu dịch vụ quản lý mạng đồ họa.

2.1. Nạp module driver và mở khóa thiết bị
------------------------------------------

1. Tìm các module driver mạng không dây (``.ko``) có sẵn trong hệ thống:

   .. code-block:: bash

      find /lib/modules/$(uname -r)/kernel/drivers/net/wireless -name "*.ko"

2. Mở khóa ``rfkill`` (nếu có) và nạp module theo đúng thứ tự phụ thuộc (module lõi/tiện ích trước, module driver chính sau):

   .. code-block:: bash

      rfkill unblock wifi 2>/dev/null || true

      # Ví dụ với chip Broadcom (brcm80211)
      insmod /lib/modules/$(uname -r)/kernel/drivers/net/wireless/broadcom/brcm80211/brcmutil/brcmutil.ko
      insmod /lib/modules/$(uname -r)/kernel/drivers/net/wireless/broadcom/brcm80211/brcmfmac/brcmfmac.ko

      # Ví dụ với chip NXP (mxm_wifiex)
      # insmod /lib/modules/$(uname -r)/kernel/drivers/net/wireless/nxp/mxm_wifiex/wlan_src/mlan.ko
      # insmod /lib/modules/$(uname -r)/kernel/drivers/net/wireless/nxp/mxm_wifiex/wlan_src/moal.ko

3. Bật giao diện ``wlan0`` lên trạng thái ``UP``:

   .. code-block:: bash

      ip link set wlan0 up

2.2. Quét mạng và kết nối bằng ``wpa_supplicant``
-------------------------------------------------

.. code-block:: bash

   # Quét danh sách các mạng Wi-Fi xung quanh
   iw dev wlan0 scan | grep -E "SSID:|signal:"

   # Tạo thư mục socket điều khiển và file cấu hình wpa_supplicant
   mkdir -p /var/run/wpa_supplicant
   {
     echo "ctrl_interface=/var/run/wpa_supplicant"
     wpa_passphrase "TEN_WIFI" "MAT_KHAU"
   } > /tmp/wpa.conf

   # Khởi chạy wpa_supplicant ở chế độ nền (-B)
   wpa_supplicant -B -i wlan0 -c /tmp/wpa.conf

   # Xác nhận trạng thái kết nối đạt COMPLETED
   wpa_cli -p /var/run/wpa_supplicant -i wlan0 status | grep -E "wpa_state|ssid|freq"

2.3. Xin địa chỉ IP qua DHCP
----------------------------

Sau khi ``wpa_state`` đạt ``COMPLETED`` (hoặc kernel báo ``link becomes ready``), cần gọi DHCP client để nhận địa chỉ IPv4 và cấu hình gateway:

.. code-block:: bash

   # Trên hệ thống nhúng dùng BusyBox
   udhcpc -i wlan0

   # Hoặc trên hệ thống dùng dhclient / NetworkManager
   # dhclient -v wlan0
   # nmcli dev wifi connect "TEN_WIFI" password "MAT_KHAU"

   # Kiểm tra lại địa chỉ IP đã được cấp
   ip -br addr show wlan0

3. Quy trình Debug sự cố mạng
=============================

Khi gặp lỗi không thấy giao diện mạng, không kết nối được Wi-Fi hoặc mất truy cập Internet, hãy kiểm tra lần lượt từ tầng phần cứng/kernel lên tầng ứng dụng.

3.1. Debug tầng Driver, Firmware và Bus phần cứng
-------------------------------------------------

.. code-block:: bash

   # Kiểm tra log kernel liên quan đến driver Wi-Fi, SDIO/MMC, firmware và lỗi khởi tạo
   dmesg | grep -iE "brcm|mwifiex|moal|wlan|sdio|mmc|firmware|cfg80211|err" | tail -n 35

   # Kiểm tra danh sách module đã nạp vào nhân
   lsmod

   # Kiểm tra phụ thuộc của một file module .ko trước khi insmod
   modinfo /duong/dan/toi/module.ko | grep depends

   # Kiểm tra thiết bị mạng và thiết bị trên bus SDIO trong sysfs
   ls -la /sys/class/net/ /sys/bus/sdio/devices/ 2>/dev/null

   # Kiểm tra các file firmware hiện có trong /lib/firmware
   ls -la /lib/firmware/ /lib/firmware/brcm/ /lib/firmware/nxp/ 2>/dev/null

.. warning::

   Nếu ``dmesg`` báo lỗi ``Direct firmware load for ... failed with error -2`` hoặc ``Unknown symbol`` khi chạy ``insmod``, cần bổ sung đúng file firmware vào ``/lib/firmware/`` hoặc nạp module phụ thuộc trước.

3.2. Debug tầng Kết nối IP, Định tuyến và DNS
---------------------------------------------

Thực hiện kiểm tra theo 3 bước cô lập lỗi dưới đây:

.. list-table:: Bảng khoanh vùng lỗi kết nối mạng
   :header-rows: 1
   :widths: 25 35 40

   * - Bước kiểm tra
     - Lệnh thực thi
     - Ý nghĩa & Hướng xử lý khi lỗi
   * - **Bước 1: Tầng IP**
     - ``ping -c 3 1.1.1.1``
     - Nếu thất bại dù đã có IP: kiểm tra lại ``ip route show default``, gateway hoặc tường lửa/NAT.
   * - **Bước 2: Phân giải DNS**
     - ``getent hosts google.com``
     - Nếu ``ping 1.1.1.1`` thành công nhưng bước này lỗi: kiểm tra ``/etc/resolv.conf`` hoặc ``systemd-resolved``.
   * - **Bước 3: Tầng HTTP/TLS**
     - ``curl -I --max-time 5 https://www.google.com``
     - Nếu bước 1 và 2 thành công nhưng bước này lỗi: kiểm tra proxy, ngày giờ hệ thống (``date``) gây lỗi chứng chỉ TLS, hoặc captive portal.

4. Tóm tắt nhanh các lệnh hay dùng
==================================

.. code-block:: bash

   # 1. Xem nhanh IP và trạng thái link
   ip -br addr && ip route show default

   # 2. Nạp driver Broadcom & bật wlan0 (i.MX7D SABRE)
   insmod /lib/modules/$(uname -r)/kernel/drivers/net/wireless/broadcom/brcm80211/brcmutil/brcmutil.ko
   insmod /lib/modules/$(uname -r)/kernel/drivers/net/wireless/broadcom/brcm80211/brcmfmac/brcmfmac.ko
   ip link set wlan0 up

   # 3. Kết nối Wi-Fi và nhận IP
   mkdir -p /var/run/wpa_supplicant
   { echo "ctrl_interface=/var/run/wpa_supplicant"; wpa_passphrase "SSID" "PASSWORD"; } > /tmp/wpa.conf
   wpa_supplicant -B -i wlan0 -c /tmp/wpa.conf
   udhcpc -i wlan0

   # 4. Kiểm tra thông mạng ra Internet
   ping -c 3 1.1.1.1 && getent hosts google.com