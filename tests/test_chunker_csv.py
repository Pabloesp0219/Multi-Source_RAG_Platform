import pathlib
import pytest
from scripts.chunking.chunker_v3 import split
from scripts.chunking.models import Chunk
from scripts.chunking.rules_v3 import ChunkRule
from scripts.ingestion.csv import load_csv

# Define the paths to the CSV test fixture files
FIXTURE_DIR = pathlib.Path(__file__).parent / "fixtures" / "csv"
SIMPLE_CSV = FIXTURE_DIR / "simple.csv"
MULTI_ROW_CSV = FIXTURE_DIR / "multi_row.csv"
EMPTY_CSV = FIXTURE_DIR / "empty.csv"
SEMICOLON_CSV = FIXTURE_DIR / "semicolon.csv"


def test_load_csv_simple():
    """Test loading a simple CSV file."""
    text, metadata = load_csv(SIMPLE_CSV)
    
    expected_lines = [
        "Headers: Name | Age | City",
        "Row 1: John | 25 | New York",
        "Row 2: Jane | 30 | Los Angeles", 
        "Row 3: Bob | 35 | Chicago"
    ]
    expected_text = "\n".join(expected_lines)
    
    assert text == expected_text
    assert metadata["source"] == str(SIMPLE_CSV)
    assert metadata["content_type"] == "csv"
    assert metadata["num_rows"] == 4  # header + 3 data rows
    assert metadata["delimiter"] == ","


def test_load_csv_semicolon_delimiter():
    """Test loading a CSV file with semicolon delimiter."""
    text, metadata = load_csv(SEMICOLON_CSV)
    
    expected_lines = [
        "Headers: Name | Age | Country",
        "Row 1: Alice | 28 | France",
        "Row 2: Pierre | 32 | France",
        "Row 3: Maria | 24 | Spain"
    ]
    expected_text = "\n".join(expected_lines)
    
    assert text == expected_text
    assert metadata["delimiter"] == ";"


def test_load_csv_empty():
    """Test loading an empty CSV file."""
    text, metadata = load_csv(EMPTY_CSV)
    
    assert text == ""
    assert metadata["source"] == str(EMPTY_CSV)
    assert metadata["content_type"] == "csv"
    assert metadata["num_rows"] == 0
    assert metadata["delimiter"] is None


def test_load_csv_multi_row():
    """Test loading a multi-row CSV file."""
    text, metadata = load_csv(MULTI_ROW_CSV)
    
    # Should contain headers and 10 data rows
    lines = text.split("\n")
    assert len(lines) == 11  # 1 header + 10 data rows
    assert lines[0].startswith("Headers:")
    assert "Product | Category | Price | Stock | Description" in lines[0]
    assert lines[1].startswith("Row 1:")
    assert "Laptop | Electronics" in lines[1]
    assert metadata["num_rows"] == 11


def test_csv_chunker_split_on_rows_strategy(monkeypatch):
    """Test the split_on_rows strategy with CSV content."""
    # Mock rule for CSV
    monkeypatch.setattr(
        "scripts.chunking.chunker_v3.get_rule",
        lambda doc_type: ChunkRule(
            strategy="split_on_rows",
            min_tokens=20,
            max_tokens=100,
            overlap=10,
        )
    )
    
    # Load multi-row CSV
    text, _ = load_csv(MULTI_ROW_CSV)
    meta = {"doc_type": "csv"}
    
    chunks = split(text, meta)
    
    print(f"Generated {len(chunks)} chunks from CSV")
    for i, c in enumerate(chunks):
        print(f"Chunk {i}: {c.token_count} tokens")
        print(f"Content preview: {c.text[:100]}...")
    
    # Verify chunks were created
    assert len(chunks) > 0
    assert all(isinstance(c, Chunk) for c in chunks)
    
    # Each chunk should contain headers
    for chunk in chunks:
        assert "Headers:" in chunk.text
        assert "Product | Category | Price | Stock | Description" in chunk.text
    
    # Verify token counts are within bounds (allowing some flexibility due to overlap)
    for chunk in chunks:
        assert chunk.token_count >= 15  # Allow some flexibility below min_tokens
        assert chunk.token_count <= 150  # Allow some flexibility above max_tokens


def test_csv_chunker_with_simple_csv(monkeypatch):
    """Test chunking with a simple CSV file."""
    # Mock rule for CSV
    monkeypatch.setattr(
        "scripts.chunking.chunker_v3.get_rule",
        lambda doc_type: ChunkRule(
            strategy="split_on_rows",
            min_tokens=10,
            max_tokens=50,
            overlap=5,
        )
    )
    
    # Load simple CSV
    text, _ = load_csv(SIMPLE_CSV)
    meta = {"doc_type": "csv"}
    
    chunks = split(text, meta)
    
    # Should create at least one chunk
    assert len(chunks) >= 1
    assert all(isinstance(c, Chunk) for c in chunks)
    
    # First chunk should contain headers and some data
    first_chunk = chunks[0]
    assert "Headers: Name | Age | City" in first_chunk.text
    assert "Row" in first_chunk.text


def test_csv_chunker_empty_csv(monkeypatch):
    """Test chunking with an empty CSV file."""
    # Mock rule for CSV
    monkeypatch.setattr(
        "scripts.chunking.chunker_v3.get_rule",
        lambda doc_type: ChunkRule(
            strategy="split_on_rows",
            min_tokens=10,
            max_tokens=50,
            overlap=5,
        )
    )
    
    # Load empty CSV
    text, _ = load_csv(EMPTY_CSV)
    meta = {"doc_type": "csv"}
    
    chunks = split(text, meta)
    
    # Empty CSV should result in no chunks or empty chunks
    assert len(chunks) == 0 or (len(chunks) == 1 and chunks[0].text.strip() == "")


def test_csv_load_with_string_path():
    """Test loading CSV with string path instead of Path object."""
    text, metadata = load_csv(str(SIMPLE_CSV))
    
    assert "Headers: Name | Age | City" in text
    assert metadata["source"] == str(SIMPLE_CSV)
    assert metadata["content_type"] == "csv"