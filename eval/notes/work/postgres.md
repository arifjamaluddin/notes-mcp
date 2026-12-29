# Postgres

## Slow queries
Put `EXPLAIN ANALYZE` in front. Look for a sequential scan on a big table, then add an index.

## Backup
`pg_dump -Fc mydb > mydb.dump`, and bring it back with `pg_restore -d mydb mydb.dump`.
