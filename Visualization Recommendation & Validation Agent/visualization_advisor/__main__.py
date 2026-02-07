"""
Command Line Interface for Visualization Recommendation & Validation Agent

Provides CLI access to visualization recommendations and validations.

Usage:
    python -m visualization_advisor recommend data.csv --intent compare_values
    python -m visualization_advisor validate --chart bar_vertical data.csv
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from visualization_advisor import VisualizationAdvisorAgent
from visualization_advisor.schemas import (
    AnalyticalIntent,
    ChartType,
    VisualizationConfig,
)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="visualization_advisor",
        description="Visualization Recommendation & Validation Agent"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Recommend command
    rec_parser = subparsers.add_parser(
        "recommend",
        help="Get visualization recommendations for a dataset"
    )
    rec_parser.add_argument(
        "file",
        type=str,
        help="Path to data file (CSV, Excel, JSON, Parquet)"
    )
    rec_parser.add_argument(
        "--intent",
        type=str,
        choices=[i.value for i in AnalyticalIntent],
        default="compare_values",
        help="Analytical intent for visualization"
    )
    rec_parser.add_argument(
        "--columns",
        type=str,
        nargs="+",
        help="Specific columns to analyze (default: all)"
    )
    rec_parser.add_argument(
        "--max-recommendations",
        type=int,
        default=5,
        help="Maximum recommendations to return"
    )
    rec_parser.add_argument(
        "--allow-pie",
        action="store_true",
        help="Allow pie chart recommendations"
    )
    rec_parser.add_argument(
        "--output",
        type=str,
        help="Output file path (default: stdout)"
    )
    rec_parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    # Validate command
    val_parser = subparsers.add_parser(
        "validate",
        help="Validate a proposed visualization"
    )
    val_parser.add_argument(
        "file",
        type=str,
        help="Path to data file (CSV, Excel, JSON, Parquet)"
    )
    val_parser.add_argument(
        "--chart",
        type=str,
        choices=[c.value for c in ChartType],
        required=True,
        help="Chart type to validate"
    )
    val_parser.add_argument(
        "--intent",
        type=str,
        choices=[i.value for i in AnalyticalIntent],
        default="compare_values",
        help="Analytical intent"
    )
    val_parser.add_argument(
        "--x-column",
        type=str,
        help="Column for X axis"
    )
    val_parser.add_argument(
        "--y-column",
        type=str,
        help="Column for Y axis"
    )
    val_parser.add_argument(
        "--color-column",
        type=str,
        help="Column for color encoding"
    )
    val_parser.add_argument(
        "--no-zero-baseline",
        action="store_true",
        help="Indicate Y-axis does not start at zero"
    )
    val_parser.add_argument(
        "--dual-axis",
        action="store_true",
        help="Indicate dual Y-axes are used"
    )
    val_parser.add_argument(
        "--log-scale",
        action="store_true",
        help="Indicate logarithmic scale is used"
    )
    val_parser.add_argument(
        "--output",
        type=str,
        help="Output file path (default: stdout)"
    )
    val_parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    if args.command == "recommend":
        run_recommend(args)
    elif args.command == "validate":
        run_validate(args)


def load_data(file_path: str) -> pd.DataFrame:
    """Load data from file based on extension."""
    path = Path(file_path)
    
    if not path.exists():
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)
    
    suffix = path.suffix.lower()
    
    try:
        if suffix == ".csv":
            return pd.read_csv(file_path)
        elif suffix in [".xlsx", ".xls"]:
            return pd.read_excel(file_path)
        elif suffix == ".json":
            return pd.read_json(file_path)
        elif suffix == ".parquet":
            return pd.read_parquet(file_path)
        else:
            print(f"Error: Unsupported file format: {suffix}", file=sys.stderr)
            sys.exit(1)
    except Exception as e:
        print(f"Error loading file: {e}", file=sys.stderr)
        sys.exit(1)


def run_recommend(args):
    """Run recommendation command."""
    # Load data
    df = load_data(args.file)
    
    # Create agent
    agent = VisualizationAdvisorAgent(verbose=args.verbose)
    
    # Build config
    config = VisualizationConfig(
        max_recommendations=args.max_recommendations,
        allow_pie_charts=args.allow_pie
    )
    
    # Get intent
    intent = AnalyticalIntent(args.intent)
    
    # Run recommendation
    result = agent.recommend_from_dataframe(
        df=df,
        columns=args.columns,
        intent=intent,
        config=config
    )
    
    # Output
    output_json = result.to_json(indent=2)
    
    if args.output:
        with open(args.output, "w") as f:
            f.write(output_json)
        print(f"Results written to {args.output}")
    else:
        print(output_json)


def run_validate(args):
    """Run validation command."""
    # Load data
    df = load_data(args.file)
    
    # Create agent
    agent = VisualizationAdvisorAgent(verbose=args.verbose)
    
    # Get chart type and intent
    chart_type = ChartType(args.chart)
    intent = AnalyticalIntent(args.intent)
    
    # Run validation
    result = agent.validate_chart(
        chart_type=chart_type,
        df=df,
        x_column=args.x_column,
        y_column=args.y_column,
        color_column=args.color_column,
        intent=intent,
        starts_at_zero=not args.no_zero_baseline,
        uses_dual_axis=args.dual_axis,
        uses_logarithmic_scale=args.log_scale
    )
    
    # Output
    output_json = result.to_json(indent=2)
    
    if args.output:
        with open(args.output, "w") as f:
            f.write(output_json)
        print(f"Results written to {args.output}")
    else:
        print(output_json)


if __name__ == "__main__":
    main()
