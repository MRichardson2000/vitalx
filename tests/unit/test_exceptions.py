from vitalx.exceptions import (
    DatabaseError,
    CsvExportError,
    DupeEntryPreventionError,
    CsvImportError,
    ValidationError,
    ReadSqlAsTextError,
    VitalXError,
)
import pytest

"""
There is a lot of repetition going on below and I was unsure about if this was even necessary but after some research I have identified that this actually
is useful for me because if I add more exceptions later and forget to inherit from VitalXError then my code will crash with an unhandles exception instead
of logging a clean failure. It also makes sure that exceptions aren't forgotten about during a refactor. 
"""


def test_vitalx_error_base_can_be_raised_and_caught():
    err = "Base Exception for all VitalX errors"
    with pytest.raises(VitalXError) as exc_info:
        raise VitalXError(err)
    assert str(exc_info.value) == err


def test_validation_error_is_subclass_of_vitalx_error():
    assert issubclass(ValidationError, VitalXError)


def test_database_error_is_subclass_of_vitalx_error():
    err = "Raised when underlying database operations fail"
    with pytest.raises(DatabaseError) as exc_info:
        raise DatabaseError(err)
    assert str(exc_info.value) == err
    assert issubclass(DatabaseError, VitalXError)


def test_csv_export_error_is_subclass_of_vitalx_error():
    err = "Raised when underlying csv export operations fail"
    with pytest.raises(CsvExportError) as exc_info:
        raise CsvExportError(err)
    assert str(exc_info.value) == err
    assert issubclass(CsvExportError, VitalXError)


def test_csv_import_error_is_subclass_of_vitalx_error():
    err = "Raised when underlying csv import operations fail"
    with pytest.raises(CsvImportError) as exc_info:
        raise CsvImportError(err)
    assert str(exc_info.value) == err
    assert issubclass(CsvImportError, VitalXError)


def test_dupe_entry_prevention_error_is_subclass_of_vitalx_error():
    err = "Raised when more than 1 entry is attempted to be written into the database in one day"
    with pytest.raises(DupeEntryPreventionError) as exc_info:
        raise DupeEntryPreventionError(err)
    assert str(exc_info.value) == err
    assert issubclass(DupeEntryPreventionError, VitalXError)


def test_read_sql_as_text_error_is_subclass_of_vitalx_error():
    err = "Raised when there is an issue reading a .sql file as text"
    with pytest.raises(ReadSqlAsTextError) as exc_info:
        raise ReadSqlAsTextError(err)
    assert str(exc_info.value) == err
    assert issubclass(ReadSqlAsTextError, VitalXError)


def test_catching_base_catches_all_subclasses():
    with pytest.raises(VitalXError):
        raise ValidationError("Invalid")


def test_exception_message_is_preserved():
    validation_err = "Invalid Format"
    db_err = "DB Error"
    with pytest.raises(ValidationError) as exc_info1:
        raise ValidationError(validation_err)
    with pytest.raises(DatabaseError) as exc_info2:
        raise DatabaseError(db_err)
    assert str(exc_info1.value) == validation_err
    assert str(exc_info2.value) == db_err
