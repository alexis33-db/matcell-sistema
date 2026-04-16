from sqlalchemy import inspect, text

from app import db


def _column_exists(table_name: str, column_name: str) -> bool:
    inspector = inspect(db.engine)
    columns = [col["name"] for col in inspector.get_columns(table_name)]
    return column_name in columns


def _add_column_if_missing(table_name: str, column_name: str, sql_type: str) -> None:
    if _column_exists(table_name, column_name):
        return

    db.session.execute(
        text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {sql_type}")
    )
    db.session.commit()


def ensure_schema_updates() -> None:
    _add_column_if_missing("products", "part_code", "VARCHAR(50)")
    _add_column_if_missing("products", "storage_location", "VARCHAR(120)")

    _add_column_if_missing("service_orders", "imei", "VARCHAR(30)")
    _add_column_if_missing("service_orders", "device_code", "VARCHAR(40)")
    _add_column_if_missing("service_orders", "intake_location", "VARCHAR(120)")
    _add_column_if_missing("service_orders", "current_location", "VARCHAR(120)")
    _add_column_if_missing("service_orders", "accessory_notes", "VARCHAR(255)")
    _add_column_if_missing("service_orders", "estimated_delivery", "TIMESTAMP")
    _add_column_if_missing("service_orders", "tracking_code", "VARCHAR(30)")
    _add_column_if_missing("payments", "cash_session_id", "INTEGER")

    db.session.commit()
