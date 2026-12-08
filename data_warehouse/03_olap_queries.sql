-- ============================================================================
-- CÁC TRUY VẤN PHÂN TÍCH OLAP TRÊN KHO DỮ LIỆU DW_MarketingCampaign
-- Minh họa đầy đủ các phép toán OLAP: ROLL-UP, DRILL-DOWN, SLICE, DICE, PIVOT
-- Hệ quản trị: Microsoft SQL Server (T-SQL)
-- ============================================================================

USE DW_MarketingCampaign;
GO

-- 1. ROLL-UP: Tổng chi tiêu theo phân cấp Thời gian (Year -> Quarter) và Nhóm sản phẩm
SELECT
    d.YearNumber,
    d.QuarterName,
    p.ProductGroup,
    SUM(f.AmountSpent) AS TotalSpending,
    AVG(f.AmountSpent) AS AvgSpending
FROM dbo.Fact_Customer_Spending f
JOIN dbo.Dim_Date d             ON f.EnrollDateKey = d.DateKey
JOIN dbo.Dim_Product_Category p ON f.ProductKey    = p.ProductKey
GROUP BY ROLLUP (d.YearNumber, d.QuarterName, p.ProductGroup)
ORDER BY d.YearNumber, d.QuarterName, p.ProductGroup;
GO

-- 2. CUBE (Đa chiều): Chi tiêu theo Nhóm thu nhập x Tình trạng con cái x Học vấn
SELECT
    c.IncomeGroup,
    c.HasChildren,
    c.EducationGroup,
    COUNT(DISTINCT f.CustomerKey) AS CustomerCount,
    SUM(f.AmountSpent)            AS TotalSpending
FROM dbo.Fact_Customer_Spending f
JOIN dbo.Dim_Customer c ON f.CustomerKey = c.CustomerKey
GROUP BY CUBE (c.IncomeGroup, c.HasChildren, c.EducationGroup);
GO

-- 3. SLICE (Cắt lát): Phân tích riêng danh mục Rượu vang (MntWines) theo Nhóm tuổi & Học vấn
SELECT
    c.AgeGroup,
    c.Education,
    COUNT(DISTINCT f.CustomerKey) AS Customers,
    SUM(f.AmountSpent)            AS WineSpending,
    AVG(f.AmountSpent)            AS AvgWinePerCustomer
FROM dbo.Fact_Customer_Spending f
JOIN dbo.Dim_Customer c         ON f.CustomerKey = c.CustomerKey
JOIN dbo.Dim_Product_Category p ON f.ProductKey  = p.ProductKey
WHERE p.CategoryCode = 'MntWines'
GROUP BY c.AgeGroup, c.Education
ORDER BY WineSpending DESC;
GO

-- 4. DICE (Cắt khối): Hiệu quả chiến dịch cho nhóm khách hàng Thu nhập cao & Không có con nhỏ
SELECT
    cmp.CampaignName,
    c.MaritalGroup,
    COUNT(*)                              AS TotalContacted,
    SUM(CAST(f.AcceptedFlag AS INT))      AS TotalAccepted,
    CAST(AVG(CAST(f.AcceptedFlag AS FLOAT)) * 100 AS DECIMAL(5,2)) AS AcceptanceRatePct,
    SUM(f.ExpectedRevenue)                AS TotalRevenue,
    SUM(f.ContactCost)                    AS TotalCost,
    SUM(f.NetProfit)                      AS NetProfit
FROM dbo.Fact_Campaign_Response f
JOIN dbo.Dim_Customer c   ON f.CustomerKey = c.CustomerKey
JOIN dbo.Dim_Campaign cmp ON f.CampaignKey = cmp.CampaignKey
WHERE c.IncomeGroup IN ('High (55k-80k)', 'Very High (>80k)')
  AND c.HasChildren = 0
GROUP BY cmp.CampaignName, cmp.CampaignOrder, c.MaritalGroup
ORDER BY cmp.CampaignOrder, c.MaritalGroup;
GO

-- 5. PIVOT: Số lượt mua theo Kênh bán hàng (Web, Catalog, Store, Deals) phân theo Nhóm thu nhập
SELECT
    IncomeGroup,
    ISNULL([Website], 0)    AS WebPurchases,
    ISNULL([Catalog], 0)    AS CatalogPurchases,
    ISNULL([Cửa hàng], 0)   AS StorePurchases,
    ISNULL([Khuyến mãi], 0) AS DealsPurchases
FROM (
    SELECT c.IncomeGroup, ch.ChannelName, f.PurchaseCount
    FROM dbo.Fact_Channel_Activity f
    JOIN dbo.Dim_Customer c ON f.CustomerKey = c.CustomerKey
    JOIN dbo.Dim_Channel ch ON f.ChannelKey  = ch.ChannelKey
) AS Src
PIVOT (
    SUM(PurchaseCount)
    FOR ChannelName IN ([Website], [Catalog], [Cửa hàng], [Khuyến mãi])
) AS Pvt
ORDER BY IncomeGroup;
GO
