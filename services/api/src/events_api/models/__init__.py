from events_api.db.session import Base  # noqa: F401

# M1 models are added in the next implementation slice; Base is exported here so
# Alembic and the API share one declarative registry.
