import os
import sys

# Ensure project root is in the path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from src.etl.pipeline import ETLPipeline
from src.utils.logging_config import logger

def main():
    raw_dir = os.path.join(project_root, "data", "raw")
    pipeline = ETLPipeline(raw_dir)
    results = pipeline.run()
    
    if results["status"] == "SUCCESS":
        logger.info(f"Summary of loaded records: {results['records_loaded']}")
        sys.exit(0)
    else:
        logger.error(f"ETL Execution failed: {results['error']}")
        sys.exit(1)

if __name__ == "__main__":
    main()
