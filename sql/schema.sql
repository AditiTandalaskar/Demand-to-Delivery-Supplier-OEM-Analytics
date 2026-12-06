-- Step 3C: database tables (star schema)
-- Dimension tables describe things (months, OEMs); fact tables hold the numbers.
-- Run by src/load_mysql.py. Re-running it rebuilds the tables from the clean CSVs.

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
