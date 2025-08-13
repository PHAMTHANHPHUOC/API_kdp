#!/bin/bash


### Restore database from a subset.
###
### Parameters:
###     <1> filename of an existing subset.
###
### Usage:
###     $ docker compose -f <environment>.yml (exec |run --rm) postgres restore_subset <1>


set -o errexit
set -o pipefail
set -o nounset


working_dir="$(dirname "${0}")"
source "${working_dir}/_sourced/constants.sh"
source "${working_dir}/_sourced/messages.sh"

if [[ -z ${1+x} ]]; then
    message_error "Subset filename is not specified yet it is a required parameter. Make sure you provide one and try again."
    exit 1
fi
subset_filename="${BACKUP_DIR_PATH}/${1}"
if [[ ! -f "${subset_filename}" ]]; then
    message_error "No subset with the specified filename found. Check out the 'subset' maintenance script output to see if there is one and try again."
    exit 1
fi

message_welcome "Restoring the '${POSTGRES_DB}' database from the '${subset_filename}' subset..."

if [[ "${POSTGRES_USER}" == "postgres" ]]; then
    message_error "Subsetting as 'postgres' user is not supported. Assign 'POSTGRES_USER' env with another one and try again."
    exit 1
fi

export PGHOST="${POSTGRES_HOST}"
export PGPORT="${POSTGRES_PORT}"
export PGUSER="${POSTGRES_USER}"
export PGPASSWORD="${POSTGRES_PASSWORD}"
export PGDATABASE="${POSTGRES_DB}"

message_info "Dropping the database..."
dropdb "${PGDATABASE}"

message_info "Creating a new database..."
createdb --owner="${POSTGRES_USER}"

message_info "Applying the subset to the new database..."

gunzip -c "${subset_filename}" | psql "${POSTGRES_DB}"

# Select all tables in the database
TABLES=$(psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -t -c "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';")

# Remove the temp_ prefix for all tables back when subsetting
for TABLE in $TABLES; do
  if [[ $TABLE == temp_* ]]; then
    NEW_TABLE=$(echo $TABLE | sed 's/temp_//')
    psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "ALTER TABLE $TABLE RENAME TO $NEW_TABLE;"
    echo "Table $TABLE renamed to $NEW_TABLE"
  fi
done

message_success "The '${POSTGRES_DB}' database has been restored from the '${subset_filename}' subset."
