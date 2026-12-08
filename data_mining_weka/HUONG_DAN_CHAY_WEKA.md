# HƯỚNG DẪN KHAI PHÁ DỮ LIỆU ĐỘC LẬP TRÊN WEKA

Thư mục `data_mining_weka/` đã chuẩn bị sẵn **3 tệp `.arff` sạch (2.232 khách hàng)** được thiết kế riêng cho từng nhóm thuật toán trong đề cương môn học để **Weka nhận đúng kiểu dữ liệu và sáng nút Start ngay lập tức**.

---

## 1. Bài toán Phân cụm — Thuật toán K-Means (`SimpleKMeans`)
* **Tệp sử dụng:** `01_weka_clustering_kmeans.arff` (6 thuộc tính số: `Income`, `Age`, `TotalChildren`, `Recency`, `TotalSpending`, `TotalPurchases`).
* **Thao tác trên Weka Explorer:**
  1. Mở **Weka GUI Chooser** → chọn **Explorer**.
  2. Tab **Preprocess** → **Open file...** → chọn `01_weka_clustering_kmeans.arff`.
  3. Chuyển sang tab **Cluster** → bấm **Choose** → chọn **`SimpleKMeans`**.
  4. Nhấp vào dòng chữ `SimpleKMeans ...` để mở cửa sổ cấu hình:
     * `numClusters`: đặt **`4`** (hoặc thử lần lượt 3, 4, 5 để so sánh `Within cluster sum of squared errors`).
     * `seed`: đặt `42`.
     * `distanceFunction`: giữ mặc định `EuclideanDistance` (Weka tự động chuẩn hóa về `[0, 1]`).
  5. Bấm **Start** → xem bảng **Final cluster centroids** (trung tâm 4 cụm) và tỷ lệ % khách hàng mỗi cụm.
  6. *(Chụp biểu đồ cụm)*: Chuột phải kết quả trong **Result list** → **Visualize cluster assignments** → đổi trục X = `Income`, Y = `TotalSpending`, Color = `Cluster`.

---

## 2. Bài toán Phân lớp — `J48 (C4.5 / ID3)`, `CART`, `Naive Bayes`
* **Tệp sử dụng:** `02_weka_classification_j48_cart_nb.arff` (22 thuộc tính đầu vào + nhãn lớp cuối cùng `Response {0, 1}`).
* **Thao tác trên Weka Explorer:**
  1. Tab **Preprocess** → **Open file...** → chọn `02_weka_classification_j48_cart_nb.arff`.
  2. Chuyển sang tab **Classify**, đảm bảo ô chọn lớp phía dưới là **`(Nom) Response`**.
  3. Ở mục **Test options**, chọn **Cross-validation (Folds: 10)** *(hoặc Percentage split: 80%)*.
  4. Chạy lần lượt **3 thuật toán** và ghi lại bảng so sánh (`Correctly Classified Instances`, `Precision`, `Recall`, `F-Measure`, `ROC Area` của lớp `1`, và `Confusion Matrix`):
     * **Thuật toán 1 — C4.5 / ID3:** Bấm **Choose** → `trees` → **`J48`** → bấm **Start**.
       * *Xem cây quyết định:* Chuột phải vào kết quả `trees.J48` trong **Result list** → chọn **Visualize tree** (chụp ảnh đưa vào báo cáo!).
     * **Thuật toán 2 — CART:** Bấm **Choose** → `trees` → **`SimpleCart`** *(nếu Weka 3.8+ chưa cài gói SimpleCart, vào **Tools → Package Manager** tìm và cài `simpleCart`, hoặc dùng **`REPTree`** làm cây quyết định thay thế)* → bấm **Start**.
     * **Thuật toán 3 — Naive Bayes:** Bấm **Choose** → `bayes` → **`NaiveBayes`** → bấm **Start**.
  5. *(Tùy chọn xử lý mất cân bằng lớp trên Weka)*: Trong tab **Preprocess** → **Filter → Choose → supervised → instance → SMOTE** (nếu đã cài package SMOTE) hoặc dùng **CostSensitiveClassifier** với ma trận chi phí (`FP = 3`, `FN = 8`).

---

## 3. Bài toán Luật kết hợp — `Apriori` và `FP-Growth`
* **Tệp sử dụng:** `03_weka_association_apriori_fpgrowth.arff` (8 thuộc tính nhị phân `{False, True}`: `High_Wines`, `High_Fruits`, `High_Meat`, `High_Fish`, `High_Sweets`, `High_Gold`, `High_Income`, `No_Children`).
* **Thao tác trên Weka Explorer:**
  1. Tab **Preprocess** → **Open file...** → chọn `03_weka_association_apriori_fpgrowth.arff`.
  2. Chuyển sang tab **Associate**:
     * **Thuật toán 1 — Apriori:**
       * Bấm **Choose** → chọn **`Apriori`**.
       * Nhấp vào cấu hình: `lowerBoundMinSupport = 0.25`, `minMetric = 0.7`, `numRules = 15`.
       * Bấm **Start** → xem **Best rules found** kèm `conf`, `lift`, `lev`, `conv`.
     * **Thuật toán 2 — FP-Growth:**
       * Bấm **Choose** → chọn **`FPGrowth`**.
       * Nhấp vào cấu hình: `lowerBoundMinSupport = 0.25`, `minMetric = 0.7`, `numRulesToFind = 15`, `positiveIndex = 2` *(tương ứng giá trị `True`)*.
       * Bấm **Start** → xem tập luật tìm được (tập trung đúng các luật khẳng định `= True`) và so sánh kết quả với Apriori.
