#!/bin/bash

set -e
set -u


echo "  Creating user and database '$DOCKERSQ_DBNAME'"
psql -v ON_ERROR_STOP=1 --username "$PGUSER" <<-EOSQL
	    SELECT 'CREATE DATABASE $DOCKERSQ_DBNAME'
	    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '$DOCKERSQ_DBNAME')\gexec
	    GRANT ALL PRIVILEGES ON DATABASE $DOCKERSQ_DBNAME TO $PGUSER;
EOSQL