# LoreLab database (tier 3): PostgreSQL 16 with the LoreLab tables and one example world built in
FROM postgres:16-alpine

ENV POSTGRES_DB=lorelab \
    POSTGRES_USER=lorelab
# POSTGRES_PASSWORD is NOT baked into the image: it comes from docker-compose (.env) or a Kubernetes Secret.

# every *.sql file in this folder runs once, the first time the data folder is empty
COPY init.sql /docker-entrypoint-initdb.d/01-init.sql

EXPOSE 5432
HEALTHCHECK --interval=5s --timeout=3s --retries=10 CMD pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"
