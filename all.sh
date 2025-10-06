#!/bin/bash

echo "Tables_Creation_Snowflake.py is running"

python3 Tables_Creation_Snowflake.py


echo "Teradata_to_S3_Extract.py is running"

python3 Teradata_to_S3_Extract.py

echo "Load_S3_Snowflake.py"

python3 Load_S3_Snowflake.py
