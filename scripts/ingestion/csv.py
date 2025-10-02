import csv
import pathlib
from typing import Union, Tuple, Dict


def load_csv(path: Union[str, pathlib.Path]) -> Tuple[str, Dict]:
    """
    Return (body_text, metadata) for one .csv file.
    Metadata = {"source": str(path), "content_type": "csv"}.
    
    Text extraction rules:
    - Auto-detect delimiter (comma, semicolon, tab, pipe)
    - Include headers as the first row
    - Convert each row to a readable format
    - Handle quoted fields and escape characters properly
    - Skip completely empty rows
    """
    if not isinstance(path, pathlib.Path):
        path = pathlib.Path(path)
    
    # Read the file content to detect delimiter
    with path.open('r', encoding='utf-8', newline='') as file:
        # Read a sample to detect delimiter
        sample = file.read(1024)
        file.seek(0)
        
        # Detect delimiter
        sniffer = csv.Sniffer()
        try:
            delimiter = sniffer.sniff(sample, delimiters=',;\t|').delimiter
        except csv.Error:
            # Fallback to comma if detection fails
            delimiter = ','
        
        # Read all rows
        reader = csv.reader(file, delimiter=delimiter)
        rows = []
        
        for row in reader:
            # Skip completely empty rows
            if any(cell.strip() for cell in row):
                rows.append(row)
    
    if not rows:
        # Empty CSV file
        full_text = ""
    else:
        # Convert rows to readable text format
        text_parts = []
        
        # Process each row
        for i, row in enumerate(rows):
            # Clean up each cell (strip whitespace)
            cleaned_row = [cell.strip() for cell in row]
            
            # Join cells with " | " for readability
            row_text = " | ".join(cleaned_row)
            
            # Add row indicator for better context
            if i == 0:
                text_parts.append(f"Headers: {row_text}")
            else:
                text_parts.append(f"Row {i}: {row_text}")
        
        full_text = "\n".join(text_parts)
    
    metadata = {
        "source": str(path),
        "content_type": "csv",
        "num_rows": len(rows),
        "delimiter": delimiter if rows else None
    }
    
    return full_text, metadata