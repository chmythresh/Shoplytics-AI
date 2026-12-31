
import csv
import os
import getpass
from decimal import Decimal
from datetime import datetime, timezone

import mysql.connector


# --------------------------------------------------
# PROJECT SETTINGS
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data", "raw")

BATCH_SIZE = 2000

# Each entry maps:
# (SQL column name, CSV column name, data type)

TABLES = [
    {
        "table": "customers",
        "file": "olist_customers_dataset.csv",
        "expected": 99441,
        "columns": [
            ("customer_id", "customer_id", "text"),
            ("customer_unique_id", "customer_unique_id", "text"),
            ("customer_zip_code_prefix", "customer_zip_code_prefix", "text"),
            ("customer_city", "customer_city", "text"),
            ("customer_state", "customer_state", "text"),
        ],
    },
    {
        "table": "products",
        "file": "olist_products_dataset.csv",
        "expected": 32951,
        "columns": [
            ("product_id", "product_id", "text"),
            ("product_category_name", "product_category_name", "text"),
            ("product_name_length", "product_name_lenght", "int"),
            ("product_description_length", "product_description_lenght", "int"),
            ("product_photos_qty", "product_photos_qty", "int"),
            ("product_weight_g", "product_weight_g", "int"),
            ("product_length_cm", "product_length_cm", "int"),
            ("product_height_cm", "product_height_cm", "int"),
            ("product_width_cm", "product_width_cm", "int"),
        ],
    },
    {
        "table": "sellers",
        "file": "olist_sellers_dataset.csv",
        "expected": 3095,
        "columns": [
            ("seller_id", "seller_id", "text"),
            ("seller_zip_code_prefix", "seller_zip_code_prefix", "text"),
            ("seller_city", "seller_city", "text"),
            ("seller_state", "seller_state", "text"),
        ],
    },
    {
        "table": "category_translation",
        "file": "product_category_name_translation.csv",
        "expected": 71,
        "columns": [
            ("product_category_name", "product_category_name", "text"),
            ("product_category_name_english",
             "product_category_name_english", "text"),
        ],
    },
    {
        "table": "orders",
        "file": "olist_orders_dataset.csv",
        "expected": 99441,
        "columns": [
            ("order_id", "order_id", "text"),
            ("customer_id", "customer_id", "text"),
            ("order_status", "order_status", "text"),
            ("order_purchase_timestamp", "order_purchase_timestamp", "datetime"),
            ("order_approved_at", "order_approved_at", "datetime"),
            ("order_delivered_carrier_date",
             "order_delivered_carrier_date", "datetime"),
            ("order_delivered_customer_date",
             "order_delivered_customer_date", "datetime"),
            ("order_estimated_delivery_date",
             "order_estimated_delivery_date", "datetime"),
        ],
    },
    {
        "table": "order_items",
        "file": "olist_order_items_dataset.csv",
        "expected": 112650,
        "columns": [
            ("order_id", "order_id", "text"),
            ("order_item_id", "order_item_id", "int"),
            ("product_id", "product_id", "text"),
            ("seller_id", "seller_id", "text"),
            ("shipping_limit_date", "shipping_limit_date", "datetime"),
            ("price", "price", "decimal"),
            ("freight_value", "freight_value", "decimal"),
        ],
    },
    {
        "table": "payments",
        "file": "olist_order_payments_dataset.csv",
        "expected": 103886,
        "columns": [
            ("order_id", "order_id", "text"),
            ("payment_sequential", "payment_sequential", "int"),
            ("payment_type", "payment_type", "text"),
            ("payment_installments", "payment_installments", "int"),
            ("payment_value", "payment_value", "decimal"),
        ],
    },
    {
        "table": "reviews",
        "file": "olist_order_reviews_dataset.csv",
        "expected": 99224,
        "columns": [
            ("review_id", "review_id", "text"),
            ("order_id", "order_id", "text"),
            ("review_score", "review_score", "int"),
            ("review_comment_title", "review_comment_title", "text"),
            ("review_comment_message", "review_comment_message", "text"),
            ("review_creation_date", "review_creation_date", "datetime"),
            ("review_answer_timestamp", "review_answer_timestamp", "datetime"),
        ],
    },
    {
        "table": "geolocation",
        "file": "olist_geolocation_dataset.csv",
        "expected": 1000163,
        "columns": [
            ("geolocation_zip_code_prefix", "geolocation_zip_code_prefix", "text"),
            ("geolocation_lat", "geolocation_lat", "decimal"),
            ("geolocation_lng", "geolocation_lng", "decimal"),
            ("geolocation_city", "geolocation_city", "text"),
            ("geolocation_state", "geolocation_state", "text"),
        ],
    },
]


# --------------------------------------------------
# DATA CONVERSION
# --------------------------------------------------

def convert_value(value, data_type):

    # Empty CSV values become SQL NULL
    if value is None or value.strip() == "":
        return None

    if data_type == "int":
        return int(value.strip())

    if data_type == "decimal":
        return Decimal(value.strip())

    if data_type == "datetime":
        parsed = datetime.fromisoformat(
            value.strip().replace("Z", "+00:00")
        )

        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)

        return parsed

    return value


# --------------------------------------------------
# CHECK FILES AND DATABASE TABLES
# --------------------------------------------------

def check_files():

    for spec in TABLES:
        path = os.path.join(DATA_DIR, spec["file"])

        if not os.path.isfile(path):
            raise FileNotFoundError(
                f"CSV file not found: {path}"
            )


def check_existing_data(connection):

    cursor = connection.cursor()

    try:
        for spec in TABLES:

            table = spec["table"]

            cursor.execute(
                f"SELECT COUNT(*) FROM `{table}`"
            )

            existing_rows = cursor.fetchone()[0]
            expected_rows = spec["expected"]

            if existing_rows not in (0, expected_rows):
                raise RuntimeError(
                    f"Table '{table}' contains {existing_rows} rows. "
                    f"Expected either 0 or {expected_rows}. "
                    "Stopping to prevent duplicate or incomplete imports."
                )

    finally:
        cursor.close()


# --------------------------------------------------
# IMPORT ONE TABLE
# --------------------------------------------------

def import_table(connection, spec):

    table = spec["table"]
    file_path = os.path.join(DATA_DIR, spec["file"])
    columns = spec["columns"]
    expected_rows = spec["expected"]

    cursor = connection.cursor()

    sql_columns = ", ".join(
        f"`{column[0]}`" for column in columns
    )

    placeholders = ", ".join(
        ["%s"] * len(columns)
    )

    insert_sql = (
        f"INSERT INTO `{table}` ({sql_columns}) "
        f"VALUES ({placeholders})"
    )

    # Check whether this table was already imported
    cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
    existing_rows = cursor.fetchone()[0]

    if existing_rows == expected_rows:
        print(f"[SKIPPED] {table}: already imported ({existing_rows} rows)")
        cursor.close()
        return

    inserted_rows = 0
    batch = []

    print(f"\nImporting {table}...")

    try:

        with open(
            file_path,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as csv_file:

            reader = csv.DictReader(csv_file)

            required_headers = {
                source_column for _, source_column, _ in columns
            }

            actual_headers = set(reader.fieldnames or [])

            missing_headers = required_headers - actual_headers

            if missing_headers:
                raise ValueError(
                    f"Missing CSV columns: {sorted(missing_headers)}"
                )

            for row_number, row in enumerate(reader, start=2):

                try:
                    values = tuple(
                        convert_value(row.get(source_column), data_type)
                        for _, source_column, data_type in columns
                    )

                except Exception as error:
                    raise ValueError(
                        f"Invalid value at CSV row {row_number}: {error}"
                    ) from error

                batch.append(values)

                if len(batch) >= BATCH_SIZE:

                    cursor.executemany(insert_sql, batch)
                    connection.commit()

                    inserted_rows += len(batch)
                    batch.clear()

                    if inserted_rows % 100000 < BATCH_SIZE:
                        print(
                            f"  Loaded {inserted_rows:,} rows..."
                        )

            # Insert remaining rows
            if batch:
                cursor.executemany(insert_sql, batch)
                connection.commit()

                inserted_rows += len(batch)
                batch.clear()

        # Verify imported row count
        cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
        actual_rows = cursor.fetchone()[0]

        if actual_rows != expected_rows:
            raise RuntimeError(
                f"Row count mismatch in {table}: "
                f"expected {expected_rows}, got {actual_rows}"
            )

        print(
            f"[SUCCESS] {table}: {actual_rows:,} rows imported"
        )

    except Exception as error:

        # Remove partial imports from the current table.
        # Earlier completed tables are left untouched.
        connection.rollback()

        try:
            cursor.execute(f"DELETE FROM `{table}`")
            connection.commit()
        except Exception:
            connection.rollback()

        raise RuntimeError(
            f"Import failed for '{table}'. Details: {error}"
        ) from error

    finally:
        cursor.close()


# --------------------------------------------------
# MAIN PROGRAM
# --------------------------------------------------

def main():

    connection = None

    try:

        print("SHOPLYTICS-AI CSV IMPORTER")
        print("-------------------------")

        check_files()
        print("All 9 CSV files found.")

        password = getpass.getpass(
            "Enter your MySQL root password: "
        )

        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password=password,
            database="shoplytics_ai",
            autocommit=False
        )

        print("Connected to shoplytics_ai successfully.")

        check_existing_data(connection)
        print("Database pre-check passed.")

        for spec in TABLES:
            import_table(connection, spec)

        print("\n" + "=" * 45)
        print("ALL 9 CSV FILES IMPORTED SUCCESSFULLY!")
        print("=" * 45)

    except Exception as error:

        print("\nIMPORT STOPPED:")
        print(error)
        print(
            "\nPlease share this error before trying to run "
            "the importer again."
        )

    finally:

        if connection is not None and connection.is_connected():
            connection.close()
            print("\nMySQL connection closed.")


if __name__ == "__main__":
    main()
