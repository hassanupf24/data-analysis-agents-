"""
Command-Line Interface for Insight Validation Agent

Provides CLI access to the validation agent for scripts and notebooks.
"""

import argparse
import json
import sys
from typing import Optional

from insight_validation_agent import (
    InsightValidationAgent,
    ValidationRequest,
    ClaimInput,
    EvidenceInput,
    ValidationConfig,
)


def load_request_from_json(filepath: str) -> ValidationRequest:
    """Load a validation request from a JSON file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Parse claims
    claims = [ClaimInput(**c) for c in data.get('claims', [])]
    
    # Parse evidence
    evidence = [EvidenceInput(**e) for e in data.get('evidence', [])]
    
    # Parse config if present
    config_data = data.get('config', {})
    config = ValidationConfig(**config_data) if config_data else ValidationConfig()
    
    return ValidationRequest(
        claims=claims,
        evidence=evidence,
        config=config,
        dataset_description=data.get('dataset_description'),
        sample_size=data.get('sample_size'),
        data_collection_method=data.get('data_collection_method'),
        time_period=data.get('time_period'),
        population=data.get('population'),
        request_id=data.get('request_id')
    )


def main(args: Optional[list] = None):
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog='insight-validate',
        description='Validate analytical claims against evidence'
    )
    
    parser.add_argument(
        'input_file',
        help='Path to JSON file containing claims and evidence'
    )
    
    parser.add_argument(
        '-o', '--output',
        help='Output file path (default: stdout)',
        default=None
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    
    parser.add_argument(
        '--json-logs',
        action='store_true',
        help='Output logs in JSON format'
    )
    
    parser.add_argument(
        '--strict',
        action='store_true',
        default=True,
        help='Enable strict mode (default: True)'
    )
    
    parser.add_argument(
        '--alpha',
        type=float,
        default=0.05,
        help='Significance level for statistical tests (default: 0.05)'
    )
    
    parsed = parser.parse_args(args)
    
    try:
        # Load request
        request = load_request_from_json(parsed.input_file)
        
        # Initialize agent
        agent = InsightValidationAgent(
            verbose=parsed.verbose,
            json_logging=parsed.json_logs
        )
        
        # Run validation
        result = agent.validate(request)
        
        # Output result
        output_json = result.model_dump_json(indent=2)
        
        if parsed.output:
            with open(parsed.output, 'w', encoding='utf-8') as f:
                f.write(output_json)
            print(f"Results written to {parsed.output}")
        else:
            print(output_json)
        
        # Exit with appropriate code
        if result.validation_table.unsupported_claims > 0:
            sys.exit(1)  # Indicate some claims are unsupported
        sys.exit(0)
        
    except FileNotFoundError:
        print(f"Error: Input file not found: {parsed.input_file}", file=sys.stderr)
        sys.exit(2)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in input file: {e}", file=sys.stderr)
        sys.exit(2)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
