# Xây dựng Kho dữ liệu OLAP và Khai phá dữ liệu hành vi khách hàng nhằm tối ưu hóa chiến dịch Marketing

Đồ án cuối môn **Tạo kho và Khai phá dữ liệu** sử dụng bộ dữ liệu *Marketing Campaign (Customer Personality Analysis)* (`marketing_campaign.csv` — 2.240 khách hàng, 29 thuộc tính).

## Cấu trúc dự án

```text
├── marketing_campaign.csv                    # Dữ liệu nguồn gốc (TSV)
├── data_warehouse/                           # PHẦN 1A: Kho dữ liệu Star Schema (SQL Server + ETL)
│   ├── 01_create_star_schema_sqlserver.sql   # DDL tạo 5 bảng Dim & 3 bảng Fact
│   ├── 02_etl_pipeline.py                    # ETL làm sạch, tạo đặc trưng & Unpivot
│   ├── 02_load_data_sqlserver.sql            # BULK INSERT nạp dữ liệu vào SQL Server
│   ├── 03_olap_queries.sql                   # Truy vấn OLAP (ROLLUP, CUBE, SLICE, DICE, PIVOT)
│   ├── dw_marketing.db                       # Bản sao SQLite kiểm thử nhanh
│   └── star_schema_csv/                      # 8 file CSV chuẩn Star Schema
├── MarketingCampaign_DW_OLAP/                # PHẦN 1B: Khối OLAP SSAS (Visual Studio)
│   └── MarketingCampaign_DW_OLAP/            # Data Source, DSV, 5 Dimensions, Cube & MDX
├── data_mining_python/                       # PHẦN 2A: Khai phá dữ liệu độc lập bằng Python
│   ├── Marketing_Campaign_Data_Mining.ipynb  # Notebook hoàn chỉnh (K-Means, ID3/C4.5, CART, NB, Apriori, FP-Growth)
│   └── charts/                               # 6 biểu đồ kết quả xuất sẵn
└── data_mining_weka/                         # PHẦN 2B: Khai phá dữ liệu độc lập bằng Weka
    ├── 01_weka_clustering_kmeans.arff        # Dữ liệu cho SimpleKMeans
    ├── 02_weka_classification_j48_cart_nb.arff # Dữ liệu cho J48, SimpleCart, NaiveBayes
    ├── 03_weka_association_apriori_fpgrowth.arff # Dữ liệu cho Apriori & FPGrowth
    └── HUONG_DAN_CHAY_WEKA.md                # Hướng dẫn thao tác từng bước trên Weka
```

## Tóm tắt kết quả chính

1. **Kho dữ liệu OLAP (Star Schema + SSAS Cube):**
   - Chuẩn hóa 2.232 khách hàng sạch (99,64%) thành 5 bảng Dimension (`Dim_Date`, `Dim_Customer`, `Dim_Product_Category`, `Dim_Channel`, `Dim_Campaign`) và 3 bảng Fact (`Fact_Customer_Spending`, `Fact_Channel_Activity`, `Fact_Campaign_Response`).
   - Phát hiện chiến dịch gửi đại trà đều thua lỗ (Chiến dịch 6 tốt nhất vẫn lỗ `-3.044`), làm cơ sở nghiệp vụ cho bài toán Khai phá dữ liệu.

2. **Khai phá dữ liệu (Python & Weka):**
   - **Phân cụm (`K-Means`, K=4):** Tách rõ nhóm **VIP** (`536` KH, thu nhập TB `77.371`, chi tiêu TB `1.437,4`, tỷ lệ phản hồi `30,78%`) khỏi các nhóm chi tiêu thấp.
   - **Phân lớp (`ID3/C4.5`, `CART`, `Naive Bayes`):** Chuyển lợi nhuận chiến dịch trên tập Test từ **lỗ `-615`** (gửi đại trà) sang **lãi `+150`** (CART, Accuracy `80,76%`, F1 `49,41%`), **`+100`** (Naive Bayes, ROC-AUC `0,7811`) và **`+51`** (ID3/C4.5).
   - **Luật kết hợp (`Apriori` & `FP-Growth`):** Tìm ra **116 tập phổ biến** và **885 luật bán chéo** (`Lift` tối đa `2,42`), trong đó `FP-Growth` nhanh hơn `Apriori` **3,27 lần**.
