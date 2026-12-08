-- ============================================================================
-- NẠP DỮ LIỆU TỪ CÁC FILE CSV STAR SCHEMA VÀO SQL SERVER (DW_MarketingCampaign)
-- Chạy file này SAU KHI đã chạy:
--   1. 01_create_star_schema_sqlserver.sql
--   2. python data_warehouse\02_etl_pipeline.py
-- Lưu ý: Đảm bảo đường dẫn thư mục CSV khớp với máy của bạn.
-- ============================================================================

USE DW_MarketingCampaign;
GO

-- Xóa dữ liệu cũ nếu chạy lại (Fact trước -> Dimension sau)
DELETE FROM dbo.Fact_Campaign_Response;
DELETE FROM dbo.Fact_Channel_Activity;
DELETE FROM dbo.Fact_Customer_Spending;
DELETE FROM dbo.Dim_Campaign;
DELETE FROM dbo.Dim_Channel;
DELETE FROM dbo.Dim_Product_Category;
DELETE FROM dbo.Dim_Customer;
DELETE FROM dbo.Dim_Date;
GO

-- 1. Nạp bảng Dimension
BULK INSERT dbo.Dim_Date
FROM 'D:\BaoCaoCuoiMonKhaiPha\data_warehouse\star_schema_csv\Dim_Date.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001', TABLOCK);
GO

BULK INSERT dbo.Dim_Customer
FROM 'D:\BaoCaoCuoiMonKhaiPha\data_warehouse\star_schema_csv\Dim_Customer.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001', TABLOCK);
GO

BULK INSERT dbo.Dim_Product_Category
FROM 'D:\BaoCaoCuoiMonKhaiPha\data_warehouse\star_schema_csv\Dim_Product_Category.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001', TABLOCK);
GO

BULK INSERT dbo.Dim_Channel
FROM 'D:\BaoCaoCuoiMonKhaiPha\data_warehouse\star_schema_csv\Dim_Channel.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001', TABLOCK);
GO

BULK INSERT dbo.Dim_Campaign
FROM 'D:\BaoCaoCuoiMonKhaiPha\data_warehouse\star_schema_csv\Dim_Campaign.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001', TABLOCK);
GO

-- 2. Nạp bảng Fact (bật KEEPIDENTITY để giữ đúng khóa FactKey trong CSV)
BULK INSERT dbo.Fact_Customer_Spending
FROM 'D:\BaoCaoCuoiMonKhaiPha\data_warehouse\star_schema_csv\Fact_Customer_Spending.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001', KEEPIDENTITY, TABLOCK);
GO

BULK INSERT dbo.Fact_Channel_Activity
FROM 'D:\BaoCaoCuoiMonKhaiPha\data_warehouse\star_schema_csv\Fact_Channel_Activity.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001', KEEPIDENTITY, TABLOCK);
GO

BULK INSERT dbo.Fact_Campaign_Response
FROM 'D:\BaoCaoCuoiMonKhaiPha\data_warehouse\star_schema_csv\Fact_Campaign_Response.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', CODEPAGE = '65001', KEEPIDENTITY, TABLOCK);
GO

-- 3. Kiểm tra số lượng bản ghi sau khi nạp
SELECT 'Dim_Date'               AS TableName, COUNT(*) AS RowCount FROM dbo.Dim_Date
UNION ALL SELECT 'Dim_Customer',           COUNT(*) FROM dbo.Dim_Customer
UNION ALL SELECT 'Dim_Product_Category',   COUNT(*) FROM dbo.Dim_Product_Category
UNION ALL SELECT 'Dim_Channel',            COUNT(*) FROM dbo.Dim_Channel
UNION ALL SELECT 'Dim_Campaign',           COUNT(*) FROM dbo.Dim_Campaign
UNION ALL SELECT 'Fact_Customer_Spending', COUNT(*) FROM dbo.Fact_Customer_Spending
UNION ALL SELECT 'Fact_Channel_Activity',  COUNT(*) FROM dbo.Fact_Channel_Activity
UNION ALL SELECT 'Fact_Campaign_Response', COUNT(*) FROM dbo.Fact_Campaign_Response;
GO
