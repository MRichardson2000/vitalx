import os
import glob
import pandas as pd
from pathlib import Path
from src.vitalx.dbutils import get_engine
from src.vitalx.exceptions import CsvImportError
from src.vitalx.utils import EXPORTS_FOLDER
from vitalx.logger import get_logger


logger = get_logger(__name__)


TABLE_PREFIX_MAPPING = {
    "vitalx_walk": "vitalx_walk",
    "vitalx_sleep": "vitalx_sleep",
    "weather": "weather",
    "vitalx_streak": "vitalx_streak",
}


def check_exports_folder_exists(folder: Path = EXPORTS_FOLDER) -> bool:
    """
    Safety net ensuring the export folder exists
    """
    if not os.path.exists(folder):
        logger.warning("Exports folder not found at %s.", folder)
        return False
    logger.info("Exports folder found: %s", folder)
    return True


def find_files(prefix: str, folder: Path = EXPORTS_FOLDER) -> str:
    """
    Searches for the latest files for the ones in the prefix mapping and returns them
    """
    search_pattern = os.path.join(folder, f"{prefix}_*.csv")
    matching_files = glob.glob(search_pattern)
    if not matching_files:
        logger.error("No files found for prefix: %s in folder: %s", prefix, folder)
        raise FileNotFoundError(f"No files found for prefix: {prefix}")
    latest_file = max(matching_files, key=os.path.getmtime)
    logger.info("Found latest backup file for prefix: %s: %s", prefix, latest_file)
    return latest_file


def validate_df(df: pd.DataFrame, file_path: str | None = None) -> None:
    """
    Make sure the df's aren't empty
    """
    if df.empty:
        logger.error(
            "CSV file: %s is empty. Dataframe is empty. Failed to import", file_path
        )
        raise ValueError(
            f"the dataframe for {file_path} is empty, check the contents of the csv"
        )


def drop_id_column(df: pd.DataFrame) -> pd.DataFrame:
    """
    Drops the id column before inserting into the database
    The database handles the id column with a primary key
    """
    if "id" in df.columns:
        df = df.drop(columns=["id"])
    return df


def import_spreadsheets_to_database(folder: Path = EXPORTS_FOLDER) -> None:
    """
    if the exports folder exists
    checks for the latest file against the prefix mapping
    sets each file up as a df
    validates the df
    drops the id column
    imports the sheets into the database
    """
    if check_exports_folder_exists(folder) is True:
        engine = get_engine()
        try:
            for table_name, prefix in TABLE_PREFIX_MAPPING.items():
                latest_file = find_files(prefix, folder)
                df = pd.read_csv(latest_file)
                validate_df(df, latest_file)
                df = drop_id_column(df)
                with engine.begin() as conn:
                    df.to_sql(table_name, conn, if_exists="append", index=False)
                logger.info(
                    "successfully imported %s rows into table: %s", len(df), table_name
                )
        except Exception as e:
            logger.error(
                "Failed to import CSV backups into database: %s", e, exc_info=True
            )
            raise CsvImportError(f"Failed to import from CSV due to: {e}")


def main() -> None:
    import_spreadsheets_to_database()


if __name__ == "__main__":
    main()
