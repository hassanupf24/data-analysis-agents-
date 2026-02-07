"""
CLI Entry Point for EDA Narrator Agent

Provides command-line interface for running EDA analysis.
"""

import argparse
import json
import sys
from pathlib import Path

from eda_narrator.agent import EDANarratorAgent
from eda_narrator.schemas import EDARequest, EDAConfig, CorrelationMethod, NormalityTest


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="EDA Narrator Agent - Structured Exploratory Data Analysis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic analysis
  python -m eda_narrator data.csv

  # Analysis with custom output
  python -m eda_narrator data.csv -o results.json

  # Spearman correlation instead of Pearson
  python -m eda_narrator data.csv --correlation-method spearman

  # Skip distribution analysis
  python -m eda_narrator data.csv --no-distribution

  # Verbose mode with JSON logging
  python -m eda_narrator data.csv -v --json-log
        """
    )
    
    # Required arguments
    parser.add_argument(
        "file_path",
        help="Path to the data file (CSV, Excel, JSON, or Parquet)"
    )
    
    # Output options
    parser.add_argument(
        "-o", "--output",
        help="Output file path for JSON results (default: stdout)"
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        default=True,
        help="Pretty-print JSON output (default: True)"
    )
    
    # Analysis options
    parser.add_argument(
        "--no-descriptive",
        action="store_true",
        help="Skip descriptive statistics"
    )
    parser.add_argument(
        "--no-distribution",
        action="store_true",
        help="Skip distribution diagnostics"
    )
    parser.add_argument(
        "--no-correlation",
        action="store_true",
        help="Skip correlation analysis"
    )
    
    # Correlation options
    parser.add_argument(
        "--correlation-method",
        choices=["pearson", "spearman", "kendall"],
        default="pearson",
        help="Correlation method (default: pearson)"
    )
    parser.add_argument(
        "--correlation-threshold",
        type=float,
        default=0.7,
        help="Threshold for strong correlation (default: 0.7)"
    )
    
    # Normality test options
    parser.add_argument(
        "--normality-test",
        choices=["shapiro", "dagostino", "jarque_bera"],
        default="shapiro",
        help="Normality test method (default: shapiro)"
    )
    parser.add_argument(
        "--alpha",
        type=float,
        default=0.05,
        help="Significance level for normality test (default: 0.05)"
    )
    
    # File parsing options
    parser.add_argument(
        "--delimiter",
        default=",",
        help="CSV delimiter (default: ,)"
    )
    parser.add_argument(
        "--encoding",
        default="utf-8",
        help="File encoding (default: utf-8)"
    )
    parser.add_argument(
        "--sheet",
        help="Sheet name or index for Excel files (default: 0)"
    )
    
    # Column filtering
    parser.add_argument(
        "--include-columns",
        nargs="+",
        help="Specific columns to analyze"
    )
    parser.add_argument(
        "--exclude-columns",
        nargs="+",
        help="Columns to exclude from analysis"
    )
    
    # Dataset metadata
    parser.add_argument(
        "--name",
        help="Dataset name for reporting"
    )
    parser.add_argument(
        "--request-id",
        help="Custom request ID for tracking"
    )
    
    # Logging options
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    parser.add_argument(
        "--json-log",
        action="store_true",
        help="Output logs in JSON format"
    )
    
    args = parser.parse_args()
    
    # Validate file exists
    if not Path(args.file_path).exists():
        print(f"Error: File not found: {args.file_path}", file=sys.stderr)
        sys.exit(1)
    
    # Build configuration
    config = EDAConfig(
        compute_descriptive=not args.no_descriptive,
        compute_distribution=not args.no_distribution,
        compute_correlation=not args.no_correlation,
        correlation_method=CorrelationMethod(args.correlation_method),
        correlation_threshold_strong=args.correlation_threshold,
        normality_test=NormalityTest(args.normality_test),
        normality_alpha=args.alpha,
        include_columns=args.include_columns,
        exclude_columns=args.exclude_columns,
    )
    
    # Parse sheet name/index
    sheet_name = args.sheet
    if sheet_name is not None:
        try:
            sheet_name = int(sheet_name)
        except ValueError:
            pass  # Keep as string
    
    # Build request
    request = EDARequest(
        file_path=args.file_path,
        delimiter=args.delimiter,
        encoding=args.encoding,
        sheet_name=sheet_name,
        config=config,
        request_id=args.request_id,
        dataset_name=args.name,
    )
    
    # Initialize agent
    agent = EDANarratorAgent(
        verbose=args.verbose,
        json_logging=args.json_log
    )
    
    try:
        # Run analysis
        result = agent.analyze(request)
        
        # Output results
        indent = 2 if args.pretty else None
        json_output = result.model_dump_json(indent=indent)
        
        if args.output:
            Path(args.output).write_text(json_output, encoding="utf-8")
            print(f"Results written to: {args.output}", file=sys.stderr)
        else:
            print(json_output)
        
        sys.exit(0)
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
