-- ============================================================================
-- DATA WAREHOUSE: MARKETING CAMPAIGN & CUSTOMER PERSONALITY ANALYSIS
-- Kiến trúc: Star Schema / Fact Constellation (Kimball) phục vụ OLAP (SSAS / Power BI)
-- Hệ quản trị: Microsoft SQL Server (T-SQL)
-- ============================================================================

IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = N'DW_MarketingCampaign')
BEGIN
    CREATE DATABASE DW_MarketingCampaign;
END
GO

USE DW_MarketingCampaign;
GO

-- ============================================================================
-- 1. XÓA BẢNG CŨ NẾU TỒN TẠI (Theo thứ tự Fact -> Dimension)
-- ============================================================================
IF OBJECT_ID('dbo.Fact_Campaign_Response', 'U') IS NOT NULL DROP TABLE dbo.Fact_Campaign_Response;
IF OBJECT_ID('dbo.Fact_Channel_Activity', 'U')  IS NOT NULL DROP TABLE dbo.Fact_Channel_Activity;
IF OBJECT_ID('dbo.Fact_Customer_Spending', 'U') IS NOT NULL DROP TABLE dbo.Fact_Customer_Spending;

IF OBJECT_ID('dbo.Dim_Campaign', 'U')         IS NOT NULL DROP TABLE dbo.Dim_Campaign;
IF OBJECT_ID('dbo.Dim_Channel', 'U')          IS NOT NULL DROP TABLE dbo.Dim_Channel;
IF OBJECT_ID('dbo.Dim_Product_Category', 'U') IS NOT NULL DROP TABLE dbo.Dim_Product_Category;
IF OBJECT_ID('dbo.Dim_Customer', 'U')         IS NOT NULL DROP TABLE dbo.Dim_Customer;
IF OBJECT_ID('dbo.Dim_Date', 'U')             IS NOT NULL DROP TABLE dbo.Dim_Date;
GO

-- ============================================================================
-- 2. TẠO CÁC BẢNG CHIỀU (DIMENSION TABLES)
-- ============================================================================

-- 2.1. Dim_Date: Chiều thời gian (phân cấp Year -> Quarter -> Month -> Day)
CREATE TABLE dbo.Dim_Date (
    DateKey         INT          NOT NULL PRIMARY KEY, -- Định dạng YYYYMMDD
    FullDate        DATE         NOT NULL UNIQUE,
    DayOfMonth      TINYINT      NOT NULL,
    MonthNumber     TINYINT      NOT NULL,
    MonthName       NVARCHAR(20) NOT NULL,
    QuarterNumber   TINYINT      NOT NULL,
    QuarterName     VARCHAR(10)  NOT NULL,             -- Q1, Q2, Q3, Q4
    YearNumber      SMALLINT     NOT NULL,
    DayOfWeekName   NVARCHAR(20) NOT NULL,
    IsWeekend       BIT          NOT NULL
);
GO

-- 2.2. Dim_Customer: Chiều khách hàng (Nhân khẩu học & phân nhóm phân tích)
CREATE TABLE dbo.Dim_Customer (
    CustomerKey        INT           NOT NULL PRIMARY KEY,
    CustomerID         INT           NOT NULL UNIQUE,      -- Business Key từ file gốc
    YearBirth          SMALLINT      NOT NULL,
    Age                SMALLINT      NOT NULL,             -- Tính tại mốc 2014
    AgeGroup           VARCHAR(20)   NOT NULL,             -- <30, 30-44, 45-59, 60+
    Education          VARCHAR(30)   NOT NULL,             -- Basic, Graduation, Master, PhD, 2n Cycle
    EducationGroup     VARCHAR(30)   NOT NULL,             -- Undergraduate, Postgraduate
    MaritalStatusRaw   VARCHAR(30)   NOT NULL,
    MaritalGroup       VARCHAR(20)   NOT NULL,             -- Partner, Single
    Income             DECIMAL(12,2) NOT NULL,
    IncomeGroup        VARCHAR(20)   NOT NULL,             -- Low, Medium, High, Very High
    Kidhome            TINYINT       NOT NULL,
    Teenhome           TINYINT       NOT NULL,
    TotalChildren      TINYINT       NOT NULL,
    HasChildren        BIT           NOT NULL,
    CustomerTenureDays INT           NOT NULL,             -- Số ngày gắn bó tính đến 01/07/2014
    Recency            SMALLINT      NOT NULL,             -- Số ngày từ lần mua gần nhất
    RecencyGroup       VARCHAR(20)   NOT NULL,             -- Active (0-30), Warm (31-60), Cold (61-99)
    NumWebVisitsMonth  TINYINT       NOT NULL,
    Complain           BIT           NOT NULL
);
GO

-- 2.3. Dim_Product_Category: Chiều danh mục sản phẩm (Unpivot từ 6 cột Mnt*)
CREATE TABLE dbo.Dim_Product_Category (
    ProductKey      INT          NOT NULL PRIMARY KEY,
    CategoryCode    VARCHAR(30)  NOT NULL UNIQUE,
    CategoryName    NVARCHAR(50) NOT NULL,
    ProductGroup    NVARCHAR(50) NOT NULL                  -- Phân cấp cha cho Roll-up OLAP
);
GO

-- 2.4. Dim_Channel: Chiều kênh mua sắm (Unpivot từ 4 cột Num*Purchases)
CREATE TABLE dbo.Dim_Channel (
    ChannelKey      INT          NOT NULL PRIMARY KEY,
    ChannelCode     VARCHAR(30)  NOT NULL UNIQUE,
    ChannelName     NVARCHAR(50) NOT NULL,
    ChannelType     NVARCHAR(30) NOT NULL                  -- Online, Offline, Direct/Promo
);
GO

-- 2.5. Dim_Campaign: Chiều chiến dịch Marketing (Unpivot từ AcceptedCmp1..5 & Response)
CREATE TABLE dbo.Dim_Campaign (
    CampaignKey      INT           NOT NULL PRIMARY KEY,
    CampaignCode     VARCHAR(30)   NOT NULL UNIQUE,
    CampaignName     NVARCHAR(60)  NOT NULL,
    CampaignOrder    TINYINT       NOT NULL,
    CostPerContact   DECIMAL(10,2) NOT NULL,               -- Z_CostContact = 3
    RevenuePerAccept DECIMAL(10,2) NOT NULL                -- Z_Revenue = 11
);
GO

-- ============================================================================
-- 3. TẠO CÁC BẢNG SỰ KIỆN (FACT TABLES)
-- ============================================================================

-- 3.1. Fact_Customer_Spending: Chi tiêu của khách hàng theo danh mục sản phẩm
-- Grain: 1 khách hàng x 1 danh mục sản phẩm
CREATE TABLE dbo.Fact_Customer_Spending (
    SpendingFactKey INT           IDENTITY(1,1) NOT NULL PRIMARY KEY,
    CustomerKey     INT           NOT NULL,
    EnrollDateKey   INT           NOT NULL,
    ProductKey      INT           NOT NULL,
    AmountSpent     DECIMAL(12,2) NOT NULL,
    CONSTRAINT FK_FactSpending_Customer FOREIGN KEY (CustomerKey)   REFERENCES dbo.Dim_Customer(CustomerKey),
    CONSTRAINT FK_FactSpending_Date     FOREIGN KEY (EnrollDateKey) REFERENCES dbo.Dim_Date(DateKey),
    CONSTRAINT FK_FactSpending_Product  FOREIGN KEY (ProductKey)    REFERENCES dbo.Dim_Product_Category(ProductKey)
);
GO

-- 3.2. Fact_Channel_Activity: Số lượt mua sắm theo kênh bán hàng
-- Grain: 1 khách hàng x 1 kênh bán hàng
CREATE TABLE dbo.Fact_Channel_Activity (
    ChannelFactKey  INT     IDENTITY(1,1) NOT NULL PRIMARY KEY,
    CustomerKey     INT     NOT NULL,
    EnrollDateKey   INT     NOT NULL,
    ChannelKey      INT     NOT NULL,
    PurchaseCount   INT     NOT NULL,
    CONSTRAINT FK_FactChannel_Customer FOREIGN KEY (CustomerKey)   REFERENCES dbo.Dim_Customer(CustomerKey),
    CONSTRAINT FK_FactChannel_Date     FOREIGN KEY (EnrollDateKey) REFERENCES dbo.Dim_Date(DateKey),
    CONSTRAINT FK_FactChannel_Channel  FOREIGN KEY (ChannelKey)    REFERENCES dbo.Dim_Channel(ChannelKey)
);
GO

-- 3.3. Fact_Campaign_Response: Kết quả phản hồi & hiệu quả tài chính chiến dịch
-- Grain: 1 khách hàng x 1 chiến dịch Marketing
CREATE TABLE dbo.Fact_Campaign_Response (
    CampaignFactKey INT           IDENTITY(1,1) NOT NULL PRIMARY KEY,
    CustomerKey     INT           NOT NULL,
    EnrollDateKey   INT           NOT NULL,
    CampaignKey     INT           NOT NULL,
    AcceptedFlag    TINYINT       NOT NULL,                -- 0 hoặc 1
    ContactCost     DECIMAL(10,2) NOT NULL,                -- 3
    ExpectedRevenue DECIMAL(10,2) NOT NULL,                -- 11 nếu AcceptedFlag=1, ngược lại 0
    NetProfit       DECIMAL(10,2) NOT NULL,                -- ExpectedRevenue - ContactCost
    CONSTRAINT FK_FactCampaign_Customer FOREIGN KEY (CustomerKey)   REFERENCES dbo.Dim_Customer(CustomerKey),
    CONSTRAINT FK_FactCampaign_Date     FOREIGN KEY (EnrollDateKey) REFERENCES dbo.Dim_Date(DateKey),
    CONSTRAINT FK_FactCampaign_Campaign FOREIGN KEY (CampaignKey)   REFERENCES dbo.Dim_Campaign(CampaignKey)
);
GO

-- ============================================================================
-- 4. TẠO INDEX TỐI ƯU TRUY VẤN OLAP
-- ============================================================================
CREATE INDEX IX_FactSpending_Keys ON dbo.Fact_Customer_Spending (CustomerKey, EnrollDateKey, ProductKey);
CREATE INDEX IX_FactChannel_Keys  ON dbo.Fact_Channel_Activity  (CustomerKey, EnrollDateKey, ChannelKey);
CREATE INDEX IX_FactCampaign_Keys ON dbo.Fact_Campaign_Response (CustomerKey, EnrollDateKey, CampaignKey);
GO
