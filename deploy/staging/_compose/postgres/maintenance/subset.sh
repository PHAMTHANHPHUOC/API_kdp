#!/bin/bash


### Create a database subset.
###
### Parameters:
###     <YYYY-MM-DD> date in the 'YYYY-MM-DD' format to subset.
###
### Usage:
###     $ docker compose -f <environment>.yml (exec |run --rm) postgres subset <YYYY-MM-DD>


set -o errexit
set -o pipefail
set -o nounset


working_dir="$(dirname "${0}")"
source "${working_dir}/_sourced/constants.sh"
source "${working_dir}/_sourced/messages.sh"

if [[ -z ${1+x} ]]; then
    message_error "Subset date is not specified yet it is a required parameter. Make sure you provide one following this format YYYY-MM-DD and try again."
    exit 1
fi

message_welcome "Subsetting the '${POSTGRES_DB}' database with records prior to ${1}..."

if [[ "${POSTGRES_USER}" == "postgres" ]]; then
    message_error "Subsetting as 'postgres' user is not supported. Assign 'POSTGRES_USER' env with another one and try again."
    exit 1
fi

export PGHOST="${POSTGRES_HOST}"
export PGPORT="${POSTGRES_PORT}"
export PGUSER="${POSTGRES_USER}"
export PGPASSWORD="${POSTGRES_PASSWORD}"
export PGDATABASE="${POSTGRES_DB}"

# If you want to alter the date for the subset condition
SUBSET_CONDITION="WHERE created_at < '${1} 00:00:00'"
files=()

# Select all tables in the database
TABLES=$(psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -t -c "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';")

for TABLE in $TABLES; do
  # Check if the 'created_at' column exists in the current table
  COLUMN_EXISTS=$(psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT COUNT(*) FROM information_schema.columns WHERE table_name = '${TABLE}' AND column_name = 'created_at';" | awk 'NR==3 {print $1}')
  
  # Determine the WHERE clause based on the existence of 'created_at' column
  if [ "${COLUMN_EXISTS}" -gt 0 ]; then
    WHERE_CLAUSE="${SUBSET_CONDITION}"
  else
    WHERE_CLAUSE=""
  fi

  # The reason I have to create a temp table from a select -> dump it -> destroy it 
  # is because pg_dump won't accept a select when dumping, while using COPY to dump a select,
  # COPY will ignore the database schema and foreign keys, it only cares about the extracted data

  # Create a temporary table based on the existence of 'created_at' column
  psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "CREATE TABLE temp_${TABLE} AS SELECT * FROM ${TABLE} ${WHERE_CLAUSE};"

  table_filename="${TABLE}_$(date +'%Y_%m_%dT%H_%M_%S').sql"
  files+=("${BACKUP_DIR_PATH}/${table_filename}")
  
  # Dump the data of the temporary table to a SQL file
  pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -t "temp_${TABLE}" -f "${BACKUP_DIR_PATH}/${table_filename}"

  # Drop the temporary table
  psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "DROP TABLE IF EXISTS temp_${TABLE};"
done

cd "${BACKUP_DIR_PATH}"

# Create a combined gzip file from all generated SQL files
subset_filename="subset_${1}_$(date +'%Y_%m_%dT%H_%M_%S').sql.gz"
gzip -c "${files[@]}" > "${subset_filename}"

# Clean up other files
rm *.sql

message_success "'${POSTGRES_DB}' database subset '${subset_filename}' has been created and placed in '${BACKUP_DIR_PATH}'."
