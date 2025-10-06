-- Snowflake Setup: Warehouse, File Format, Storage Integration, Stages
-- Fill placeholders (<...>) or use env variables when executing via client

-- 1) Warehouse (SMALL)
CREATE WAREHOUSE IF NOT EXISTS MIG_BULK_WH
  WAREHOUSE_SIZE = SMALL
  AUTO_SUSPEND = 60
  AUTO_RESUME = TRUE
  INITIALLY_SUSPENDED = TRUE;

-- 2) File format for Parquet + Snappy
CREATE OR REPLACE FILE FORMAT PARQUET_SNAPPY
  TYPE = PARQUET
  COMPRESSION = SNAPPY;

-- 3) Storage Integration (requires admin setup of external ID / role)
-- Replace with your AWS role ARN and allowed locations
CREATE OR REPLACE STORAGE INTEGRATION S3_MIGRATION_INT
  TYPE = EXTERNAL_STAGE
  STORAGE_PROVIDER = S3
  ENABLED = TRUE
  STORAGE_AWS_ROLE_ARN = '<arn:aws:iam::<account-id>:role/<snowflake-access-role>>'
  STORAGE_ALLOWED_LOCATIONS = ('s3://<bucket-name>/bulk-load/', 's3://<bucket-name>/cdc-delta/');

-- Verify integration (to be run after creation):
-- DESC INTEGRATION S3_MIGRATION_INT;

-- 4) Stages
CREATE STAGE IF NOT EXISTS IDENTIFIER($SNOWFLAKE_BULK_STAGE)
  URL = 's3://<bucket-name>/bulk-load/'
  STORAGE_INTEGRATION = S3_MIGRATION_INT
  FILE_FORMAT = PARQUET_SNAPPY;

CREATE STAGE IF NOT EXISTS IDENTIFIER($SNOWFLAKE_CDC_STAGE)
  URL = 's3://<bucket-name>/cdc-delta/'
  STORAGE_INTEGRATION = S3_MIGRATION_INT
  FILE_FORMAT = PARQUET_SNAPPY;

-- 5) Optional: sample COPY template
-- COPY INTO <db>.<schema>.<table>
-- FROM @IDENTIFIER($SNOWFLAKE_BULK_STAGE)/<schema>/<table>/
-- PATTERN='.*\\.parquet'
-- ON_ERROR=ABORT_STATEMENT;
