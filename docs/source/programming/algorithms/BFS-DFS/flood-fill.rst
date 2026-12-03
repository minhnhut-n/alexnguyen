Thuật toán Flood Fill
=====================

.. rubric:: Giới thiệu

**Flood Fill** (hay thuật toán loang / tô loang) là một kỹ thuật duyệt và lan truyền trên lưới hai chiều (*grid* / ma trận 2D) hoặc đồ thị nhằm tìm và cập nhật toàn bộ các phần tử **liên thông** với một điểm xuất phát (*seed*) theo điều kiện cho trước.

* **Đồ họa và xử lý ảnh:** Hoạt động tương tự công cụ *Paint Bucket*, lan màu mới qua các vùng liền kề cùng màu gốc cho đến khi gặp biên khác màu, hoặc hỗ trợ tách vùng và đếm thành phần liên thông.
* **Thuật toán lưới và hệ thống:** Áp dụng cho bài toán *connected components*, mê cung, mô phỏng lan truyền hoặc tìm vùng khả dụng trên không gian rời rạc.
* **Bản chất duyệt đồ thị:** Mỗi ô trên lưới tương ứng một đỉnh và các ô kề cận hợp lệ tương ứng các cạnh của một đồ thị ẩn.

.. code-block:: text

   [Seed (r0, c0)] ---> Kiểm tra biên & điều kiện màu/trạng thái
                                |
          +---------------------+---------------------+
          |                     |                     |
          v                     v                     v
   [Duyệt đệ quy DFS]   [Duyệt hàng đợi BFS]  [Duyệt ngăn xếp / Scanline]
          |                     |                     |
          +----------+----------+---------------------+
                     |
                     v
      Cập nhật giá trị & đánh dấu đã thăm

---

.. rubric:: 1. Bài toán và điều kiện liên thông

Xét ma trận hai chiều kích thước ``M x N`` với mỗi ô ``(r, c)`` có giá trị ``grid[r][c]``. Xuất phát từ ô ``(sr, sc)`` có giá trị ban đầu ``old_color``, thuật toán cần chuyển các ô liên thông sang ``new_color`` (với điều kiện ``new_color != old_color``).

.. list-table:: Các mô hình liên thông và điều kiện lan truyền trên lưới 2D
   :header-rows: 1
   :widths: 24 38 38

   * - Thành phần
     - Đặc điểm / Công thức
     - Ý nghĩa thực tế
   * - Liên thông 4 hướng
     - 4 ô kề cạnh: ``(-1, 0)``, ``(1, 0)``, ``(0, -1)``, ``(0, 1)``
     - Chỉ đi ngang hoặc dọc, không đi chéo qua góc
   * - Liên thông 8 hướng
     - 4 hướng kề cạnh cộng thêm 4 đường chéo ``(+-1, +-1)``
     - Cho phép vùng loang đi qua các góc nhọn của biên
   * - Điều kiện biên và trạng thái
     - ``0 <= r < M``, ``0 <= c < N`` và ô chưa thăm / khớp điều kiện
     - Ngăn truy cập ngoài mảng và tránh lặp vô hạn

.. note::

   Khi triển khai thực tế, luôn kiểm tra sớm trường hợp ``old_color == new_color`` trước khi duyệt để tránh duyệt lại toàn bộ vùng liên thông một cách dư thừa.

---

.. rubric:: 2. Kiến trúc triển khai và các phương pháp duyệt

Tùy vào kích thước lưới và giới hạn bộ nhớ (*call stack* hoặc *heap*), Flood Fill thường được triển khai theo *DFS* đệ quy, *BFS* bằng hàng đợi, *DFS* lặp bằng ngăn xếp tường minh, hoặc *Scanline* theo từng dòng ngang.

.. code-block:: text

   +---------------------------------------------------------------+
   |                         Grid (M x N)                          |
   |   (r-1, c)   |   (r, c-1)  -->  [ (r, c) ]  <--  (r, c+1)     |
   |              |                   |                           |
   |              |                   v                           |
   |              |               (r+1, c)                          |
   +--------------+------------------------------------------------+
                                   |
        +--------------------------+--------------------------+
        |                                                     |
        v                                                     v
   [Recursive / Iterative DFS]                         [BFS Queue (deque)]
   Đi sâu theo từng nhánh;                           Loang theo từng lớp;
   dễ tràn stack nếu lưới lớn.                       an toàn stack, dễ kiểm soát.

**2.1. Triển khai BFS dùng deque và DFS đệ quy trong Python**

.. code-block:: python

   from collections import deque


   def flood_fill_bfs(grid, sr, sc, new_color):
       rows, cols = len(grid), len(grid[0])
       old_color = grid[sr][sc]
       if old_color == new_color:
           return grid

       queue = deque([(sr, sc)])
       grid[sr][sc] = new_color

       while queue:
           r, c = queue.popleft()
           for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
               nr, nc = r + dr, c + dc
               if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == old_color:
                   grid[nr][nc] = new_color
                   queue.append((nr, nc))

       return grid

.. list-table:: So sánh các biến thể triển khai Flood Fill
   :header-rows: 1
   :widths: 22 39 39

   * - Biến thể
     - Ưu điểm
     - Hạn chế / Lưu ý
   * - Đệ quy *DFS*
     - Code gọn, rõ ý tưởng duyệt theo nhánh
     - Dễ gặp ``RecursionError`` hoặc tràn *stack* trên lưới lớn
   * - *BFS* dùng hàng đợi
     - Không phụ thuộc độ sâu *call stack*, dễ mở rộng bài toán khoảng cách
     - Cần đánh dấu/đổi màu ngay lúc ``append`` để tránh đẩy trùng ô
   * - *Scanline* theo hàng
     - Tô trọn đoạn ngang liên tục, giảm số lần đẩy/lấy phần tử
     - Logic kiểm tra đoạn *span* ở hàng trên/dưới phức tạp hơn

---

.. rubric:: 3. Ngữ cảnh thực tế và tối ưu tài nguyên

Trong các bài toán quy mô lớn hoặc môi trường có giới hạn bộ nhớ (*embedded*, xử lý ảnh độ phân giải cao), việc chọn cấu trúc dữ liệu và thứ tự đánh dấu quyết định trực tiếp đến hiệu năng.

.. list-table:: Các lưu ý vận hành và tối ưu cho Flood Fill
   :header-rows: 1
   :widths: 24 38 38

   * - Khía cạnh
     - Cách làm khuyến nghị
     - Rủi ro nếu bỏ qua
   * - Đánh dấu đã thăm (*visited*)
     - Đổi màu hoặc đánh dấu ngay thời điểm đưa vào ``queue`` / ``stack``
     - Một ô bị đẩy vào hàng đợi nhiều lần, tăng bộ nhớ và thời gian
   * - Tọa độ ma trận
     - Thống nhất ``(row, col)`` với ``0 <= row < rows`` và ``0 <= col < cols``
     - Dễ đảo ``x``/``y`` gây ``IndexError`` hoặc loang sai trục
   * - Vùng ngang rộng
     - Cân nhắc *Scanline* hoặc *iterative DFS* thay vì đệ quy sâu
     - *Call stack* quá tải gây dừng chương trình đột ngột

---

.. rubric:: So sánh chi tiết DFS đệ quy và BFS hàng đợi

.. list-table:: Đối chiếu DFS đệ quy và BFS bằng hàng đợi
   :header-rows: 1
   :widths: 24 38 38

   * - Tiêu chí
     - *DFS* đệ quy
     - *BFS* (``collections.deque``)
   * - Cấu trúc lưu trạng thái
     - *Call stack* của hệ thống / trình thông dịch
     - Hàng đợi tường minh trên *heap*
   * - Độ phức tạp thời gian
     - ``O(M * N)`` trong trường hợp xấu nhất
     - ``O(M * N)`` trong trường hợp xấu nhất
   * - Độ phức tạp không gian
     - ``O(M * N)`` (chịu giới hạn độ sâu đệ quy)
     - ``O(M * N)`` (ổn định hơn trên lưới sâu/rộng)
   * - Mức độ an toàn trên lưới lớn
     - Thấp nếu vùng liên thông dài hoặc rộng
     - Cao hơn vì tránh tràn *call stack*

.. code-block:: python

   # Ví dụ DFS đệ quy gọn cho lưới nhỏ
   def flood_fill_dfs(grid, r, c, new_color):
       rows, cols = len(grid), len(grid[0])
       old_color = grid[r][c]
       if old_color == new_color:
           return grid

       def dfs(x, y):
           if not (0 <= x < rows and 0 <= y < cols):
               return
           if grid[x][y] != old_color:
               return
           grid[x][y] = new_color
           for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
               dfs(x + dx, y + dy)

       dfs(r, c)
       return grid

.. code-block:: python

   # Ví dụ BFS bằng deque cho lưới lớn hơn
   from collections import deque


   def flood_fill_queue(grid, sr, sc, new_color):
       rows, cols = len(grid), len(grid[0])
       old_color = grid[sr][sc]
       if old_color == new_color:
           return grid

       q = deque([(sr, sc)])
       grid[sr][sc] = new_color
       while q:
           r, c = q.popleft()
           for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
               nr, nc = r + dr, c + dc
               if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == old_color:
                   grid[nr][nc] = new_color
                   q.append((nr, nc))
       return grid

---

.. rubric:: Tóm tắt nhanh

* Xác định rõ *4-connected* hay *8-connected* và kiểm tra ``old_color != new_color`` ngay từ đầu.
* Ưu tiên *BFS* với ``collections.deque`` hoặc ngăn xếp tường minh khi làm việc với lưới lớn để tránh giới hạn đệ quy.
* Luôn đánh dấu hoặc cập nhật ô ngay lúc đưa vào cấu trúc duyệt để mỗi ô chỉ được xử lý tối đa một lần.
* Kiểm soát chặt chẽ chỉ số biên ``0 <= row < rows`` và ``0 <= col < cols`` trong mọi bước lan truyền.

---

.. rubric:: Tài liệu tham khảo

* `Python collections.deque Documentation <https://docs.python.org/3/library/collections.html#collections.deque>`_
* `Introduction to Algorithms (CLRS) — Graph Traversal (BFS and DFS) <https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/>`_
* `Computer Graphics: Principles and Practice — Flood Fill & Scanline Concepts <https://www.informit.com/store/computer-graphics-principles-and-practice-9780321399526>`_