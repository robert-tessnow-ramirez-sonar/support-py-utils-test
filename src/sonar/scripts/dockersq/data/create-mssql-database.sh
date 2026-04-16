#!/bin/bash

set -e
set -u

echo "  Creating database '$DOCKERSQ_DBNAME'"
/opt/mssql-tools18/bin/sqlcmd -S "$MSSQL_HOST,$MSSQL_PORT" -U "$MSSQL_USER" -P "$MSSQL_PASSWORD" -No -C -Q "
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = N'$DOCKERSQ_DBNAME')
BEGIN
    CREATE DATABASE [$DOCKERSQ_DBNAME] COLLATE Latin1_General_CS_AS;
    PRINT 'Database created.'
END
ELSE
    PRINT 'Database already exists.'
"
