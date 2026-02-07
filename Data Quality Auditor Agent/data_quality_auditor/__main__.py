"""
CLI entry point for the Data Quality Auditor Agent.

Usage:
    python -m data_quality_auditor audit data.csv
    python -m data_quality_auditor audit data.csv --full
    python -m data_quality_auditor audit data.csv --output report.json
"""

import json
import sys
from pathlib import Path

import click

from data_quality_auditor.agent import DataQualityAuditorAgent
from data_quality_auditor.schemas import AuditRequest, AuditConfig, OutlierMethod
from data_quality_auditor.exceptions import DataQualityAuditorError


@click.group()
@click.version_option(version="1.0.0", prog_name="Data Quality Auditor")
def cli():
    """
    Data Quality Auditor Agent - Comprehensive dataset quality auditing.
    
    This CLI provides a simple interface to audit CSV, Excel, JSON, and
    Parquet files for data quality issues.
    """
    pass


@cli.command()
@click.argument("file_path", type=click.Path(exists=True))
@click.option(
    "--output", "-o",
    type=click.Path(),
    help="Output file path for the JSON report"
)
@click.option(
    "--full",
    is_flag=True,
    default=False,
    help="Run all audit checks (default)"
)
@click.option(
    "--schema-only",
    is_flag=True,
    default=False,
    help="Only run schema inspection"
)
@click.option(
    "--no-schema",
    is_flag=True,
    default=False,
    help="Skip schema inspection"
)
@click.option(
    "--no-missing",
    is_flag=True,
    default=False,
    help="Skip missing value check"
)
@click.option(
    "--no-duplicates",
    is_flag=True,
    default=False,
    help="Skip duplicate detection"
)
@click.option(
    "--no-types",
    is_flag=True,
    default=False,
    help="Skip type consistency check"
)
@click.option(
    "--no-outliers",
    is_flag=True,
    default=False,
    help="Skip outlier detection"
)
@click.option(
    "--outlier-method",
    type=click.Choice(["iqr", "zscore", "mad"]),
    default="iqr",
    help="Outlier detection method (default: iqr)"
)
@click.option(
    "--delimiter", "-d",
    default=",",
    help="Delimiter for CSV files (default: comma)"
)
@click.option(
    "--encoding", "-e",
    default="utf-8",
    help="File encoding (default: utf-8)"
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    default=False,
    help="Enable verbose output"
)
@click.option(
    "--json-logs",
    is_flag=True,
    default=False,
    help="Output logs as JSON"
)
@click.option(
    "--quiet", "-q",
    is_flag=True,
    default=False,
    help="Suppress all output except errors and final result"
)
def audit(
    file_path: str,
    output: str,
    full: bool,
    schema_only: bool,
    no_schema: bool,
    no_missing: bool,
    no_duplicates: bool,
    no_types: bool,
    no_outliers: bool,
    outlier_method: str,
    delimiter: str,
    encoding: str,
    verbose: bool,
    json_logs: bool,
    quiet: bool,
):
    """
    Audit a data file for quality issues.
    
    FILE_PATH: Path to the data file (CSV, Excel, JSON, or Parquet)
    
    Examples:
    
        # Basic audit
        python -m data_quality_auditor audit data.csv
        
        # Full audit with all checks
        python -m data_quality_auditor audit data.csv --full
        
        # Save report to file
        python -m data_quality_auditor audit data.csv -o report.json
        
        # Use MAD method for outlier detection
        python -m data_quality_auditor audit data.csv --outlier-method mad
        
        # Schema inspection only
        python -m data_quality_auditor audit data.csv --schema-only
    """
    try:
        # Build configuration
        if schema_only:
            config = AuditConfig(
                check_schema=True,
                check_missing=False,
                check_duplicates=False,
                check_type_consistency=False,
                check_outliers=False,
            )
        else:
            config = AuditConfig(
                check_schema=not no_schema,
                check_missing=not no_missing,
                check_duplicates=not no_duplicates,
                check_type_consistency=not no_types,
                check_outliers=not no_outliers,
                outlier_method=OutlierMethod(outlier_method),
            )
        
        # Build request
        request = AuditRequest(
            file_path=str(Path(file_path).resolve()),
            delimiter=delimiter,
            encoding=encoding,
            config=config,
        )
        
        # Initialize agent
        agent = DataQualityAuditorAgent(
            verbose=verbose and not quiet,
            json_logging=json_logs
        )
        
        # Run audit
        result = agent.audit(request)
        
        # Output result
        result_json = result.model_dump_json(indent=2)
        
        if output:
            # Write to file
            output_path = Path(output)
            output_path.write_text(result_json, encoding="utf-8")
            if not quiet:
                click.echo(f"Report saved to: {output_path}")
        else:
            # Print to stdout
            click.echo(result_json)
        
        # Print summary if not quiet
        if not quiet and not output:
            _print_summary(result)
        
        # Exit with code based on issues
        if result.summary.critical_issues > 0:
            sys.exit(2)
        elif result.summary.warning_issues > 0:
            sys.exit(1)
        else:
            sys.exit(0)
            
    except DataQualityAuditorError as e:
        click.echo(f"Error: {e.message}", err=True)
        if verbose:
            click.echo(f"Details: {json.dumps(e.details)}", err=True)
        sys.exit(3)
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(4)


def _print_summary(result):
    """Print a human-readable summary."""
    summary = result.summary
    
    click.echo("\n" + "=" * 60)
    click.echo("AUDIT SUMMARY")
    click.echo("=" * 60)
    click.echo(f"Overall Quality Score: {summary.overall_quality_score}/100")
    click.echo(f"Total Issues: {summary.total_issues}")
    click.echo(f"  - Critical: {summary.critical_issues}")
    click.echo(f"  - Warnings: {summary.warning_issues}")
    click.echo(f"  - Info: {summary.info_issues}")
    click.echo(f"Checks Performed: {', '.join(summary.checks_performed)}")
    if summary.checks_skipped:
        click.echo(f"Checks Skipped: {', '.join(summary.checks_skipped)}")
    click.echo("=" * 60 + "\n")


@cli.command()
@click.argument("file_path", type=click.Path(exists=True))
def inspect(file_path: str):
    """
    Quick schema inspection of a data file.
    
    This is a shortcut for `audit --schema-only`.
    """
    # Delegate to audit with schema-only flag
    config = AuditConfig(
        check_schema=True,
        check_missing=False,
        check_duplicates=False,
        check_type_consistency=False,
        check_outliers=False,
    )
    
    request = AuditRequest(
        file_path=str(Path(file_path).resolve()),
        config=config,
    )
    
    agent = DataQualityAuditorAgent(verbose=False)
    result = agent.audit(request)
    
    # Print schema info in readable format
    schema = result.schema_report
    if schema:
        click.echo(f"\nFile: {file_path}")
        click.echo(f"Rows: {schema.row_count}")
        click.echo(f"Columns: {schema.column_count}")
        click.echo(f"Memory: {schema.memory_usage_bytes / 1024:.2f} KB")
        click.echo("\nColumns:")
        click.echo("-" * 60)
        for col in schema.columns:
            nullable = "nullable" if col.nullable else "not null"
            click.echo(
                f"  {col.position:3d}. {col.name:<30} "
                f"{col.pandas_dtype:<15} ({nullable})"
            )
        click.echo("-" * 60)


if __name__ == "__main__":
    cli()
