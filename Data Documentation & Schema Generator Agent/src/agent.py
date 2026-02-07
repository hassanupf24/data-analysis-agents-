import pandas as pd
import json
from .analyzer import DatasetAnalyzer
from .reporter import MarkdownReporter
from .schemas import DatasetDocumentation

class DataDocumentationAgent:
    """
    Agent responsible for generating technical documentation and data dictionaries
    from raw pandas DataFrames.
    """
    
    def __init__(self, name: str = "DataDocsAgent"):
        self.name = name

    def run(self, dataframe: pd.DataFrame, dataset_name: str = "Dataset") -> dict:
        """
        Main entry point for the agent.
        
        Args:
            dataframe: The pandas DataFrame to analyze.
            dataset_name: Label for the dataset.
            
        Returns:
            Dictionary containing keys:
            - 'structured_data': The full JSON Pydantic model dump.
            - 'report_md': The generated Markdown report data.
        """
        print(f"[{self.name}] Analyzing dataset '{dataset_name}' with shape {dataframe.shape}...")
        
        # 1. Analyze
        analyzer = DatasetAnalyzer(dataframe, dataset_name)
        doc_schema: DatasetDocumentation = analyzer.analyze()
        
        # 2. Convert to JSON (safe dump)
        structured_output = json.loads(doc_schema.json())
        
        # 3. Generate Report
        report = MarkdownReporter.generate_report(doc_schema)
        
        print(f"[{self.name}] Analysis complete. Identified {len(doc_schema.primary_key_candidates)} candidate keys.")
        
        return {
            "structured_data": structured_output,
            "report_md": report
        }

    def save_artifacts(self, result: dict, output_dir: str = "."):
        """
        Helper to save the outputs to files.
        """
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        json_path = os.path.join(output_dir, "data_dictionary.json")
        md_path = os.path.join(output_dir, "data_documentation.md")
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(result['structured_data'], f, indent=2)
            
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(result['report_md'])
            
        print(f"[{self.name}] Artifacts saved to {output_dir}")
