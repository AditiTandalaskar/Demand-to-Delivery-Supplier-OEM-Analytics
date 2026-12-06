-- Step 3C: database tables (star schema)
-- Dimension tables describe things (months, OEMs); fact tables hold the numbers.
-- Run by src/load_mysql.py. Re-running it rebuilds the tables from the clean CSVs.

DROP TABLE IF EXISTS fact_forecast;
DROP TABLE IF EXISTS fact_supply_oem;
DROP TABLE IF EXISTS fact_supplier;
DROP TABLE IF EXISTS fact_oem_registrations;
DROP TABLE IF EXISTS fact_maker_registrations;
DROP TABLE IF EXISTS dim_oem;
DROP TABLE IF EXISTS dim_month;

-- One row per month
CREATE TABLE dim_month (
    month_id      INT          PRIMARY KEY,      -- e.g. 202601 for January 2026
    month_date    DATE         NOT NULL UNIQUE,  -- first day of the month
    year          SMALLINT     NOT NULL,
    month_num     TINYINT      NOT NULL,
    month_name    CHAR(3)      NOT NULL,         -- JAN, FEB, ...
    quarter       CHAR(2)      NOT NULL,         -- Q1..Q4 (calendar)
    fiscal_year   CHAR(6)      NOT NULL          -- Indian FY, April-March, e.g. FY2026
);

-- One row per OEM series (Tata Motors, Mahindra, Industry total)
CREATE TABLE dim_oem (
    oem_id        INT          PRIMARY KEY,
    oem_name      VARCHAR(50)  NOT NULL UNIQUE
);

-- Monthly registrations per OEM
CREATE TABLE fact_oem_registrations (
    month_id               INT           NOT NULL,
    oem_id                 INT           NOT NULL,
    registrations          INT           NOT NULL,
    share_of_industry_pct  DECIMAL(5,2)  NOT NULL,
    data_label             VARCHAR(10)   NOT NULL,   -- public / derived / scenario
    PRIMARY KEY (month_id, oem_id),
    FOREIGN KEY (month_id) REFERENCES dim_month (month_id),
    FOREIGN KEY (oem_id)   REFERENCES dim_oem (oem_id)
);

-- Monthly registrations per VAHAN maker name (all car makers)
CREATE TABLE fact_maker_registrations (
    month_id       INT           NOT NULL,
    maker          VARCHAR(150)  NOT NULL,
    registrations  INT           NOT NULL,
    data_label     VARCHAR(10)   NOT NULL,
    PRIMARY KEY (month_id, maker),
    FOREIGN KEY (month_id) REFERENCES dim_month (month_id)
);

-- ===== Added in Step 5-6: forecast (derived) and supply scenario (scenario) =====

DROP TABLE IF EXISTS fact_forecast;
DROP TABLE IF EXISTS fact_supply_oem;
DROP TABLE IF EXISTS fact_supplier;

-- Backtest and 6-month forecast per OEM
CREATE TABLE fact_forecast (
    month_id      INT          NOT NULL,
    oem_id        INT          NOT NULL,
    kind          VARCHAR(10)  NOT NULL,     -- backtest / forecast
    actual        INT          NULL,
    baseline      INT          NULL,
    holt_winters  INT          NULL,
    forecast      INT          NULL,
    low           INT          NULL,
    high          INT          NULL,
    data_label    VARCHAR(10)  NOT NULL,
    PRIMARY KEY (month_id, oem_id, kind),
    FOREIGN KEY (month_id) REFERENCES dim_month (month_id),
    FOREIGN KEY (oem_id)   REFERENCES dim_oem (oem_id)
);

-- Supplier -> OEM deliveries and OEM stock, per OEM per month
CREATE TABLE fact_supply_oem (
    month_id            INT           NOT NULL,
    oem_id              INT           NOT NULL,
    demand_source       VARCHAR(10)   NOT NULL,   -- actual / forecast
    discs_needed        INT           NOT NULL,
    discs_ordered       INT           NOT NULL,
    discs_received      INT           NOT NULL,
    fill_rate_pct       DECIMAL(5,1)  NOT NULL,
    in_full             BOOLEAN       NOT NULL,
    on_time             BOOLEAN       NOT NULL,
    otif                BOOLEAN       NOT NULL,
    opening_stock       INT           NOT NULL,
    closing_stock       INT           NOT NULL,
    safety_stock        INT           NOT NULL,
    stock_cover_days    DECIMAL(6,1)  NOT NULL,
    below_safety_stock  BOOLEAN       NOT NULL,
    stockout_units      INT           NOT NULL,
    gap_cause           VARCHAR(60)   NOT NULL,
    data_label          VARCHAR(10)   NOT NULL,
    PRIMARY KEY (month_id, oem_id),
    FOREIGN KEY (month_id) REFERENCES dim_month (month_id),
    FOREIGN KEY (oem_id)   REFERENCES dim_oem (oem_id)
);

-- The supplier's line, per month
CREATE TABLE fact_supplier (
    month_id                INT           PRIMARY KEY,
    capacity_nominal        INT           NOT NULL,
    downtime_pct            DECIMAL(5,3)  NOT NULL,
    capacity_available      INT           NOT NULL,
    orders_total            INT           NOT NULL,
    produced                INT           NOT NULL,
    reject_rate             DECIMAL(6,4)  NOT NULL,
    rejected                INT           NOT NULL,
    good                    INT           NOT NULL,
    shipped                 INT           NOT NULL,
    supplier_fg_stock       INT           NOT NULL,
    utilisation_pct         DECIMAL(5,1)  NOT NULL,
    demand_vs_capacity_pct  DECIMAL(5,1)  NOT NULL,
    on_time                 BOOLEAN       NOT NULL,
    short_discs             INT           NOT NULL,
    gap_cause               VARCHAR(60)   NOT NULL,
    data_label              VARCHAR(10)   NOT NULL,
    FOREIGN KEY (month_id) REFERENCES dim_month (month_id)
);
