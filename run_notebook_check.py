#!/usr/bin/env python3
"""
Execute notebook cells to check for runtime errors
"""
import sys
import os
import json
from nbclient import NotebookClient
from nbformat import read

def run_notebook_check(notebook_path):
    """Execute notebook and report errors"""
    print("=" * 60)
    print(f"Executing notebook: {notebook_path}")
    print("=" * 60)
    
    # Read notebook
    with open(notebook_path, 'r') as f:
        nb = read(f, as_version=4)
    
    # Create client
    client = NotebookClient(nb, timeout=600, kernel_name='python3')
    
    # Execute notebook
    try:
        print("\nExecuting cells...")
        client.execute()
        print("\n✓ Notebook executed successfully!")
        return True
    except Exception as e:
        print(f"\n✗ Error executing notebook: {e}")
        
        # Check for execution errors in cells
        print("\nChecking for cell errors...")
        for i, cell in enumerate(nb.cells):
            if cell.cell_type == 'code':
                if 'outputs' in cell:
                    for output in cell.outputs:
                        if output.output_type == 'error':
                            print(f"\n  Cell {i+1} error:")
                            print(f"    {output.ename}: {output.evalue}")
                            if 'traceback' in output:
                                for line in output.traceback[:5]:
                                    print(f"      {line}")
        return False

if __name__ == "__main__":
    notebook_path = "disaster_copilot_demo.ipynb"
    if not os.path.exists(notebook_path):
        print(f"Error: {notebook_path} not found")
        sys.exit(1)
    
    success = run_notebook_check(notebook_path)
    sys.exit(0 if success else 1)



