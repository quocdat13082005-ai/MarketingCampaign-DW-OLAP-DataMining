"""
ETL Pipeline: Xây dựng Kho dữ liệu OLAP (Star Schema) từ marketing_campaign.csv
- Extract: Đọc dữ liệu nguồn định dạng TSV
- Transform: Làm sạch (missing, outliers, chuẩn hóa nhãn), tạo thuộc tính dẫn xuất, Unpivot bảng Fact
- Load: Xuất bộ file CSV chuẩn Star Schema (cho SQL Server / SSIS / Power BI) và nạp vào SQLite DW
"""

import os
import sqlite3
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_FILE = os.path.join(BASE_DIR, "marketing_campaign.csv")
DW_DIR = os.path.join(BASE_DIR, "data_warehouse")
CSV_OUT_DIR = os.path.join(DW_DIR, "star_schema_csv")
SQLITE_DB = os.path.join(DW_DIR, "dw_marketing.db")

os.makedirs(CSV_OUT_DIR, exist_ok=True)


def run_etl():
    # =========================================================================
    # 1. EXTRACT
    # =========================================================================
    df = pd.read_csv(SOURCE_FILE, sep="\t")
    initial_rows = len(df)
    print(f"[EXTRACT] Đã đọc {initial_rows} dòng x {df.shape[1]} cột từ marketing_campaign.csv")

    # =========================================================================
    # 2. TRANSFORM (LÀM SẠCH & CHUẨN HÓA)
    # =========================================================================
    # 2.1. Chuyển đổi định dạng ngày
    df["Dt_Customer"] = pd.to_datetime(df["Dt_Customer"], format="%d-%m-%Y")

    # 2.2. Loại bỏ ngoại lai năm sinh (< 1940: 1893, 1899, 1900)
    bad_birth = df["Year_Birth"] < 1940
    print(f"[CLEAN] Loại bỏ {bad_birth.sum()} dòng ngoại lai Year_Birth < 1940")
    df = df[~bad_birth].copy()

    # 2.3. Loại bỏ ngoại lai thu nhập bất thường (Income == 666666)
    bad_income = df["Income"] == 666666
    print(f"[CLEAN] Loại bỏ {bad_income.sum()} dòng ngoại lai Income = 666666")
    df = df[~bad_income].copy()

    # 2.4. Loại bỏ nhãn nhiễu Marital_Status ('Absurd', 'YOLO')
    bad_marital = df["Marital_Status"].isin(["Absurd", "YOLO"])
    print(f"[CLEAN] Loại bỏ {bad_marital.sum()} dòng nhãn nhiễu Marital_Status (Absurd, YOLO)")
    df = df[~bad_marital].copy()

    # 2.5. Xử lý giá trị thiếu Income bằng trung vị theo trình độ học vấn (Education)
    missing_income = df["Income"].isnull().sum()
    df["Income"] = df.groupby("Education")["Income"].transform(lambda s: s.fillna(s.median()))
    print(f"[CLEAN] Điền {missing_income} giá trị thiếu của Income bằng median theo nhóm Education")

    # 2.6. Tạo thuộc tính dẫn xuất phục vụ phân tích OLAP
    ref_date = pd.Timestamp("2014-07-01")
    df["Age"] = 2014 - df["Year_Birth"]
    df["AgeGroup"] = pd.cut(
        df["Age"],
        bins=[0, 29, 44, 59, 120],
        labels=["<30", "30-44", "45-59", "60+"],
    ).astype(str)

    df["EducationGroup"] = df["Education"].map({
        "Basic": "Undergraduate",
        "Graduation": "Undergraduate",
        "2n Cycle": "Postgraduate",
        "Master": "Postgraduate",
        "PhD": "Postgraduate",
    })

    df["MaritalGroup"] = df["Marital_Status"].map({
        "Married": "Partner",
        "Together": "Partner",
        "Single": "Single",
        "Divorced": "Single",
        "Widow": "Single",
        "Alone": "Single",
    })

    df["IncomeGroup"] = pd.cut(
        df["Income"],
        bins=[-1, 30000, 55000, 80000, 1_000_000],
        labels=["Low (<30k)", "Medium (30k-55k)", "High (55k-80k)", "Very High (>80k)"],
    ).astype(str)

    df["TotalChildren"] = df["Kidhome"] + df["Teenhome"]
    df["HasChildren"] = (df["TotalChildren"] > 0).astype(int)
    df["CustomerTenureDays"] = (ref_date - df["Dt_Customer"]).dt.days
    df["RecencyGroup"] = pd.cut(
        df["Recency"],
        bins=[-1, 30, 60, 100],
        labels=["Active (0-30d)", "Warm (31-60d)", "Cold (61-99d)"],
    ).astype(str)

    df = df.reset_index(drop=True)
    df["CustomerKey"] = df.index + 1
    df["EnrollDateKey"] = df["Dt_Customer"].dt.strftime("%Y%m%d").astype(int)

    print(f"[TRANSFORM] Số khách hàng sạch sau ETL: {len(df)} (giữ lại {len(df)/initial_rows*100:.2f}%)")

    # =========================================================================
    # 3. XÂY DỰNG CÁC BẢNG DIMENSION
    # =========================================================================

    # 3.1. Dim_Date (đầy đủ tất cả các ngày từ min đến max Dt_Customer)
    all_dates = pd.date_range(df["Dt_Customer"].min(), df["Dt_Customer"].max(), freq="D")
    dim_date = pd.DataFrame({
        "DateKey": all_dates.strftime("%Y%m%d").astype(int),
        "FullDate": all_dates.strftime("%Y-%m-%d"),
        "DayOfMonth": all_dates.day,
        "MonthNumber": all_dates.month,
        "MonthName": all_dates.strftime("%B"),
        "QuarterNumber": all_dates.quarter,
        "QuarterName": "Q" + all_dates.quarter.astype(str),
        "YearNumber": all_dates.year,
        "DayOfWeekName": all_dates.strftime("%A"),
        "IsWeekend": all_dates.dayofweek.isin([5, 6]).astype(int),
    })

    # 3.2. Dim_Customer
    dim_customer = df[[
        "CustomerKey", "ID", "Year_Birth", "Age", "AgeGroup",
        "Education", "EducationGroup", "Marital_Status", "MaritalGroup",
        "Income", "IncomeGroup", "Kidhome", "Teenhome", "TotalChildren",
        "HasChildren", "CustomerTenureDays", "Recency", "RecencyGroup",
        "NumWebVisitsMonth", "Complain"
    ]].rename(columns={
        "ID": "CustomerID",
        "Year_Birth": "YearBirth",
        "Marital_Status": "MaritalStatusRaw",
    })

    # 3.3. Dim_Product_Category
    dim_product = pd.DataFrame([
        (1, "MntWines",         "Rượu vang (Wines)",        "Đồ uống"),
        (2, "MntFruits",        "Trái cây (Fruits)",        "Thực phẩm tươi sống"),
        (3, "MntMeatProducts",  "Thịt (Meat)",              "Thực phẩm tươi sống"),
        (4, "MntFishProducts",  "Hải sản (Fish)",           "Thực phẩm tươi sống"),
        (5, "MntSweetProducts", "Đồ ngọt (Sweets)",         "Bánh kẹo"),
        (6, "MntGoldProds",     "Sản phẩm cao cấp (Gold)",  "Hàng cao cấp"),
    ], columns=["ProductKey", "CategoryCode", "CategoryName", "ProductGroup"])

    # 3.4. Dim_Channel
    dim_channel = pd.DataFrame([
        (1, "NumWebPurchases",     "Website",    "Online"),
        (2, "NumCatalogPurchases", "Catalog",    "Gián tiếp"),
        (3, "NumStorePurchases",   "Cửa hàng",   "Offline"),
        (4, "NumDealsPurchases",   "Khuyến mãi", "Khuyến mãi"),
    ], columns=["ChannelKey", "ChannelCode", "ChannelName", "ChannelType"])

    # 3.5. Dim_Campaign
    dim_campaign = pd.DataFrame([
        (1, "AcceptedCmp1", "Chiến dịch 1 (Cmp1)",       1, 3.0, 11.0),
        (2, "AcceptedCmp2", "Chiến dịch 2 (Cmp2)",       2, 3.0, 11.0),
        (3, "AcceptedCmp3", "Chiến dịch 3 (Cmp3)",       3, 3.0, 11.0),
        (4, "AcceptedCmp4", "Chiến dịch 4 (Cmp4)",       4, 3.0, 11.0),
        (5, "AcceptedCmp5", "Chiến dịch 5 (Cmp5)",       5, 3.0, 11.0),
        (6, "Response",     "Chiến dịch gần nhất (Cmp6)", 6, 3.0, 11.0),
    ], columns=["CampaignKey", "CampaignCode", "CampaignName", "CampaignOrder", "CostPerContact", "RevenuePerAccept"])

    # =========================================================================
    # 4. XÂY DỰNG CÁC BẢNG FACT (UNPIVOT)
    # =========================================================================

    # 4.1. Fact_Customer_Spending
    prod_map = dict(zip(dim_product["CategoryCode"], dim_product["ProductKey"]))
    fact_spending = df.melt(
        id_vars=["CustomerKey", "EnrollDateKey"],
        value_vars=list(prod_map.keys()),
        var_name="CategoryCode",
        value_name="AmountSpent",
    )
    fact_spending["ProductKey"] = fact_spending["CategoryCode"].map(prod_map)
    fact_spending = fact_spending[["CustomerKey", "EnrollDateKey", "ProductKey", "AmountSpent"]]
    fact_spending.insert(0, "SpendingFactKey", range(1, len(fact_spending) + 1))

    # 4.2. Fact_Channel_Activity
    chan_map = dict(zip(dim_channel["ChannelCode"], dim_channel["ChannelKey"]))
    fact_channel = df.melt(
        id_vars=["CustomerKey", "EnrollDateKey"],
        value_vars=list(chan_map.keys()),
        var_name="ChannelCode",
        value_name="PurchaseCount",
    )
    fact_channel["ChannelKey"] = fact_channel["ChannelCode"].map(chan_map)
    fact_channel = fact_channel[["CustomerKey", "EnrollDateKey", "ChannelKey", "PurchaseCount"]]
    fact_channel.insert(0, "ChannelFactKey", range(1, len(fact_channel) + 1))

    # 4.3. Fact_Campaign_Response
    cmp_map = dict(zip(dim_campaign["CampaignCode"], dim_campaign["CampaignKey"]))
    fact_campaign = df.melt(
        id_vars=["CustomerKey", "EnrollDateKey"],
        value_vars=list(cmp_map.keys()),
        var_name="CampaignCode",
        value_name="AcceptedFlag",
    )
    fact_campaign["CampaignKey"] = fact_campaign["CampaignCode"].map(cmp_map)
    fact_campaign["ContactCost"] = 3.0
    fact_campaign["ExpectedRevenue"] = np.where(fact_campaign["AcceptedFlag"] == 1, 11.0, 0.0)
    fact_campaign["NetProfit"] = fact_campaign["ExpectedRevenue"] - fact_campaign["ContactCost"]
    fact_campaign = fact_campaign[[
        "CustomerKey", "EnrollDateKey", "CampaignKey",
        "AcceptedFlag", "ContactCost", "ExpectedRevenue", "NetProfit"
    ]]
    fact_campaign.insert(0, "CampaignFactKey", range(1, len(fact_campaign) + 1))

    # =========================================================================
    # 5. LOAD (XUẤT CSV & NẠP VÀO SQLITE DATA WAREHOUSE)
    # =========================================================================
    tables = {
        "Dim_Date": dim_date,
        "Dim_Customer": dim_customer,
        "Dim_Product_Category": dim_product,
        "Dim_Channel": dim_channel,
        "Dim_Campaign": dim_campaign,
        "Fact_Customer_Spending": fact_spending,
        "Fact_Channel_Activity": fact_channel,
        "Fact_Campaign_Response": fact_campaign,
    }

    for name, table_df in tables.items():
        csv_path = os.path.join(CSV_OUT_DIR, f"{name}.csv")
        table_df.to_csv(csv_path, index=False, encoding="utf-8", lineterminator="\n")
        print(f"[LOAD-CSV] {name:25s}: {len(table_df):>6d} dòng -> {csv_path}")

    if os.path.exists(SQLITE_DB):
        os.remove(SQLITE_DB)

    conn = sqlite3.connect(SQLITE_DB)
    for name, table_df in tables.items():
        table_df.to_sql(name, conn, if_exists="replace", index=False)
    conn.close()
    print(f"[LOAD-DB]  Đã nạp toàn bộ 8 bảng Star Schema vào {SQLITE_DB}")


if __name__ == "__main__":
    run_etl()
