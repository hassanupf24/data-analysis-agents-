"""
Visualization Recommendation & Validation Agent - Main Implementation

This is the central orchestrator that coordinates recommendation and
validation operations for visualization decisions.

Responsibility Boundary:
- ANALYZE data types and analytical intents
- RECOMMEND appropriate chart types with justification
- VALIDATE proposed visualizations for misleading patterns
- PRODUCE structured reports suitable for downstream processes
- LOG all operations for reproducibility
- NEVER generate actual visualizations

Non-Responsibilities:
- Rendering or plotting charts
- Aesthetic optimization
- Color palette selection
- Layout optimization
"""

from datetime import datetime, timezone
from typing import Optional, Union
import uuid
import time

import pandas as pd

from visualization_advisor.schemas import (
    VisualizationRequest,
    VisualizationConfig,
    VisualizationContext,
    ColumnInfo,
    ValidationRequest,
    ProposedVisualization,
    VisualizationResult,
    ValidationResult,
    AnalyticalIntent,
    ChartType,
)
from visualization_advisor.engines.recommender import RecommendationEngine
from visualization_advisor.engines.validator import ValidationEngine
from visualization_advisor.core.logging import AgentLogger, get_logger
from visualization_advisor.core.type_inference import (
    create_column_info,
    create_column_infos_from_dataframe,
)
from visualization_advisor.exceptions import (
    VisualizationAdvisorError,
    SchemaValidationError,
    InsufficientDataError,
)

# Agent version for reproducibility
__version__ = "1.0.0"


class VisualizationAdvisorAgent:
    """
    The main Visualization Recommendation & Validation Agent.
    
    This agent analyzes data characteristics and analytical intents
    to recommend appropriate visualizations and validate proposed
    chart configurations.
    
    Single Responsibility:
        Recommend and validate visualization choices without rendering.
        
    Key Features:
        - Deterministic: Same input always produces same output
        - Auditable: Full logging and metadata for tracing
        - Reproducible: Includes request IDs and timestamps
        - Non-rendering: Never produces actual visualizations
    
    Usage:
        ```python
        from visualization_advisor import VisualizationAdvisorAgent
        from visualization_advisor.schemas import (
            VisualizationRequest, ColumnInfo, DataType, AnalyticalIntent
        )
        
        agent = VisualizationAdvisorAgent()
        
        # Define columns
        columns = [
            ColumnInfo(
                name="category",
                data_type=DataType.NOMINAL,
                unique_count=5,
                total_count=100
            ),
            ColumnInfo(
                name="value",
                data_type=DataType.CONTINUOUS,
                unique_count=95,
                total_count=100
            )
        ]
        
        # Get recommendations
        request = VisualizationRequest(
            columns=columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        result = agent.recommend(request)
        
        print(result.recommendations[0].chart_type)
        ```
    """
    
    def __init__(
        self,
        logger: Optional[AgentLogger] = None,
        verbose: bool = False,
        json_logging: bool = False
    ):
        """
        Initialize the Visualization Advisor Agent.
        
        Args:
            logger: Optional custom logger. If None, creates default.
            verbose: If True, enables debug-level logging.
            json_logging: If True, outputs structured JSON logs.
        """
        import logging
        
        self.logger = logger or get_logger(
            name="visualization_advisor",
            level=logging.DEBUG if verbose else logging.INFO,
            json_output=json_logging
        )
        
        # Initialize engines
        self.recommender = RecommendationEngine(logger=self.logger)
        self.validator = ValidationEngine(logger=self.logger)
        
        self.logger.info(
            f"VisualizationAdvisorAgent initialized",
            version=__version__
        )
    
    def recommend(
        self,
        request: VisualizationRequest
    ) -> VisualizationResult:
        """
        Generate visualization recommendations.
        
        This method analyzes the provided column metadata and
        analytical intent to recommend appropriate chart types.
        
        Args:
            request: VisualizationRequest with columns and intent
            
        Returns:
            VisualizationResult containing ranked recommendations
            
        Raises:
            VisualizationAdvisorError: If recommendation fails
        """
        request_id = request.request_id or str(uuid.uuid4())
        start_time = time.time()
        
        self.logger.recommendation_start(
            request_id=request_id,
            intent=request.intent.value,
            column_count=len(request.columns)
        )
        
        try:
            # Validate request
            self._validate_recommendation_request(request)
            
            # Generate recommendations
            recommendations, anti_patterns = self.recommender.recommend(request)
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Build result
            result = VisualizationResult(
                request_id=request_id,
                recommendations=recommendations,
                anti_patterns=anti_patterns,
                metadata={
                    "agent_version": __version__,
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "duration_seconds": round(duration, 3),
                    "intent": request.intent.value,
                    "column_count": len(request.columns),
                    "config": request.config.model_dump(),
                }
            )
            
            self.logger.recommendation_end(
                request_id=request_id,
                success=True,
                duration_seconds=duration,
                recommendation_count=len(recommendations)
            )
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            
            self.logger.recommendation_end(
                request_id=request_id,
                success=False,
                duration_seconds=duration,
                recommendation_count=0
            )
            
            if isinstance(e, VisualizationAdvisorError):
                raise
            
            raise VisualizationAdvisorError(
                f"Recommendation failed: {e}",
                details={"request_id": request_id, "error_type": type(e).__name__}
            ) from e
    
    def validate(
        self,
        request: ValidationRequest
    ) -> ValidationResult:
        """
        Validate a proposed visualization.
        
        This method checks if a proposed visualization follows
        best practices and isn't misleading.
        
        Args:
            request: ValidationRequest with proposed chart and data info
            
        Returns:
            ValidationResult containing issues and checklist
            
        Raises:
            VisualizationAdvisorError: If validation fails
        """
        request_id = request.request_id or str(uuid.uuid4())
        start_time = time.time()
        
        self.logger.validation_start(
            request_id=request_id,
            chart_type=request.proposed.chart_type.value
        )
        
        try:
            # Validate request
            self._validate_validation_request(request)
            
            # Perform validation
            result = self.validator.validate(request)
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Enrich metadata
            result = ValidationResult(
                request_id=request_id,
                is_valid=result.is_valid,
                overall_severity=result.overall_severity,
                issues=result.issues,
                checklist=result.checklist,
                metadata={
                    "agent_version": __version__,
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "duration_seconds": round(duration, 3),
                    "chart_type": request.proposed.chart_type.value,
                    "intent": request.intent.value,
                }
            )
            
            self.logger.validation_end(
                request_id=request_id,
                success=True,
                is_valid=result.is_valid,
                issue_count=len(result.issues),
                duration_seconds=duration
            )
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            
            self.logger.validation_end(
                request_id=request_id,
                success=False,
                is_valid=False,
                issue_count=0,
                duration_seconds=duration
            )
            
            if isinstance(e, VisualizationAdvisorError):
                raise
            
            raise VisualizationAdvisorError(
                f"Validation failed: {e}",
                details={"request_id": request_id, "error_type": type(e).__name__}
            ) from e
    
    def recommend_from_dataframe(
        self,
        df: pd.DataFrame,
        columns: Optional[list[str]] = None,
        intent: AnalyticalIntent = AnalyticalIntent.COMPARE_VALUES,
        config: Optional[VisualizationConfig] = None
    ) -> VisualizationResult:
        """
        Generate recommendations directly from a pandas DataFrame.
        
        This is a convenience method that infers column types from
        the DataFrame and builds the request automatically.
        
        Args:
            df: Input pandas DataFrame
            columns: Optional list of column names to analyze.
                    If None, uses all columns.
            intent: Analytical intent for the visualization
            config: Optional configuration
            
        Returns:
            VisualizationResult containing recommendations
        """
        # Create column infos
        column_infos = create_column_infos_from_dataframe(df, columns)
        
        if not column_infos:
            raise InsufficientDataError(
                "No columns to analyze",
                details={"columns_requested": columns}
            )
        
        # Build context
        context = VisualizationContext(
            row_count=len(df),
            column_count=len(df.columns)
        )
        
        # Build request
        request = VisualizationRequest(
            columns=column_infos,
            intent=intent,
            context=context,
            config=config or VisualizationConfig()
        )
        
        return self.recommend(request)
    
    def validate_chart(
        self,
        chart_type: ChartType,
        df: pd.DataFrame,
        x_column: Optional[str] = None,
        y_column: Optional[str] = None,
        color_column: Optional[str] = None,
        intent: AnalyticalIntent = AnalyticalIntent.COMPARE_VALUES,
        starts_at_zero: Optional[bool] = None,
        uses_dual_axis: bool = False,
        uses_logarithmic_scale: bool = False
    ) -> ValidationResult:
        """
        Validate a chart configuration directly from a DataFrame.
        
        This is a convenience method for quick validation without
        manually building request objects.
        
        Args:
            chart_type: Proposed chart type
            df: Input DataFrame
            x_column: Column for X axis
            y_column: Column for Y axis
            color_column: Column for color encoding
            intent: Analytical intent
            starts_at_zero: Whether Y-axis starts at zero
            uses_dual_axis: Whether dual axes are used
            uses_logarithmic_scale: Whether log scale is used
            
        Returns:
            ValidationResult with issues and checklist
        """
        # Determine columns to analyze
        col_names = [c for c in [x_column, y_column, color_column] if c]
        if not col_names:
            col_names = df.columns.tolist()[:2]  # Default to first 2
        
        # Create column infos
        column_infos = create_column_infos_from_dataframe(df, col_names)
        
        # Build proposed visualization
        proposed = ProposedVisualization(
            chart_type=chart_type,
            x_column=x_column,
            y_column=y_column,
            color_column=color_column,
            starts_at_zero=starts_at_zero,
            uses_dual_axis=uses_dual_axis,
            uses_logarithmic_scale=uses_logarithmic_scale
        )
        
        # Build context
        context = VisualizationContext(
            row_count=len(df),
            column_count=len(df.columns)
        )
        
        # Build request
        request = ValidationRequest(
            proposed=proposed,
            columns=column_infos,
            intent=intent,
            context=context
        )
        
        return self.validate(request)
    
    def _validate_recommendation_request(
        self,
        request: VisualizationRequest
    ) -> None:
        """Validate a recommendation request before processing."""
        if not request.columns:
            raise SchemaValidationError(
                "At least one column is required",
                details={"columns_count": 0}
            )
        
        # Check for reasonable data
        for col in request.columns:
            if col.total_count == 0:
                raise InsufficientDataError(
                    f"Column '{col.name}' has no data",
                    details={"column": col.name}
                )
    
    def _validate_validation_request(
        self,
        request: ValidationRequest
    ) -> None:
        """Validate a validation request before processing."""
        if not request.columns:
            raise SchemaValidationError(
                "At least one column is required",
                details={"columns_count": 0}
            )
        
        # Check that referenced columns exist
        col_names = {c.name for c in request.columns}
        proposed = request.proposed
        
        for col_ref in [proposed.x_column, proposed.y_column, 
                        proposed.color_column, proposed.size_column]:
            if col_ref and col_ref not in col_names:
                raise SchemaValidationError(
                    f"Referenced column '{col_ref}' not found in columns",
                    details={"missing_column": col_ref, "available": list(col_names)}
                )
    
    # ==========================================================================
    # Static utility methods for use outside the agent
    # ==========================================================================
    
    @staticmethod
    def infer_column_type(series: pd.Series) -> ColumnInfo:
        """
        Infer column type information from a pandas Series.
        
        Utility method for creating ColumnInfo objects from data.
        
        Args:
            series: Pandas Series to analyze
            
        Returns:
            ColumnInfo with inferred properties
        """
        return create_column_info(series)
    
    @staticmethod
    def get_valid_charts_for_intent(
        intent: AnalyticalIntent
    ) -> list[ChartType]:
        """
        Get list of valid chart types for an analytical intent.
        
        Args:
            intent: Analytical intent
            
        Returns:
            List of appropriate ChartTypes
        """
        from visualization_advisor.schemas import INTENT_CHART_MAPPING
        
        charts = INTENT_CHART_MAPPING.get(intent, {})
        return list(charts.keys())
    
    @staticmethod
    def get_encoding_recommendations(
        data_type
    ) -> list:
        """
        Get recommended encodings for a data type.
        
        Args:
            data_type: DataType enum value
            
        Returns:
            List of valid EncodingChannels
        """
        from visualization_advisor.schemas import DATA_TYPE_ENCODINGS
        
        return DATA_TYPE_ENCODINGS.get(data_type, [])
