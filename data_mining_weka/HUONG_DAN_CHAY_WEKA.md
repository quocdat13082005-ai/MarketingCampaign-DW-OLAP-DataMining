# HƯỚNG DẪN KHAI PHÁ LUẬT KẾT HỢP (APRIORI & FP-GROWTH) TRÊN WEKA

Thư mục `data_mining_weka/` chứa tệp dữ liệu giỏ hàng chuẩn **`03_weka_association_apriori_fpgrowth.arff`** (`2.232` khách hàng sạch, 8 thuộc tính nhị phân `{False, True}` gồm 6 nhóm sản phẩm chi tiêu mức cao: `High_Wines`, `High_Fruits`, `High_Meat`, `High_Fish`, `High_Sweets`, `High_Gold` và 2 đặc trưng bổ trợ `High_Income`, `No_Children`).

---

## 1. Nạp dữ liệu vào Weka Explorer
1. Mở **Weka GUI Chooser** → chọn **Explorer**.
2. Tại tab **Preprocess** → bấm **Open file...** → chọn `03_weka_association_apriori_fpgrowth.arff`.
3. Kiểm tra góc trái hiển thị: `Instances: 2232`, `Attributes: 8`.

---

## 2. Chạy thuật toán `Apriori`
1. Chuyển sang tab **Associate**.
2. Bấm **Choose** → chọn **`Apriori`**.
3. Nhấp vào dòng tham số cạnh nút *Choose*, chỉnh:
   * `lowerBoundMinSupport`: **`0.25`**
   * `minMetric`: **`0.7`**
   * `numRules`: **`15`**
   * Bấm **OK**.
4. Bấm **Start** → xem mục **Best rules found** kèm `conf`, `lift`, `lev`, `conv`.

---

## 3. Chạy thuật toán `FPGrowth`
1. Tại tab **Associate**, bấm **Choose** → chọn **`FPGrowth`**.
2. Nhấp vào dòng tham số cạnh nút *Choose*, chỉnh:
   * `positiveIndex`: **`2`** *(chỉ tìm luật khẳng định `=True`, tránh lẫn luật `=False`)*
   * `lowerBoundMinSupport`: **`0.25`**
   * `minMetric`: **`0.7`**
   * `numRulesToFind`: **`15`**
   * Bấm **OK**.
3. Bấm **Start** → xem Top 15 luật khẳng định mạnh nhất để thiết kế gói Combo bán chéo sản phẩm (Cross-selling).
