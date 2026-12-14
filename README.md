# Xây dựng Kho dữ liệu OLAP và Khai phá Luật kết hợp (Apriori & FP-Growth) phục vụ gợi ý Combo Bán chéo sản phẩm

Đồ án cuối môn **Tạo kho và Khai phá dữ liệu** sử dụng bộ dữ liệu *Marketing Campaign (Customer Personality Analysis)* (`marketing_campaign.csv` — nguồn gốc doanh nghiệp **iFood Brazil**, 2.240 khách hàng, 6 nhóm sản phẩm: Rượu vang, Thịt, Hải sản, Trái cây, Đồ ngọt, Hàng cao cấp).

## Mục tiêu dự án
* **Phần 1 — Kho dữ liệu OLAP:** Thiết kế Lược đồ hình sao (Star Schema) trên SQL Server và dựng khối OLAP Cube trên Visual Studio (SSAS) để phân tích đa chiều chi tiêu sản phẩm, kênh mua hàng và hiệu quả chiến dịch.
* **Phần 2 — Khai phá Luật kết hợp (`Apriori` & `FP-Growth`):** Trả lời câu hỏi ***"Nên chào bán combo sản phẩm nào?"*** — tìm các nhóm sản phẩm thường được mua kèm nhau để thiết kế gói bán chéo (Cross-selling) và bố trí danh mục sản phẩm nhằm tăng giá trị giỏ hàng.

## Cấu trúc dự án

```text
├── marketing_campaign.csv                         # Dữ liệu nguồn cố định (TSV)
├── app_mini_weka.py                               # Ứng dụng Web Python (Streamlit) chuyên sâu Luật kết hợp & Gợi ý Combo
├── data_warehouse/                                # PHẦN 1A: Kho dữ liệu Star Schema (SQL Server + ETL)
│   ├── 01_create_star_schema_sqlserver.sql        # DDL tạo 5 bảng Dim & 3 bảng Fact
│   ├── 02_etl_pipeline.py                         # ETL làm sạch, tạo đặc trưng & Unpivot
│   ├── 02_load_data_sqlserver.sql                 # BULK INSERT nạp dữ liệu vào SQL Server
│   ├── 03_olap_queries.sql                        # Truy vấn OLAP (ROLLUP, CUBE, SLICE, DICE, PIVOT)
│   ├── dw_marketing.db                            # Bản sao SQLite kiểm thử nhanh
│   └── star_schema_csv/                           # 8 file CSV chuẩn Star Schema
├── MarketingCampaign_DW_OLAP/                     # PHẦN 1B: Khối OLAP SSAS (Visual Studio)
│   └── MarketingCampaign_DW_OLAP/                 # Data Source, DSV, 5 Dimensions, Cube & MDX
├── data_mining_python/                            # PHẦN 2A: Khai phá Luật kết hợp bằng Python
│   ├── Marketing_Campaign_Data_Mining.ipynb       # Notebook hoàn chỉnh (Apriori vs FP-Growth + Network Graph)
│   └── charts/                                    # 3 biểu đồ kết quả xuất sẵn
└── data_mining_weka/                              # PHẦN 2B: Khai phá Luật kết hợp bằng Weka
    ├── 03_weka_association_apriori_fpgrowth.arff  # Dữ liệu giỏ hàng nhị phân chuẩn Weka
    └── HUONG_DAN_CHAY_WEKA.md                     # Hướng dẫn chạy Apriori & FPGrowth trên Weka
```

## Chạy ứng dụng Web Python (Streamlit)
```powershell
python -m streamlit run app_mini_weka.py
```
Ứng dụng sử dụng cố định bộ dữ liệu `marketing_campaign.csv`, gồm 3 tab:
1. **Tổng quan Giỏ hàng & Tiền xử lý:** Cơ cấu chi tiêu & ma trận đồng xuất hiện 6 nhóm sản phẩm.
2. **Khai phá Apriori vs FP-Growth & Sơ đồ Mạng lưới:** So sánh tốc độ, sơ đồ mạng lưới mũi tên (`NetworkX`), phân bố Support–Confidence–Lift và bộ lọc luật.
3. **Công cụ Gợi ý Combo Bán chéo (Cross-Selling):** Chọn sản phẩm trong giỏ hàng để hệ thống tự động đề xuất sản phẩm bán kèm.
