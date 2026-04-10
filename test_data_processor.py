"""Tests for the DataProcessor module."""

import pytest
from unittest.mock import MagicMock
from data_processor import DataProcessor


@pytest.fixture
def mock_db():
    return MagicMock()


@pytest.fixture
def mock_api():
    api = MagicMock()
    api.validate.return_value = {"valid": True}
    return api


@pytest.fixture
def processor(mock_db, mock_api):
    return DataProcessor(mock_db, mock_api)


class TestProcessAll:
    """Tests for the process_all method."""

    def test_processes_valid_csv_records(self, processor, tmp_path):
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("id,name,email,amount\n1,Alice,alice@example.com,500\n")

        results = processor.process_all(str(csv_file))

        assert len(results) == 1
        assert results[0]["name"] == "Alice"
        assert results[0]["email"] == "alice@example.com"

    def test_skips_records_missing_id(self, processor, tmp_path):
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("id,name,email,amount\n,Alice,alice@example.com,500\n")

        results = processor.process_all(str(csv_file))

        assert len(results) == 0
        assert processor.error_count == 1

    def test_skips_records_missing_name(self, processor, tmp_path):
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("id,name,email,amount\n1,,alice@example.com,500\n")

        results = processor.process_all(str(csv_file))

        assert len(results) == 0
        assert processor.error_count == 1

    def test_handles_api_validation_failure(self, processor, mock_api, tmp_path):
        mock_api.validate.side_effect = Exception("API timeout")
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("id,name,email,amount\n1,Alice,alice@example.com,500\n")

        results = processor.process_all(str(csv_file))

        assert len(results) == 0
        assert processor.error_count == 1

    def test_handles_database_insert_failure(self, processor, mock_db, tmp_path):
        mock_db.insert.side_effect = Exception("Connection refused")
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("id,name,email,amount\n1,Alice,alice@example.com,500\n")

        results = processor.process_all(str(csv_file))

        assert len(results) == 0
        assert processor.error_count == 1

    def test_transforms_name_to_title_case(self, processor, tmp_path):
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("id,name,email,amount\n1,alice smith,a@b.com,100\n")

        results = processor.process_all(str(csv_file))

        assert results[0]["name"] == "Alice Smith"

    def test_normalizes_email_to_lowercase(self, processor, tmp_path):
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("id,name,email,amount\n1,Alice,ALICE@EXAMPLE.COM,100\n")

        results = processor.process_all(str(csv_file))

        assert results[0]["email"] == "alice@example.com"

    def test_flags_high_value_records(self, processor, tmp_path):
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("id,name,email,amount\n1,Alice,a@b.com,1500\n")

        results = processor.process_all(str(csv_file))

        assert results[0]["flag"] == "high_value"
        assert results[0]["review_required"] is True

    def test_tracks_processed_and_error_counts(self, processor, tmp_path):
        csv_file = tmp_path / "data.csv"
        csv_file.write_text(
            "id,name,email,amount\n"
            "1,Alice,a@b.com,100\n"
            "2,Bob,b@c.com,200\n"
            "3,Charlie,c@d.com,300\n"
        )

        results = processor.process_all(str(csv_file))

        assert len(results) == 3
        assert processor.processed_count == 3
        assert processor.error_count == 0
